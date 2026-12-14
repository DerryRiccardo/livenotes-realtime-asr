"""
Penyiar pesan WebSocket: meneruskan pesan dari thread audio ke semua browser yang terhubung.

Masalahnya: Update transkrip dibuat di thread audio, sedangkan WebSocket hanya boleh
dipakai dari event loop asyncio. Solusinya: setiap browser punya antrean asyncio.Queue.
Thread audio cukup menaruh pesan ke antrean lewat loop.call_soon_threadsafe (tidak pernah
menunggu jaringan), lalu satu task per browser mengirim isi antrean secara berurutan.
"""

import asyncio
import threading


class Broadcaster:
    def __init__(self):
        self.loop: asyncio.AbstractEventLoop | None = None
        self._queues: dict[int, asyncio.Queue] = {}
        self._lock = threading.Lock()
        self._next_id = 0

    def bind(self, loop: asyncio.AbstractEventLoop):
        """Dipanggil sekali saat server mulai (lifespan)."""
        self.loop = loop

    def register(self) -> tuple[int, asyncio.Queue]:
        with self._lock:
            self._next_id += 1
            q: asyncio.Queue = asyncio.Queue()
            self._queues[self._next_id] = q
            return self._next_id, q

    def unregister(self, client_id: int):
        with self._lock:
            self._queues.pop(client_id, None)

    def emit(self, message: dict):
        """Aman dipanggil dari thread mana pun."""
        if self.loop is None:
            return
        with self._lock:
            queues = list(self._queues.values())
        for q in queues:
            self.loop.call_soon_threadsafe(q.put_nowait, message)
