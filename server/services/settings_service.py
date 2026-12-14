"""
Halaman Settings: membaca dan menyimpan pengaturan, lalu menerapkannya ke server.

Apa yang terjadi saat disimpan:
  - model / perangkat (CPU/GPU) berubah -> model dimuat ulang (butuh beberapa detik)
  - hotwords berubah                     -> langsung dipakai model yang sedang aktif
  - toggle filter berubah                -> filter dibuat ulang, berlaku untuk sesi berikutnya
  - perangkat audio berubah              -> dipakai saat Start berikutnya
Pengaturan tidak bisa diubah saat sedang merekam, supaya satu sesi memakai satu
konfigurasi yang sama dari awal sampai akhir (hasil pengukurannya konsisten).
"""

from app.filters import TextFilter
from server.services import config_service
from server.services.model_service import reload_model_async
from server.state import state
from server.utils.response import AppException


def build_filter(cfg: dict) -> TextFilter:
    f = cfg["filter"]
    return TextFilter(remove_fillers=f["hapus_filler"], censor=f["sensor_kasar"])


def get_settings() -> dict:
    return {
        "config": state.config,
        "gpu": state.gpu,
        "pilihan": {"model": config_service.MODEL_CHOICES,
                    "perangkat": config_service.DEVICE_CHOICES if state.gpu["tersedia"] else ["cpu"]},
        # supaya UI bisa memberi tahu "model ini perlu diunduh dulu"
        "model_terunduh": {m: config_service.is_model_downloaded(m) for m in config_service.MODEL_CHOICES},
    }


def update_settings(new: dict) -> dict:
    with state.lock:
        if state.status in ("listening", "stopping"):
            raise AppException(409, "Hentikan rekaman dulu sebelum mengubah pengaturan", "SESSION_ACTIVE")
        if new["model"]["perangkat"] == "cuda" and not state.gpu["tersedia"]:
            raise AppException(400, "GPU NVIDIA tidak terdeteksi di laptop ini", "GPU_NOT_AVAILABLE")

        old = state.config
        # compute_type & bahasa tidak dipilih pengguna: ditentukan dari perangkat / dikunci "id"
        new["model"]["compute_type"] = config_service.compute_type_for(new["model"]["perangkat"])
        new["model"]["bahasa"] = config_service.LANGUAGE
        # hotwords: buang baris kosong & duplikat, urutan dipertahankan
        new["hotwords"] = list(dict.fromkeys(h.strip() for h in new["hotwords"] if h.strip()))

        model_changed = (new["model"]["nama"], new["model"]["perangkat"]) != \
                        (old["model"]["nama"], old["model"]["perangkat"])
        if model_changed and state.status == "loading":
            raise AppException(409, "Tunggu model selesai dimuat dulu", "MODEL_LOADING")

        state.config = new
        config_service.save_config(new)
        state.text_filter = build_filter(new)
        if state.asr is not None:
            state.asr.hotwords = " ".join(new["hotwords"]) or None

    if model_changed:
        reload_model_async()
    return get_settings()
