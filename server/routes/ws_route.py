"""
WebSocket /ws: jalur real-time dari server ke browser.

server -> browser: {"type": "status" | "update" | "summary" | "error", "data": {...}}
browser -> server: {"ack": seq} setelah update `seq` selesai digambar di layar
"""

import asyncio

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from server.services import session_service
from server.state import state

router = APIRouter()


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    client_id, queue = state.broadcaster.register()
    # kirim status terkini dulu, supaya browser yang baru dibuka langsung tahu keadaannya
    await websocket.send_json({"type": "status", "data": session_service.status_data()})

    async def sender():
        while True:
            await websocket.send_json(await queue.get())

    task = asyncio.create_task(sender())
    try:
        while True:
            data = await websocket.receive_json()
            if isinstance(data.get("ack"), int):
                session_service.ack(data["ack"])
    except WebSocketDisconnect:
        pass
    finally:
        task.cancel()
        state.broadcaster.unregister(client_id)
