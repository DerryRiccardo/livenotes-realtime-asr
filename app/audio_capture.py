"""
Sumber audio untuk pipeline streaming.

Semua sumber punya antarmuka yang sama supaya mesin ASR tidak peduli asal audionya:
    src.start()          mulai menangkap audio
    src.read(timeout)    ambil SEMUA audio baru (float32 mono 16 kHz), atau array kosong
    src.finished         True kalau sumber sudah habis (hanya file)
    src.t0               waktu jam (time.perf_counter) yang setara dengan sampel ke-0

`t0` dipakai untuk mengukur latency: kata yang selesai diucapkan pada detik ke-e di
stream "terjadi" pada waktu jam t0 + e. Latency = waktu tampil - (t0 + e).

Sumber yang ada:
  - MicSource  : mikrofon via sounddevice (label "Saya")
  - FileSource : memutar ulang file dengan kecepatan real-time (untuk eksperimen
                 yang bisa diulang; pipeline setelahnya sama persis dengan mikrofon)
"""

import queue
import threading
import time

import numpy as np

from app.audio_utils import SR, StreamResampler, load_audio

BLOCK_SEC = 0.1  # ukuran potongan audio yang dikirim perangkat: 100 ms


class AudioSource:
    """Kelas dasar: antrean potongan audio + fungsi read()."""

    def __init__(self, label: str):
        self.label = label
        self.q: queue.Queue = queue.Queue()
        self.t0: float | None = None
        self.finished = False
        self.speed = 1.0  # detik stream per detik jam (selalu 1 kecuali FileSource debugging)

    def read(self, timeout: float = 0.1) -> np.ndarray:
        """Tunggu maksimal `timeout` detik untuk potongan pertama, lalu ambil semua yang tersedia.

        Mengambil semua sekaligus penting: kalau ASR sedang lambat, audio menumpuk di
        antrean dan langsung terkejar di putaran berikutnya (tidak ada audio yang hilang).
        """
        parts = []
        try:
            parts.append(self.q.get(timeout=timeout))
            while True:
                parts.append(self.q.get_nowait())
        except queue.Empty:
            pass
        if not parts:
            return np.zeros(0, dtype=np.float32)
        return np.concatenate([self._convert(p) for p in parts])

    def _convert(self, raw: np.ndarray) -> np.ndarray:
        return raw  # sumber yang sudah 16 kHz mono tidak perlu diubah

    def start(self):
        raise NotImplementedError

    def stop(self):
        pass


# ---------------------------------------------------------------------------
# Mikrofon
# ---------------------------------------------------------------------------
def default_wasapi_input() -> int:
    """Indeks mikrofon default milik host API WASAPI.

    Windows punya beberapa host API (MME, DirectSound, WASAPI). WASAPI dipilih karena
    latency-nya paling rendah dan sama dengan API yang dipakai untuk loopback nanti.
    """
    import sounddevice as sd
    for api in sd.query_hostapis():
        if api["name"] == "Windows WASAPI" and api["default_input_device"] >= 0:
            return api["default_input_device"]
    return sd.default.device[0]


def list_input_devices():
    import sounddevice as sd
    out = []
    for i, d in enumerate(sd.query_devices()):
        if d["max_input_channels"] > 0 and sd.query_hostapis(d["hostapi"])["name"] == "Windows WASAPI":
            out.append((i, d["name"], int(d["default_samplerate"])))
    return out


class MicSource(AudioSource):
    def __init__(self, device: int | None = None, label: str = "Saya"):
        super().__init__(label)
        import sounddevice as sd
        self.device = default_wasapi_input() if device is None else device
        info = sd.query_devices(self.device)
        self.name = info["name"]
        # WASAPI mode shared harus memakai sample rate bawaan perangkat (biasanya 48 kHz)
        self.sr_in = int(info["default_samplerate"])
        self.channels = min(2, info["max_input_channels"])
        self.resampler = StreamResampler(self.sr_in)
        self.stream = None
        self.overflows = 0

    def _callback(self, indata, frames, time_info, status):
        # Callback ini dipanggil oleh thread audio milik sounddevice setiap 100 ms.
        # Kerjanya harus secepat mungkin: cukup salin data ke antrean.
        # Resampling dilakukan nanti di read(), di thread pemroses.
        if self.t0 is None:
            # sampel pertama di blok ini direkam `frames` sampel yang lalu
            self.t0 = time.perf_counter() - frames / self.sr_in
        if status.input_overflow:
            self.overflows += 1
        self.q.put(indata.copy())

    def _convert(self, raw):
        return self.resampler(raw)

    def start(self):
        import sounddevice as sd
        self.stream = sd.InputStream(
            device=self.device, samplerate=self.sr_in, channels=self.channels,
            dtype="float32", blocksize=int(self.sr_in * BLOCK_SEC), callback=self._callback,
        )
        self.stream.start()

    def stop(self):
        if self.stream is not None:
            self.stream.stop()
            self.stream.close()
            self.stream = None


# ---------------------------------------------------------------------------
# Putar ulang file (mode eksperimen)
# ---------------------------------------------------------------------------
class FileSource(AudioSource):
    """Mengalirkan file audio potongan 100 ms dengan kecepatan seperti bicara sungguhan.

    Dengan begini, eksperimen WER dan latency melewati jalur yang PERSIS sama dengan
    mikrofon (VAD, buffer, LocalAgreement), tetapi bisa diulang dengan input identik.
    `speed` > 1 hanya untuk debugging cepat. Eksperimen resmi selalu speed = 1.
    """

    def __init__(self, path=None, audio: np.ndarray | None = None, label: str = "Saya",
                 speed: float = 1.0, tail_silence: float = 1.0):
        super().__init__(label)
        audio = load_audio(path) if audio is None else audio
        # Tambahkan hening di akhir, seperti orang berhenti bicara, supaya VAD menutup
        # ucapan terakhir dengan cara yang sama seperti di mode mikrofon
        self.audio = np.concatenate([audio, np.zeros(int(tail_silence * SR), np.float32)])
        self.duration = len(audio) / SR
        self.speed = speed
        self._thread = None
        self._stop = threading.Event()

    def _run(self):
        block = int(SR * BLOCK_SEC)
        self.t0 = time.perf_counter()
        for i, start in enumerate(range(0, len(self.audio), block)):
            if self._stop.is_set():
                break
            # tunggu sampai blok ini "selesai direkam" secara real-time, baru kirim,
            # sama seperti mikrofon yang baru mengirim blok setelah 100 ms terisi
            target = self.t0 + (i + 1) * BLOCK_SEC / self.speed
            delay = target - time.perf_counter()
            if delay > 0:
                time.sleep(delay)
            self.q.put(self.audio[start:start + block])
        self.finished = True

    def start(self):
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()
