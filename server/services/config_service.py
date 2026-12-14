"""
Pengaturan aplikasi yang disimpan di config.yaml (folder utama project).

Tujuannya: pengguna di laptop lain tidak perlu mengubah kode. Semua diatur lewat halaman
Settings, lalu server menyimpannya ke file ini. Kalau file belum ada, dibuat otomatis
dengan nilai default hasil deteksi perangkat keras (lihat detect_gpu).

config.yaml tidak di-commit (.gitignore), karena isinya khas tiap laptop
(nama mikrofon, ada/tidaknya GPU).
"""

import copy
import shutil
import subprocess
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent.parent
CONFIG_PATH = ROOT / "config.yaml"

# Model yang boleh dipilih di UI. Bahasa dikunci ke "id": hasil uji cepat menunjukkan
# "en" malah menerjemahkan dan "auto" kadang salah menebak bahasa Melayu.
MODEL_CHOICES = ["small", "medium", "large-v3-turbo"]
DEVICE_CHOICES = ["cuda", "cpu"]
LANGUAGE = "id"


def compute_type_for(device: str) -> str:
    """GPU: float16 (cepat, akurasi praktis sama). CPU: int8 (CPU tidak efisien di float16)."""
    return "float16" if device == "cuda" else "int8"


def detect_gpu() -> dict:
    """Cek apakah ada GPU NVIDIA yang bisa dipakai CTranslate2 (mesin di balik faster-whisper)."""
    try:
        import ctranslate2
        count = ctranslate2.get_cuda_device_count()
    except Exception:  # noqa: BLE001 - DLL CUDA tidak ada = anggap tidak ada GPU
        count = 0
    name = None
    if count > 0 and shutil.which("nvidia-smi"):
        # Nama GPU hanya untuk ditampilkan di Settings; kalau gagal dibaca tidak masalah
        try:
            out = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"],
                                 capture_output=True, text=True, timeout=5)
            if out.returncode == 0 and out.stdout.strip():
                gpu_name, memory = out.stdout.strip().splitlines()[0].split(", ")
                name = f"{gpu_name} ({memory})"   # mis. "NVIDIA GeForce RTX 4050 Laptop GPU (6141 MiB)"
        except Exception:  # noqa: BLE001
            name = None
    return {"tersedia": count > 0, "nama": name}


def default_config(gpu_available: bool) -> dict:
    """Default saat pertama jalan: GPU -> large-v3-turbo (paling akurat di uji cepat),
    tanpa GPU -> small (paling ringan, masih bisa real-time di CPU)."""
    device = "cuda" if gpu_available else "cpu"
    return {
        "model": {
            "nama": "large-v3-turbo" if gpu_available else "small",
            "perangkat": device,
            "compute_type": compute_type_for(device),
            "bahasa": LANGUAGE,
        },
        "audio": {
            "mikrofon": None,        # nama perangkat; None = mikrofon default Windows
            "pakai_loopback": True,  # False = mikrofon saja
            "loopback": None,        # nama perangkat output; None = output default Windows
        },
        "hotwords": [],              # istilah yang sering salah dengar, mis. "Vercel"
        "filter": {
            "hapus_filler": True,
            "sensor_kasar": True,
            "tampilan": "terfilter",  # tampilan awal di halaman sesi: terfilter / mentah
        },
    }


def _merge(defaults: dict, saved: dict) -> dict:
    """Isi kunci yang hilang di file lama dengan nilai default (mis. setelah ada opsi baru)."""
    out = copy.deepcopy(defaults)
    for key, value in (saved or {}).items():
        if isinstance(out.get(key), dict) and isinstance(value, dict):
            out[key] = _merge(out[key], value)
        else:
            out[key] = value
    return out


def load_config(gpu_available: bool) -> dict:
    defaults = default_config(gpu_available)
    if not CONFIG_PATH.exists():
        save_config(defaults)
        return defaults
    saved = yaml.safe_load(CONFIG_PATH.read_text(encoding="utf-8")) or {}
    cfg = _merge(defaults, saved)
    # Config dari laptop lain bisa meminta GPU padahal di sini tidak ada -> pindah ke CPU
    if cfg["model"]["perangkat"] == "cuda" and not gpu_available:
        cfg["model"]["perangkat"] = "cpu"
    cfg["model"]["compute_type"] = compute_type_for(cfg["model"]["perangkat"])
    cfg["model"]["bahasa"] = LANGUAGE
    return cfg


def save_config(cfg: dict):
    header = "# Pengaturan LiveNotes. Dibuat dan diubah lewat halaman Settings.\n"
    CONFIG_PATH.write_text(header + yaml.safe_dump(cfg, allow_unicode=True, sort_keys=False),
                           encoding="utf-8")


def is_model_downloaded(name: str) -> bool:
    """True kalau bobot model sudah ada di cache Hugging Face (tidak perlu mengunduh)."""
    from faster_whisper.utils import download_model
    try:
        download_model(name, local_files_only=True)
        return True
    except Exception:  # noqa: BLE001 - belum ada di cache
        return False
