"""
Server API LiveNotes (FastAPI). Struktur berlapis:
    routes/    menerima request HTTP/WebSocket, validasi input, format respons
    services/  logika: sesi transkripsi, perangkat audio, ekspor, memuat model
    utils/     format respons standar, penyiar pesan WebSocket
    state.py   keadaan server (model, sesi aktif, status) di satu tempat
    schemas.py bentuk data request/response (Pydantic)

Inti ASR tetap di paket app/ (dipakai juga oleh terminal dan evaluasi), jadi UI web
memakai pipeline yang sama persis dengan eksperimen.
"""

import importlib.util
import sys

# Cek dulu Python yang dipakai punya library LiveNotes. Kesalahan umum: menjalankan
# `python` milik sistem, bukan env conda `livenotes`, sehingga error baru muncul belakangan
# (DLL CUDA tidak ketemu, sounddevice tidak ada). Lebih baik berhenti sekarang dengan pesan jelas.
_REQUIRED = ["faster_whisper", "sounddevice", "pyaudiowpatch", "fastapi", "uvicorn"]
_missing = [m for m in _REQUIRED if importlib.util.find_spec(m) is None]
if _missing:
    sys.exit(
        f"\n[LiveNotes] Library tidak ditemukan: {', '.join(_missing)}\n"
        f"Python yang dipakai: {sys.executable}\n"
        "Kemungkinan ini bukan env 'livenotes'. Jalankan lewat run.bat, atau:\n"
        "    conda activate livenotes\n"
        "    python -m server.main --open\n"
    )

from app.cuda_setup import setup_cuda_dlls  # noqa: E402

# DLL CUDA harus didaftarkan SEBELUM faster-whisper/ctranslate2 diimpor oleh modul lain.
setup_cuda_dlls()
