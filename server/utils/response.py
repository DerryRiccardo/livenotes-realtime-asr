"""
Format respons API yang seragam, supaya client selalu menerima bentuk yang sama:
    sukses: {"success": true,  "message": "...", "data": {...}}
    gagal : {"success": false, "message": "...", "error": {"code": "...", "details": ...}}
"""

from typing import Any, Generic, Optional, TypeVar

from fastapi import HTTPException
from pydantic import BaseModel

T = TypeVar("T")


class SuccessResponse(BaseModel, Generic[T]):
    success: bool = True
    message: str
    data: Optional[T] = None


class ErrorDetail(BaseModel):
    code: str
    details: Any = None


class ErrorResponse(BaseModel):
    success: bool = False
    message: str
    error: ErrorDetail


class AppException(HTTPException):
    """Error yang sengaja dilempar oleh service (mis. 'sesi sudah berjalan').
    Ditangkap oleh exception handler di main.py lalu diubah menjadi ErrorResponse."""

    def __init__(self, status_code: int, message: str, code: str, details: Any = None):
        super().__init__(status_code=status_code, detail=message)
        self.message = message
        self.code = code
        self.details = details
