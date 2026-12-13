"""
Utilitas audio: membaca file dan resampling ke format yang diminta Whisper.

Whisper dilatih dengan audio 16 kHz mono, jadi semua sumber (mikrofon 48 kHz stereo,
loopback 48 kHz stereo, file m4a) diubah dulu ke 16 kHz mono float32 di rentang [-1, 1].
"""

import av
import numpy as np

SR = 16000  # sample rate yang dipakai di seluruh pipeline


def load_audio(path, sr: int = SR) -> np.ndarray:
    """Baca file audio apa pun (m4a/wav/mp3/opus) -> numpy float32 mono 16 kHz.

    Dibuat sendiri (bukan decode_audio bawaan faster-whisper) karena fungsi bawaan itu
    error dengan PyAV versi baru (lihat CLAUDE.md bagian 10). Sama dengan load_audio()
    di uji_cepat.py.
    """
    resampler = av.AudioResampler(format="s16", layout="mono", rate=sr)
    chunks = []
    with av.open(str(path)) as container:
        for frame in container.decode(audio=0):
            for out in resampler.resample(frame):
                chunks.append(out.to_ndarray().reshape(-1))
        for out in resampler.resample(None):  # keluarkan sisa sampel di dalam resampler
            chunks.append(out.to_ndarray().reshape(-1))
    return np.concatenate(chunks).astype(np.float32) / 32768.0


class StreamResampler:
    """Resampler untuk audio yang datang sepotong-sepotong (streaming).

    Kenapa tidak cukup ambil 1 dari tiap 3 sampel (48k -> 16k)? Karena frekuensi di atas
    8 kHz akan "terlipat" (aliasing) jadi bunyi palsu. Resampler FFmpeg (lewat PyAV)
    memakai filter low-pass yang benar, dan ia menyimpan keadaan di antara potongan
    sehingga sambungan antar-potongan tidak menimbulkan klik.
    """

    def __init__(self, sr_in: int, sr_out: int = SR):
        self.sr_in = sr_in
        self.resampler = av.AudioResampler(format="flt", layout="mono", rate=sr_out)

    def __call__(self, x: np.ndarray) -> np.ndarray:
        """x: float32, bentuk (n,) mono atau (n, ch) multi-channel. Hasil: float32 mono 16 kHz."""
        if x.ndim == 2:
            x = x.mean(axis=1)  # downmix ke mono: rata-rata semua channel
        x = np.ascontiguousarray(x, dtype=np.float32).reshape(1, -1)
        frame = av.AudioFrame.from_ndarray(x, format="flt", layout="mono")
        frame.sample_rate = self.sr_in
        outs = [o.to_ndarray().reshape(-1) for o in self.resampler.resample(frame)]
        return np.concatenate(outs) if outs else np.zeros(0, dtype=np.float32)
