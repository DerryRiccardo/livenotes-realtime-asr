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
# Audio sistem (WASAPI loopback) = suara peserta lain di Discord/Zoom/WhatsApp
# ---------------------------------------------------------------------------
def list_loopback_devices():
    import pyaudiowpatch as pyaudio
    p = pyaudio.PyAudio()
    try:
        return [(d["index"], d["name"], int(d["defaultSampleRate"]))
                for d in p.get_loopback_device_info_generator()]
    finally:
        p.terminate()


class LoopbackSource(AudioSource):
    """Merekam apa pun yang sedang diputar ke speaker/headphone (loopback WASAPI).

    Kenapa sumber terpisah dan bukan diarization? Suara kita masuk lewat mikrofon, suara
    teman di panggilan keluar lewat speaker. Dengan menangkap keduanya terpisah, label
    pembicara ("Saya" / "Peserta lain") didapat gratis tanpa model diarization.

    Sifat penting WASAPI loopback: saat tidak ada suara yang diputar, Windows TIDAK
    mengirim data sama sekali (bukan mengirim nol). Kalau dibiarkan:
      1. jumlah sampel tertinggal dari waktu nyata -> timestamp dan latency salah;
      2. setelah orang berhenti bicara, VAD tidak pernah "mendengar" hening, sehingga
         kalimat terakhir tidak pernah difinalkan.
    Karena itu celah > 200 ms antara waktu nyata dan jumlah sampel diisi hening (nol),
    baik saat data datang (callback) maupun saat pembaca meminta data (read).
    """

    GAP_TOLERANCE = 0.2  # detik; celah lebih kecil dari ini dianggap jitter biasa

    def __init__(self, device: int | None = None, label: str = "Peserta lain"):
        super().__init__(label)
        import pyaudiowpatch as pyaudio
        self._pa = pyaudio.PyAudio()
        if device is None:
            info = self._pa.get_default_wasapi_loopback()  # loopback dari output default
        else:
            info = self._pa.get_device_info_by_index(device)
        self.device = info["index"]
        self.name = info["name"]
        self.sr_in = int(info["defaultSampleRate"])
        self.channels = info["maxInputChannels"]
        self.resampler = StreamResampler(self.sr_in)
        self.stream = None
        self.t_start = None
        self.received = 0          # jumlah sampel (per channel) yang sudah masuk antrean
        self.padded_s = 0.0        # total hening yang disisipkan (untuk info)
        # callback berjalan di thread audio, read() di thread pemroses -> perlu lock
        self._lock = threading.Lock()

    def _pad_to_now(self, upcoming: int = 0):
        """Isi hening kalau sampel yang diterima tertinggal > 200 ms dari waktu nyata.
        `upcoming` = sampel yang akan segera dimasukkan (data callback saat ini)."""
        expected = (time.perf_counter() - self.t0) * self.sr_in - upcoming
        gap = int(expected - self.received)
        if gap > self.GAP_TOLERANCE * self.sr_in:
            self.q.put(np.zeros((gap, self.channels), dtype=np.float32))
            self.received += gap
            self.padded_s += gap / self.sr_in

    def _callback(self, in_data, frame_count, time_info, status):
        import pyaudiowpatch as pyaudio
        data = np.frombuffer(in_data, dtype=np.float32).reshape(-1, self.channels)
        with self._lock:
            self._pad_to_now(upcoming=frame_count)
            self.q.put(data.copy())
            self.received += frame_count
        return (None, pyaudio.paContinue)

    def read(self, timeout: float = 0.1) -> np.ndarray:
        if self.t0 is not None:
            with self._lock:
                self._pad_to_now()
        return super().read(timeout)

    def _convert(self, raw):
        return self.resampler(raw)

    def start(self):
        import pyaudiowpatch as pyaudio
        # t0 = saat mulai mendengar (sama seperti mikrofon), walaupun data pertama baru
        # datang ketika ada suara; celah awal akan diisi hening oleh _callback
        self.t0 = time.perf_counter()
        self.stream = self._pa.open(
            format=pyaudio.paFloat32, channels=self.channels, rate=self.sr_in, input=True,
            input_device_index=self.device, frames_per_buffer=int(self.sr_in * BLOCK_SEC),
            stream_callback=self._callback,
        )
        self.stream.start_stream()

    def stop(self):
        if self.stream is not None:
            self.stream.stop_stream()
            self.stream.close()
            self.stream = None
        self._pa.terminate()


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
