"""Bentuk data request/response API (Pydantic). Tipe yang sama ditulis ulang di
client/src/types supaya client dan server sepakat soal isi pesan."""

from typing import Literal, Optional

from pydantic import BaseModel, Field

SessionStatus = Literal["loading", "idle", "listening", "stopping", "error"]


class StartRequest(BaseModel):
    # Perangkat audio diambil dari config.yaml (halaman Settings).
    file: Optional[str] = None         # mode putar ulang file (untuk uji tanpa mikrofon)


class SourceInfo(BaseModel):
    label: str                         # "Saya" / "Peserta lain" (= label pembicara)
    nama: str                          # nama perangkat / file


class StatusData(BaseModel):
    status: SessionStatus
    message: str
    model: str
    sumber: list[SourceInfo]
    mulai: Optional[str] = None        # waktu sesi dimulai (ISO), untuk header catatan


class Device(BaseModel):
    index: int
    nama: str


class DevicesData(BaseModel):
    mikrofon: list[Device]
    loopback: list[Device]


# --- Settings (isi config.yaml) ----------------------------------------------
class ModelSettings(BaseModel):
    nama: Literal["small", "medium", "large-v3-turbo"]
    perangkat: Literal["cuda", "cpu"]
    compute_type: str = ""             # diisi server dari perangkat (float16 / int8)
    bahasa: str = "id"                 # dikunci "id" oleh server


class AudioSettings(BaseModel):
    mikrofon: Optional[str] = None     # nama perangkat, None = default Windows
    pakai_loopback: bool = True
    loopback: Optional[str] = None     # nama perangkat output, None = default Windows


class FilterSettings(BaseModel):
    hapus_filler: bool = True
    sensor_kasar: bool = True
    tampilan: Literal["terfilter", "mentah"] = "terfilter"


class AppSettings(BaseModel):
    model: ModelSettings
    audio: AudioSettings
    hotwords: list[str] = Field(default_factory=list, max_length=200)
    filter: FilterSettings


class GpuInfo(BaseModel):
    tersedia: bool
    nama: Optional[str] = None


class SettingsChoices(BaseModel):
    model: list[str]
    perangkat: list[str]


class SettingsData(BaseModel):
    config: AppSettings
    gpu: GpuInfo
    pilihan: SettingsChoices
    model_terunduh: dict[str, bool]


class LevelTestRequest(BaseModel):
    mikrofon: Optional[str] = None
    pakai_loopback: bool = True
    loopback: Optional[str] = None
