"""
Tahap 1: cek environment dan GPU.

Yang dicek, berurutan:
  1. versi Python dan semua library di requirements.txt bisa di-import;
  2. CTranslate2 melihat GPU CUDA;
  3. model large-v3-turbo bisa dimuat di GPU (float16) dan mentranskripsi s01 dari uji cepat;
  4. daftar perangkat audio (mikrofon dan perangkat loopback WASAPI).

Cara pakai (dari folder project):
    C:\\Users\\Derry\\Anaconda\\envs\\livenotes\\python.exe scripts\\cek_env.py

Angka waktu yang dicetak di sini hanya untuk sanity check, bukan hasil eksperimen.
"""

import importlib
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.cuda_setup import setup_cuda_dlls  # noqa: E402

UJI_CEPAT = ROOT.parent / "LiveNotes_UjiCepat"


def cek_import():
    print(f"Python {sys.version.split()[0]}  ({sys.executable})")
    ok = True
    for mod in ["faster_whisper", "ctranslate2", "numpy", "av", "jiwer", "sounddevice",
                "pyaudiowpatch", "fastapi", "uvicorn", "yaml", "huggingface_hub", "onnxruntime"]:
        try:
            m = importlib.import_module(mod)
            print(f"  [OK]    {mod:<16} {getattr(m, '__version__', '')}")
        except Exception as e:  # noqa: BLE001
            print(f"  [GAGAL] {mod:<16} {e}")
            ok = False
    return ok


def cek_gpu():
    import ctranslate2
    n = ctranslate2.get_cuda_device_count()
    print(f"\nJumlah GPU CUDA terlihat oleh CTranslate2: {n}")
    if n:
        print(f"  compute type yang didukung: {sorted(ctranslate2.get_supported_compute_types('cuda'))}")
    return n > 0


def cek_model():
    import numpy as np
    from faster_whisper import WhisperModel

    # Baca s01 dengan PyAV (bukan decode_audio bawaan faster-whisper, lihat CLAUDE.md bagian 10)
    import av
    resampler = av.AudioResampler(format="s16", layout="mono", rate=16000)
    chunks = []
    with av.open(str(UJI_CEPAT / "audio" / "s01.m4a")) as c:
        for frame in c.decode(audio=0):
            for out in resampler.resample(frame):
                chunks.append(out.to_ndarray().reshape(-1))
    audio = np.concatenate(chunks).astype(np.float32) / 32768.0

    print("\nMemuat large-v3-turbo di cuda/float16 (pertama kali akan mengunduh ~1,6 GB)...")
    t0 = time.perf_counter()
    model = WhisperModel("large-v3-turbo", device="cuda", compute_type="float16")
    print(f"  model dimuat dalam {time.perf_counter() - t0:.1f} s")

    for i in range(2):  # run ke-1 = warm-up (inisialisasi CUDA), run ke-2 lebih representatif
        t0 = time.perf_counter()
        segs, _ = model.transcribe(audio, language="id", beam_size=5)
        teks = " ".join(s.text.strip() for s in segs)
        dt = time.perf_counter() - t0
        print(f"  run {i + 1}: {dt:.2f} s untuk {len(audio) / 16000:.1f} s audio -> {teks}")


def cek_audio():
    import sounddevice as sd
    print("\nPerangkat input (sounddevice):")
    print(f"  default input: {sd.default.device[0]}")
    for i, d in enumerate(sd.query_devices()):
        if d["max_input_channels"] > 0 and sd.query_hostapis(d["hostapi"])["name"] == "Windows WASAPI":
            print(f"  [{i}] {d['name']}  ({int(d['default_samplerate'])} Hz)")

    import pyaudiowpatch as pyaudio
    p = pyaudio.PyAudio()
    try:
        print("\nPerangkat loopback WASAPI (pyaudiowpatch):")
        for d in p.get_loopback_device_info_generator():
            print(f"  [{d['index']}] {d['name']}  ({int(d['defaultSampleRate'])} Hz, {d['maxInputChannels']} ch)")
    finally:
        p.terminate()


if __name__ == "__main__":
    dirs = setup_cuda_dlls()
    print(f"Folder DLL CUDA yang didaftarkan: {dirs or 'TIDAK ADA'}\n")
    if not cek_import():
        sys.exit("\nAda library yang gagal di-import. Cek ulang instalasi.")
    if cek_gpu():
        cek_model()
    else:
        print("GPU tidak terdeteksi oleh CTranslate2. Cek driver / paket nvidia-*.")
    cek_audio()
