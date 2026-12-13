"""
VAD (Voice Activity Detection) streaming dengan Silero.

Silero VAD adalah jaringan kecil (encoder + LSTM) yang memberi probabilitas "ada suara
orang bicara" untuk setiap jendela 512 sampel (32 ms pada 16 kHz). Model ONNX-nya sudah
ikut terpasang bersama faster-whisper, jadi tidak perlu torch.

Kenapa tidak memakai pemanggil bawaan faster-whisper langsung?
  Pemanggil bawaan (SileroVADModel.__call__) dibuat untuk memproses SATU file utuh: setiap
  kali dipanggil, memori LSTM (h, c) di-reset ke nol. Di pipeline streaming kita memanggilnya
  setiap ~100 ms, sehingga LSTM selalu "lupa" dan probabilitas bicara jatuh. Akibatnya bicara
  dianggap hening, ucapan terpotong-potong, dan sebagian kalimat tidak terdeteksi sama sekali.
  (Bug ini ditemukan saat evaluasi FLEURS: WER streaming 20% vs offline 7,6%.)

Kelas di bawah menyimpan h, c, dan 64 sampel konteks dari jendela terakhir di antara
panggilan, sehingga hasil per potongan sama dengan hasil memproses seluruh audio sekaligus.
"""

import numpy as np

WINDOW = 512   # sampel per jendela (32 ms)
CONTEXT = 64   # sampel dari jendela sebelumnya yang ikut dimasukkan (aturan model Silero v5/v6)


class StreamingVAD:
    def __init__(self):
        from faster_whisper.vad import get_vad_model
        self.session = get_vad_model().session  # sesi onnxruntime (CPU)
        self.reset()

    def reset(self):
        self.h = np.zeros((1, 1, 128), dtype=np.float32)   # memori LSTM
        self.c = np.zeros((1, 1, 128), dtype=np.float32)
        self.context = np.zeros(CONTEXT, dtype=np.float32)  # ekor jendela terakhir

    def __call__(self, audio: np.ndarray) -> np.ndarray:
        """audio: float32 16 kHz, panjang kelipatan 512. Hasil: 1 probabilitas per jendela."""
        windows = audio.reshape(-1, WINDOW)
        # konteks tiap jendela = 64 sampel terakhir dari jendela sebelumnya
        prev_tails = np.vstack([self.context[None, :], windows[:-1, -CONTEXT:]])
        inp = np.concatenate([prev_tails, windows], axis=1)  # bentuk (jumlah_jendela, 576)
        probs, self.h, self.c = self.session.run(None, {"input": inp, "h": self.h, "c": self.c})
        self.context = windows[-1, -CONTEXT:].copy()
        return np.asarray(probs).reshape(-1)
