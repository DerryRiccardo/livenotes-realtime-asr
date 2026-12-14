"""Daftar perangkat audio yang bisa dipilih di UI."""

from app.audio_capture import list_input_devices, list_loopback_devices


def list_devices() -> dict:
    return {
        "mikrofon": [{"index": i, "nama": n} for i, n, _ in list_input_devices()],
        "loopback": [{"index": i, "nama": n.replace(" [Loopback]", "")} for i, n, _ in list_loopback_devices()],
    }
