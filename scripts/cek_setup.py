"""
Langkah terakhir setup.bat: cek instalasi dan siapkan model ASR.

Yang dilakukan:
  1. semua library yang dibutuhkan server bisa di-import;
  2. cek apakah ada GPU NVIDIA yang bisa dipakai (sama seperti deteksi di Settings);
  3. unduh bobot model default SEKALI (large-v3-turbo kalau ada GPU, small kalau CPU),
     supaya saat aplikasi dibuka pertama kali tidak perlu menunggu unduhan.
     Ini satu-satunya langkah yang butuh internet; inferensinya tetap lokal.

Berbeda dengan scripts/cek_env.py (cek lengkap di laptop pengembang, butuh audio uji
cepat), skrip ini aman dijalankan di laptop mana pun.
"""

import importlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.cuda_setup import setup_cuda_dlls  # noqa: E402

MODULES = ["faster_whisper", "ctranslate2", "numpy", "av", "sounddevice", "pyaudiowpatch",
           "fastapi", "uvicorn", "yaml", "onnxruntime"]


def main() -> int:
    setup_cuda_dlls()
    print(f"Python {sys.version.split()[0]} ({sys.executable})")
    failed = []
    for mod in MODULES:
        try:
            importlib.import_module(mod)
            print(f"  [OK]    {mod}")
        except Exception as e:  # noqa: BLE001
            print(f"  [GAGAL] {mod}: {e}")
            failed.append(mod)
    if failed:
        print("\nAda library yang gagal di-import. Jalankan ulang setup.bat.")
        return 1

    from server.services.config_service import detect_gpu
    gpu = detect_gpu()
    model = "large-v3-turbo" if gpu["tersedia"] else "small"
    print(f"\nGPU NVIDIA: {gpu['nama'] if gpu['tersedia'] else 'tidak ada, model akan berjalan di CPU'}")

    from faster_whisper.utils import download_model
    print(f"Menyiapkan model {model} (unduhan pertama bisa beberapa menit)...")
    path = download_model(model)
    print(f"  model tersimpan di {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
