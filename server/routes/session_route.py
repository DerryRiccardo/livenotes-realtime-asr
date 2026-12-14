"""Endpoint sesi: status, mulai, berhenti.

Endpoint ditulis sebagai `def` biasa (bukan async): FastAPI menjalankannya di threadpool,
jadi proses buka/tutup audio yang memblokir tidak menghentikan event loop WebSocket.
"""

from fastapi import APIRouter

from server.schemas import StartRequest, StatusData
from server.services import session_service
from server.utils.response import SuccessResponse

router = APIRouter()


@router.get("/status", response_model=SuccessResponse[StatusData])
def get_status():
    return SuccessResponse(message="Status sesi", data=session_service.status_data())


@router.post("/start", response_model=SuccessResponse[StatusData])
def start(body: StartRequest):
    data = session_service.start_session(body.mic, body.loopback, body.use_loopback, body.file)
    return SuccessResponse(message="Sesi dimulai", data=data)


@router.post("/stop", response_model=SuccessResponse[dict])
def stop():
    summary = session_service.stop_session()
    return SuccessResponse(message="Sesi selesai", data=summary)
