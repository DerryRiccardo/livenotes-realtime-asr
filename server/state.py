"""
Keadaan server di satu tempat. Hanya ada satu objek `state` untuk seluruh server, karena
aplikasi ini dipakai satu orang di laptopnya sendiri (satu model, paling banyak satu sesi).

Status sesi:
    loading   -> model sedang dimuat
    idle      -> siap, menunggu Start
    listening -> sesi berjalan
    stopping  -> Stop ditekan, ucapan terakhir sedang difinalkan
    error     -> model gagal dimuat
"""

import threading
from dataclasses import dataclass, field

from server.utils.broadcaster import Broadcaster


@dataclass
class ModelConfig:
    name: str = "large-v3-turbo"
    device: str = "cuda"
    compute_type: str = "float16"

    def label(self) -> str:
        return f"{self.name} ({self.device}, {self.compute_type})"


@dataclass
class AppState:
    model_config: ModelConfig = field(default_factory=ModelConfig)
    asr: object = None                 # WhisperASR, dimuat sekali saat server mulai
    status: str = "loading"
    message: str = "Memuat model..."
    session: object = None             # LiveSession aktif / terakhir
    last_summary: dict | None = None
    broadcaster: Broadcaster = field(default_factory=Broadcaster)
    # start/stop bisa datang dari request berbeda (dan dari thread pemantau file)
    lock: threading.Lock = field(default_factory=threading.Lock)


state = AppState()
