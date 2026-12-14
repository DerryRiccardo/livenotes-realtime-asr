"""Bentuk data request/response API (Pydantic). Tipe yang sama ditulis ulang di
client/src/types supaya client dan server sepakat soal isi pesan."""

from typing import Literal, Optional

from pydantic import BaseModel

SessionStatus = Literal["loading", "idle", "listening", "stopping", "error"]


class StartRequest(BaseModel):
    mic: Optional[int] = None          # indeks mikrofon, None = default Windows
    loopback: Optional[int] = None     # indeks perangkat loopback, None = output default
    use_loopback: bool = True          # False = mikrofon saja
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
