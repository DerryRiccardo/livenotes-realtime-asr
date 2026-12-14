"""Daftar perangkat audio yang bisa dipilih di UI.

config.yaml menyimpan NAMA perangkat, bukan nomor indeks. Nomor indeks bisa bergeser
setiap kali headset dicolok/dicabut, sedangkan namanya tetap. Saat sesi dimulai, nama
diterjemahkan lagi ke indeks yang berlaku sekarang.
"""

from app.audio_capture import list_input_devices, list_loopback_devices


def _clean(name: str) -> str:
    return name.replace(" [Loopback]", "")


def list_devices() -> dict:
    return {
        "mikrofon": [{"index": i, "nama": n} for i, n, _ in list_input_devices()],
        "loopback": [{"index": i, "nama": _clean(n)} for i, n, _ in list_loopback_devices()],
    }


def resolve_mic(name: str | None) -> int | None:
    """Nama mikrofon -> indeks. None (atau perangkat sudah dicabut) = default Windows."""
    if not name:
        return None
    return next((i for i, n, _ in list_input_devices() if n == name), None)


def resolve_loopback(name: str | None) -> int | None:
    """Nama perangkat output -> indeks loopback. None = output default Windows."""
    if not name:
        return None
    return next((i for i, n, _ in list_loopback_devices() if _clean(n) == name), None)
