# Ringkasan Eksperimen LiveNotes

Dibuat otomatis oleh `eval/build_summary.py` dari file di `results/`. Jangan diedit manual.
Semua kondisi: large-v3-turbo, `language="id"`, mode streaming `run_eval.py`, normalisasi `eval/wer_utils.py`. WER dihitung pada output ASR mentah (sebelum filter).

## 1. Semua kondisi

| Kondisi | WER | S | D | I | N | WER tanpa filler | Latency final median / p90 (s) | Latency partial pertama median (s) | RTF | Daya |
|---|---|---|---|---|---|---|---|---|---|---|
| Baseline | 10,11% | 34 | 6 | 8 | 475 | 9,75% | 1,851 / 2,779 | 0,843 | 0,318 | charger |
| E1 Discord nyata | 10,53% | 34 | 5 | 11 | 475 | 10,17% | 1,835 / 2,788 | 0,842 | 0,333 | charger |
| E2 Discord + noise campuran 10 dB (utama) | 19,58% | 64 | 14 | 15 | 475 | 19,07% | 2,061 / 3,288 | 0,96 | 0,352 | charger |
| Sensitivitas: noise campuran 20 dB | 14,53% | 49 | 10 | 10 | 475 | 13,98% | 1,875 / 2,672 | 0,884 | 0,341 | charger |
| Sensitivitas: noise campuran 5 dB | 28,84% | 89 | 29 | 19 | 475 | 28,39% | 2,229 / 4,316 | 1,052 | 0,347 | charger |
| Ablation: E2 utama tanpa anti-halusinasi | 19,58% | 65 | 12 | 16 | 475 | 19,07% | 2,006 / 3,282 | 0,935 | 0,325 | charger |
| Ablation: baseline tanpa anti-halusinasi | 10,74% | 29 | 6 | 16 | 475 | 10,38% | 1,85 / 2,811 | 0,833 | 0,334 | charger |
| Pembanding: noise ketikan saja 10 dB | 16,21% | 59 | 9 | 9 | 475 | 15,68% | 1,869 / 2,691 | 0,878 | 0,328 | charger |
| Pembanding: noise ketikan saja 20 dB | 13,47% | 48 | 8 | 8 | 475 | 12,92% | 1,86 / 2,581 | 0,869 | 0,331 | charger |
| Pembanding: noise ketikan saja 5 dB | 22,11% | 74 | 18 | 13 | 475 | 21,40% | 1,939 / 3,035 | 0,954 | 0,322 | charger |

## 2. WER per giliran

Baseline: satu file per giliran. E1/E2: satu file panjang, kesalahan dibagi ke giliran lewat penyejajaran referensi-hipotesis (lihat `eval/per_giliran.py`).

| Giliran | Pembicara | Baseline | E1 Discord nyata | E2 Discord + noise campuran 10 dB (utama) | Sensitivitas: noise campuran 20 dB | Sensitivitas: noise campuran 5 dB | Ablation: E2 utama tanpa anti-halusinasi | Ablation: baseline tanpa anti-halusinasi | Pembanding: noise ketikan saja 10 dB | Pembanding: noise ketikan saja 20 dB | Pembanding: noise ketikan saja 5 dB |
|---|---|---|---|---|---|---|---|---|---|---|---|
| g1 | Derry | 9,09% (S5 D1 I2 / N88) | 10,23% (S7 D0 I2 / N88) | 11,36% (S5 D1 I4 / N88) | 11,36% (S6 D1 I3 / N88) | 11,36% (S5 D1 I4 / N88) | 11,36% (S5 D2 I3 / N88) | 7,95% (S4 D1 I2 / N88) | 10,23% (S6 D1 I2 / N88) | 10,23% (S6 D1 I2 / N88) | 11,36% (S7 D1 I2 / N88) |
| g2 | Akira | 7,23% (S4 D1 I1 / N83) | 10,84% (S4 D3 I2 / N83) | 26,51% (S14 D8 I0 / N83) | 10,84% (S6 D3 I0 / N83) | 39,76% (S22 D11 I0 / N83) | 26,51% (S15 D3 I4 / N83) | 6,02% (S3 D1 I1 / N83) | 19,28% (S11 D3 I2 / N83) | 13,25% (S7 D3 I1 / N83) | 24,10% (S15 D3 I2 / N83) |
| g3 | Warren | 10,26% (S5 D1 I2 / N78) | 12,82% (S7 D0 I3 / N78) | 25,64% (S14 D0 I6 / N78) | 17,95% (S10 D0 I4 / N78) | 43,59% (S21 D4 I9 / N78) | 24,36% (S14 D0 I5 / N78) | 15,38% (S5 D1 I6 / N78) | 19,23% (S13 D0 I2 / N78) | 15,38% (S9 D1 I2 / N78) | 34,62% (S20 D0 I7 / N78) |
| g4 | Derry | 15,07% (S10 D0 I1 / N73) | 13,70% (S8 D0 I2 / N73) | 9,59% (S7 D0 I0 / N73) | 12,33% (S8 D0 I1 / N73) | 15,07% (S9 D2 I0 / N73) | 9,59% (S7 D0 I0 / N73) | 16,44% (S8 D1 I3 / N73) | 12,33% (S8 D0 I1 / N73) | 10,96% (S7 D0 I1 / N73) | 10,96% (S5 D2 I1 / N73) |
| g5 | Akira | 10,98% (S6 D2 I1 / N82) | 6,10% (S4 D0 I1 / N82) | 23,17% (S16 D1 I2 / N82) | 20,73% (S12 D4 I1 / N82) | 37,80% (S22 D4 I5 / N82) | 23,17% (S16 D1 I2 / N82) | 8,54% (S5 D1 I1 / N82) | 20,73% (S12 D4 I1 / N82) | 17,07% (S12 D1 I1 / N82) | 28,05% (S15 D8 I0 / N82) |
| g6 | Warren | 8,45% (S4 D1 I1 / N71) | 9,86% (S4 D2 I1 / N71) | 21,13% (S8 D4 I3 / N71) | 14,08% (S7 D2 I1 / N71) | 25,35% (S10 D7 I1 / N71) | 22,54% (S8 D6 I2 / N71) | 11,27% (S4 D1 I3 / N71) | 15,49% (S9 D1 I1 / N71) | 14,08% (S7 D2 I1 / N71) | 23,94% (S12 D4 I1 / N71) |

## 3. WER per pembicara

| Pembicara | Baseline | E1 Discord nyata | E2 Discord + noise campuran 10 dB (utama) | Sensitivitas: noise campuran 20 dB | Sensitivitas: noise campuran 5 dB | Ablation: E2 utama tanpa anti-halusinasi | Ablation: baseline tanpa anti-halusinasi | Pembanding: noise ketikan saja 10 dB | Pembanding: noise ketikan saja 20 dB | Pembanding: noise ketikan saja 5 dB |
|---|---|---|---|---|---|---|---|---|---|---|
| Derry (g1+g4) | 11,80% | 11,80% | 10,56% | 11,80% | 13,04% | 10,56% | 11,80% | 11,18% | 10,56% | 11,18% |
| Akira (g2+g5) | 9,09% | 8,48% | 24,85% | 15,76% | 38,79% | 24,85% | 7,27% | 20,00% | 15,15% | 26,06% |
| Warren (g3+g6) | 9,40% | 11,41% | 23,49% | 16,11% | 34,90% | 23,49% | 13,42% | 17,45% | 14,77% | 29,53% |

## 4a. Pembuatan kondisi E2 utama (noise campuran)

Tiga noise (ketikan, suasana ramai, percakapan) masing-masing disambung berulang dengan crossfade equal-power dari offset acak (seed tetap). Percakapan diberi SNR = target + 8 dB (dipilih dari pengukuran VAD di jeda supaya hanya sesekali tertangkap); sisa daya noise dibagi sama ke ketikan dan suasana ramai sehingga SNR total = target. Daya ucapan = rata-rata kuadrat sampel di jendela Silero VAD dengan peluang bicara >= 0.5; daya noise = seluruh noise panjang. Noise dicampur ke seluruh file.

| Noise | File | Seed | Offset awal (s) | Durasi asli (s) |
|---|---|---|---|---|
| ketikan | data\noise\noise_voice.m4a | 2026 | 51,104 | 60,99 |
| ramai | data\noise\noise_environment.m4a | 2027 | 119,656 | 190,27 |
| percakapan | data\noise\noise_vad.m4a | 2028 | 182,612 | 323,97 |

| SNR target total (dB) | SNR terukur total (dB) | SNR ketikan (dB) | SNR ramai (dB) | SNR percakapan (dB) | Skala anti-clipping |
|---|---|---|---|---|---|
| 20 | 20,0 | 23,76 | 23,76 | 28,0 | 0,9314 |
| 10 | 10,0 | 13,76 | 13,76 | 18,0 | 0,4842 |
| 5 | 5,0 | 8,76 | 8,76 | 13,0 | 0,2934 |

## 4b. Pembuatan kondisi pembanding (noise ketikan saja)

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
| e2_campuran_snr20 | 6/8 | 2 | 1 | 1 | 4 | 0,667 | 0,667 |
| e2_campuran_snr10 | 5/8 | 0 | 0 | 3 | 5 | tidak terdefinisi (tidak ada yang disensor) | 0,0 |
| e2_campuran_snr5 | 6/8 | 1 | 0 | 2 | 5 | 1,0 | 0,333 |
| e2_campuran_snr10_tanpa_antihalusinasi | 5/8 | 0 | 0 | 3 | 5 | tidak terdefinisi (tidak ada yang disensor) | 0,0 |
| e2_discord_snr20 | 5/8 | 1 | 1 | 2 | 4 | 0,5 | 0,333 |
| e2_discord_snr10 | 5/8 | 1 | 1 | 2 | 4 | 0,5 | 0,333 |
| e2_discord_snr5 | 6/8 | 2 | 1 | 1 | 4 | 0,667 | 0,667 |

Rincian per kasus: `results/filter_eval/kasus_kata_kasar.csv`.

| Filler | Di referensi | Di output ASR | Dibuang filter | Sisa |
|---|---|---|---|---|
| baseline_giliran | 3 | 1 | 1 | 0 |
| e1_discord | 3 | 0 | 0 | 0 |
| e2_campuran_snr20 | 3 | 0 | 0 | 0 |
| e2_campuran_snr10 | 3 | 0 | 0 | 0 |
| e2_campuran_snr5 | 3 | 0 | 0 | 0 |
| e2_campuran_snr10_tanpa_antihalusinasi | 3 | 0 | 0 | 0 |
| e2_discord_snr20 | 3 | 0 | 0 | 0 |
| e2_discord_snr10 | 3 | 0 | 0 | 0 |
| e2_discord_snr5 | 3 | 1 | 1 | 0 |
