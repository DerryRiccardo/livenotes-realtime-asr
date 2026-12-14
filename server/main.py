"""
Titik masuk server LiveNotes. Hanya diakses dari laptop sendiri (127.0.0.1), tanpa cloud.

Menjalankan:
    python -m server.main            # lalu buka http://127.0.0.1:8000
    python -m server.main --open     # sekaligus membuka browser

Model, perangkat audio, hotwords, dan filter diatur di halaman Settings (disimpan ke
config.yaml), bukan lewat argumen.

Mode development client: jalankan server ini, lalu `npm run dev` di folder client/
(Vite meneruskan /api dan /ws ke port 8000). Mode pakai: `npm run build` sekali, lalu
server ini juga menyajikan halaman dari client/dist.
"""

import argparse
import asyncio
import threading
import traceback
import webbrowser
from contextlib import asynccontextmanager
from pathlib import Path

import server  # noqa: F401 - mendaftarkan DLL CUDA sebelum modul ASR diimpor

import uvicorn
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles

from server.routes import device_route, export_route, session_route, settings_route, ws_route
from server.services import config_service, level_service, settings_service
from server.services.model_service import reload_model_async
from server.state import state
from server.utils.response import AppException

ROOT = Path(__file__).resolve().parent.parent
CLIENT_DIST = ROOT / "client" / "dist"


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Simpan event loop untuk Broadcaster (pesan dari thread audio -> WebSocket).
    state.broadcaster.bind(asyncio.get_running_loop())
    # Baca config.yaml (dibuat otomatis kalau belum ada, dengan default sesuai ada/tidaknya GPU)
    state.gpu = config_service.detect_gpu()
    state.config = config_service.load_config(state.gpu["tersedia"])
    state.text_filter = settings_service.build_filter(state.config)
    # Model dimuat di thread terpisah supaya halaman sudah bisa dibuka selama model dimuat.
    reload_model_async()
    yield
    level_service.stop_level_test()


app = FastAPI(title="LiveNotes API", lifespan=lifespan)


# --- format error seragam ---------------------------------------------------
def _error(status: int, message: str, code: str, details=None) -> JSONResponse:
    return JSONResponse(status_code=status, content={
        "success": False, "message": message, "error": {"code": code, "details": details}})


@app.exception_handler(AppException)
async def app_exception_handler(request: Request, exc: AppException):
    return _error(exc.status_code, exc.message, exc.code, exc.details)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    details = [{"field": ".".join(str(x) for x in e["loc"][1:]), "message": e["msg"]} for e in exc.errors()]
    return _error(422, "Input tidak valid", "VALIDATION_ERROR", details)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    traceback.print_exc()
    return _error(500, "Terjadi kesalahan di server", "INTERNAL_SERVER_ERROR")


# --- routes -----------------------------------------------------------------
app.include_router(session_route.router, prefix="/api/session", tags=["Session"])
app.include_router(device_route.router, prefix="/api/devices", tags=["Devices"])
app.include_router(export_route.router, prefix="/api/export", tags=["Export"])
app.include_router(settings_route.router, prefix="/api/settings", tags=["Settings"])
app.include_router(ws_route.router)

# --- halaman React hasil build (client/dist) ----------------------------------
if (CLIENT_DIST / "assets").exists():
    app.mount("/assets", StaticFiles(directory=CLIENT_DIST / "assets"), name="assets")


@app.get("/{path:path}", include_in_schema=False)
def spa(path: str):
    """Semua URL selain /api dan /ws diarahkan ke index.html (routing ditangani React)."""
    file = CLIENT_DIST / path
    if path and file.is_file():
        return FileResponse(file)        # mis. favicon.svg
    if (CLIENT_DIST / "index.html").exists():
        return FileResponse(CLIENT_DIST / "index.html")
    return PlainTextResponse("Client belum di-build. Jalankan: cd client && npm run build", status_code=503)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1", help="127.0.0.1 = hanya laptop ini")
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--open", action="store_true", help="buka browser otomatis")
    args = ap.parse_args()

    url = f"http://{args.host}:{args.port}"
    print(f"LiveNotes: {url}  (Ctrl+C untuk berhenti)")
    if args.open:
        threading.Timer(1.5, webbrowser.open, args=(url,)).start()
    uvicorn.run(app, host=args.host, port=args.port, log_level="warning")


if __name__ == "__main__":
    main()
