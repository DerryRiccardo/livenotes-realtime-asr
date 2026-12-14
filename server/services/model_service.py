"""Memuat model Whisper sekali saat server mulai (di thread terpisah, karena bisa butuh
waktu lama; selama itu UI sudah bisa dibuka dan menampilkan 'Memuat model...')."""

import time
import traceback

from server.services.session_service import set_status
from server.state import state


def load_model():
    from app.asr_engine import WhisperASR
    cfg = state.model_config
    try:
        t = time.perf_counter()
        state.asr = WhisperASR(cfg.name, device=cfg.device, compute_type=cfg.compute_type, language="id")
        state.asr.warmup()
        set_status("idle", f"Model siap dalam {time.perf_counter() - t:.1f} s.")
    except Exception as e:  # noqa: BLE001
        traceback.print_exc()
        set_status("error", f"Gagal memuat model: {e}")
