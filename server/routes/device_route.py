from fastapi import APIRouter

from server.schemas import DevicesData
from server.services import device_service
from server.utils.response import SuccessResponse

router = APIRouter()


@router.get("", response_model=SuccessResponse[DevicesData])
def get_devices():
    return SuccessResponse(message="Daftar perangkat audio", data=device_service.list_devices())
