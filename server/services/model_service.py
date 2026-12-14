"""Memuat model Whisper sesuai config.yaml, di thread terpisah (bisa butuh waktu lama,
apalagi kalau bobot model harus diunduh dulu). Selama itu UI tetap bisa dibuka dan
menampilkan 'Memuat model...' / 'Mengunduh model...'."""

import gc
import threading
import time
import traceback

from server.services.config_service import is_model_downloaded
from server.services.session_service import set_status
from server.state import model_label, state


def load_model():
    from app.asr_engine import WhisperASR
    m = state.config["model"]
    # Lepas model lama dulu supaya VRAM GPU (6 GB di laptop ini) tidak terisi dua model
    state.asr = None
    gc.collect()
    try:
        if is_model_downloaded(m["nama"]):
            set_status("loading", f"Memuat model {model_label(state.config)}...")
        else:
            set_status("loading", f"Mengunduh model {m['nama']} (sekali saja, butuh internet)...")
        t = time.perf_counter()
        asr = WhisperASR(m["nama"], device=m["perangkat"], compute_type=m["compute_type"],
                         language=m["bahasa"], hotwords=state.config["hotwords"])
        asr.warmup()
        state.asr = asr
        set_status("idle", f"Model siap dalam {time.perf_counter() - t:.1f} s.")
    except Exception as e:  # noqa: BLE001
        traceback.print_exc()
        set_status("error", f"Gagal memuat model: {e}")


def reload_model_async():
    """Dipanggil saat model/perangkat diganti di Settings."""
    threading.Thread(target=load_model, daemon=True).start()
