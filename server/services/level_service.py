"""
"Tes suara" di halaman Settings: indikator level suara per sumber audio.

Gunanya supaya pengguna bisa memastikan perangkat yang dipilih benar SEBELUM merekam:
bicara -> batang "Saya" bergerak; putar suara di Discord/YouTube -> batang "Peserta lain"
bergerak. Kalau tidak bergerak, perangkatnya salah.

Sumber audio yang dipakai SAMA dengan sesi sungguhan (MicSource, LoopbackSource), jadi
yang terlihat di tes = yang akan didengar ASR. Model ASR tidak dijalankan di sini.

Level dihitung sebagai RMS dalam dBFS (desibel relatif skala penuh):
    0 dB   = sinyal paling keras yang bisa direkam
    -60 dB = praktis hening
"""

import threading
import time

import numpy as np

from app.audio_capture import LoopbackSource, MicSource
from server.services import device_service
from server.state import state
from server.utils.response import AppException

INTERVAL = 0.1       # kirim level 10x per detik (cukup halus untuk mata)
MAX_DURATION = 60.0  # berhenti sendiri kalau lupa dimatikan (mis. tab ditutup)
FLOOR_DB = -60.0


def rms_db(audio: np.ndarray) -> float:
    if audio.size == 0:
        return FLOOR_DB
    rms = float(np.sqrt(np.mean(np.square(audio))))
    return max(20 * np.log10(rms + 1e-10), FLOOR_DB)


class LevelMeter:
    def __init__(self, mic_name: str | None, use_loopback: bool, loopback_name: str | None):
        self.sources = [MicSource(device_service.resolve_mic(mic_name))]
        if use_loopback:
            self.sources.append(LoopbackSource(device_service.resolve_loopback(loopback_name)))
        self.stop_event = threading.Event()
        self.thread = threading.Thread(target=self._run, daemon=True)

    def start(self):
        # Dibuka berurutan dari satu thread (alasan yang sama seperti di LiveSession)
        for src in self.sources:
            src.start()
        self.thread.start()

    def _run(self):
        t_end = time.perf_counter() + MAX_DURATION
        while not self.stop_event.is_set() and time.perf_counter() < t_end:
            time.sleep(INTERVAL)
            # read(timeout=0): ambil semua audio 100 ms terakhir tanpa menunggu
            levels = {src.label: round(rms_db(src.read(timeout=0)), 1) for src in self.sources}
            state.broadcaster.emit({"type": "level", "data": levels})
        self._close()
        state.broadcaster.emit({"type": "level_stop", "data": {}})

    def _close(self):
        for src in self.sources:
            try:
                src.stop()
            except Exception:  # noqa: BLE001 - perangkat mungkin sudah dicabut
                pass

    def stop(self):
        self.stop_event.set()
        if threading.current_thread() is not self.thread:
            self.thread.join(timeout=2)


def start_level_test(mic_name, use_loopback, loopback_name):
    with state.lock:
        if state.status in ("listening", "stopping"):
            raise AppException(409, "Tes suara tidak bisa dipakai saat sedang merekam", "SESSION_ACTIVE")
        stop_level_test()
        meter = LevelMeter(mic_name, use_loopback, loopback_name)
        try:
            meter.start()
        except Exception as e:  # noqa: BLE001
            meter._close()
            raise AppException(500, f"Gagal membuka audio: {e}", "AUDIO_OPEN_FAILED")
        state.level_meter = meter


def stop_level_test():
    """Aman dipanggil kapan saja (juga saat tidak ada tes yang berjalan)."""
    meter, state.level_meter = state.level_meter, None
    if meter is not None:
        meter.stop()
