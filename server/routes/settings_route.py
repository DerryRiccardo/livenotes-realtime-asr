"""Endpoint halaman Settings: baca/simpan config.yaml dan tes level suara."""

from fastapi import APIRouter

from server.schemas import AppSettings, LevelTestRequest, SettingsData
from server.services import level_service, settings_service
from server.utils.response import SuccessResponse

router = APIRouter()


@router.get("", response_model=SuccessResponse[SettingsData])
def get_settings():
    return SuccessResponse(message="Pengaturan", data=settings_service.get_settings())


@router.put("", response_model=SuccessResponse[SettingsData])
def update_settings(body: AppSettings):
    data = settings_service.update_settings(body.model_dump())
    return SuccessResponse(message="Pengaturan disimpan", data=data)


@router.post("/level-test/start", response_model=SuccessResponse[dict])
def start_level_test(body: LevelTestRequest):
    level_service.start_level_test(body.mikrofon, body.pakai_loopback, body.loopback)
    return SuccessResponse(message="Tes suara dimulai", data={})


@router.post("/level-test/stop", response_model=SuccessResponse[dict])
def stop_level_test():
    level_service.stop_level_test()
    return SuccessResponse(message="Tes suara dihentikan", data={})
