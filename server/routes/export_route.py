from typing import Literal

from fastapi import APIRouter
from fastapi.responses import Response

from server.services import export_service

router = APIRouter()


@router.get("")
def export(format: Literal["md", "txt"] = "md", versi: Literal["terfilter", "mentah"] = "terfilter"):
    """Mengunduh transkrip sesi terakhir sebagai file (bukan JSON)."""
    content, media, name = export_service.build_export(format, versi)
    return Response(content, media_type=f"{media}; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="{name}"'})
