# Ringkasan Eksperimen LiveNotes

Dibuat otomatis oleh `eval/build_summary.py` dari file di `results/`. Jangan diedit manual.
Semua kondisi: large-v3-turbo, `language="id"`, mode streaming `run_eval.py`, normalisasi `eval/wer_utils.py`. WER dihitung pada output ASR mentah (sebelum filter).

## 1. Semua kondisi

| Kondisi | WER | S | D | I | N | WER tanpa filler | Latency final median / p90 (s) | Latency partial pertama median (s) | RTF | Daya |
|---|---|---|---|---|---|---|---|---|---|---|
| Baseline | 10,74% | 32 | 5 | 14 | 475 | 10,38% | 1,848 / 2,74 | 0,818 | 0,324 | charger |
| E1 Discord nyata | 11,58% | 32 | 8 | 15 | 475 | 11,23% | 1,833 / 2,611 | 0,86 | 0,334 | charger |
| E2 Discord + noise 20 dB | 11,79% | 41 | 6 | 9 | 475 | 11,23% | 1,86 / 2,635 | 0,859 | 0,329 | charger |
| E2 Discord + noise 10 dB | 16,00% | 56 | 10 | 10 | 475 | 15,47% | 1,867 / 2,844 | 0,911 | 0,324 | charger |
| E2 Discord + noise 5 dB | 20,21% | 71 | 11 | 14 | 475 | 19,49% | 1,934 / 2,927 | 0,962 | 0,333 | charger |
| E3 hotwords (opsional) | BELUM DIJALANKAN | | | | | | | | | |

## 2. WER per giliran

Baseline: satu file per giliran. E1/E2: satu file panjang, kesalahan dibagi ke giliran lewat penyejajaran referensi-hipotesis (lihat `eval/per_giliran.py`).

| Giliran | Pembicara | Baseline | E1 Discord nyata | E2 Discord + noise 20 dB | E2 Discord + noise 10 dB | E2 Discord + noise 5 dB |
|---|---|---|---|---|---|---|
| g1 | Derry | 7,95% (S4 D1 I2 / N88) | 11,36% (S6 D0 I4 / N88) | 10,23% (S6 D1 I2 / N88) | 11,36% (S6 D2 I2 / N88) | 7,95% (S4 D1 I2 / N88) |
| g2 | Akira | 7,23% (S4 D1 I1 / N83) | 12,05% (S5 D3 I2 / N83) | 8,43% (S3 D3 I1 / N83) | 14,46% (S8 D3 I1 / N83) | 22,89% (S14 D3 I2 / N83) |
| g3 | Warren | 15,38% (S5 D1 I6 / N78) | 12,82% (S7 D0 I3 / N78) | 11,54% (S7 D0 I2 / N78) | 19,23% (S12 D0 I3 / N78) | 30,77% (S18 D0 I6 / N78) |
| g4 | Derry | 15,07% (S10 D0 I1 / N73) | 12,33% (S7 D0 I2 / N73) | 10,96% (S7 D0 I1 / N73) | 12,33% (S8 D0 I1 / N73) | 12,33% (S7 D1 I1 / N73) |
| g5 | Akira | 8,54% (S5 D1 I1 / N82) | 6,10% (S3 D1 I1 / N82) | 14,63% (S11 D1 I0 / N82) | 19,51% (S13 D2 I1 / N82) | 25,61% (S16 D3 I2 / N82) |
| g6 | Warren | 11,27% (S4 D1 I3 / N71) | 15,49% (S4 D4 I3 / N71) | 15,49% (S7 D1 I3 / N71) | 19,72% (S9 D3 I2 / N71) | 22,54% (S12 D3 I1 / N71) |

## 3. WER per pembicara

| Pembicara | Baseline | E1 Discord nyata | E2 Discord + noise 20 dB | E2 Discord + noise 10 dB | E2 Discord + noise 5 dB |
|---|---|---|---|---|---|
| Derry (g1+g4) | 11,18% | 11,80% | 10,56% | 11,80% | 9,94% |
| Akira (g2+g5) | 7,88% | 9,09% | 11,52% | 16,97% | 24,24% |
| Warren (g3+g6) | 13,42% | 14,09% | 13,42% | 19,46% | 26,85% |

## 4. Pembuatan kondisi E2

Noise disambung berulang dengan crossfade equal-power, mulai dari offset acak (seed tetap). Daya ucapan = rata-rata kuadrat sampel di jendela Silero VAD dengan peluang bicara >= 0.5; daya noise = seluruh noise panjang. SNR adalah rata-rata seluruh file; noise ketikan bergelombang, jadi di bagian ketikan ramai gangguannya lebih berat.

Seed 2026, offset awal noise 51,104 s, crossfade 0,5 s, proporsi bagian bicara 58,89%.

| SNR target (dB) | SNR terukur (dB) | Gain noise | Skala anti-clipping |
|---|---|---|---|
| 20 | 20,0 | 3,7672 | 0,7573 |
| 10 | 10,0 | 11,9128 | 0,3342 |
| 5 | 5,0 | 21,1844 | 0,1946 |

## 5. Evaluasi filter kata kasar (8 kasus, kualitatif)

| Teks yang difilter | Benar | TP | FP | FN | TN | Precision | Recall |
|---|---|---|---|---|---|---|---|
| referensi | 7/8 | 3 | 1 | 0 | 4 | 0,75 | 1,0 |
| baseline_giliran | 7/8 | 3 | 1 | 0 | 4 | 0,75 | 1,0 |
| e1_discord | 7/8 | 3 | 1 | 0 | 4 | 0,75 | 1,0 |
| e2_discord_snr20 | 6/8 | 2 | 1 | 1 | 4 | 0,667 | 0,667 |
| e2_discord_snr10 | 5/8 | 1 | 1 | 2 | 4 | 0,5 | 0,333 |
| e2_discord_snr5 | 5/8 | 1 | 1 | 2 | 4 | 0,5 | 0,333 |

Rincian per kasus: `results/filter_eval/kasus_kata_kasar.csv`.

| Filler | Di referensi | Di output ASR | Dibuang filter | Sisa |
|---|---|---|---|---|
| baseline_giliran | 3 | 1 | 1 | 0 |
| e1_discord | 3 | 0 | 0 | 0 |
| e2_discord_snr20 | 3 | 0 | 0 | 0 |
| e2_discord_snr10 | 3 | 0 | 0 | 0 |
| e2_discord_snr5 | 3 | 1 | 1 | 0 |
