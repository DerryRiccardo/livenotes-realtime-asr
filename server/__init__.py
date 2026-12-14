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

from app.cuda_setup import setup_cuda_dlls

# DLL CUDA harus didaftarkan SEBELUM faster-whisper/ctranslate2 diimpor oleh modul lain.
setup_cuda_dlls()
