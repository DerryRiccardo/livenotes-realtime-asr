"""
Keadaan server di satu tempat. Hanya ada satu objek `state` untuk seluruh server, karena
aplikasi ini dipakai satu orang di laptopnya sendiri (satu model, paling banyak satu sesi).

Status sesi:
    loading   -> model sedang dimuat / diunduh
    idle      -> siap, menunggu Start
    listening -> sesi berjalan
    stopping  -> Stop ditekan, ucapan terakhir sedang difinalkan
    error     -> model gagal dimuat
"""

import threading
from dataclasses import dataclass, field

from server.utils.broadcaster import Broadcaster


def model_label(cfg: dict) -> str:
    m = cfg["model"]
    return f"{m['nama']} ({m['perangkat']}, {m['compute_type']})"


@dataclass
class AppState:
    config: dict = field(default_factory=dict)   # isi config.yaml (lihat config_service)
    gpu: dict = field(default_factory=dict)      # {"tersedia": bool, "nama": str | None}
    asr: object = None                 # WhisperASR yang sedang dimuat
    text_filter: object = None         # TextFilter sesuai toggle filter di Settings
    status: str = "loading"
    message: str = "Memuat model..."
    session: object = None             # LiveSession aktif / terakhir
    last_summary: dict | None = None
    level_meter: object = None         # LevelMeter untuk "Tes suara" di Settings
    broadcaster: Broadcaster = field(default_factory=Broadcaster)
    # start/stop/simpan pengaturan bisa datang dari request berbeda (dan thread pemantau file)
    lock: threading.Lock = field(default_factory=threading.Lock)


state = AppState()
