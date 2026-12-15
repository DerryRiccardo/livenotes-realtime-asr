# Bahan Analisis Hasil Evaluasi LiveNotes

Dibuat otomatis oleh `eval/build_analysis.py` dari file di `results/`. Jangan diedit manual; jalankan ulang skripnya kalau hasil berubah.

Semua kondisi: faster-whisper large-v3-turbo, `language="id"`, CUDA float16, mode streaming real-time (`eval/run_eval.py`), laptop RTX 4050 di charger. WER dihitung pada output mentah (sebelum filter) setelah normalisasi `eval/wer_utils.py`.

## 1. Data uji

| File | Pembicara | Giliran | Kalimat | Kata referensi (N) | Durasi (s) |
|---|---|---|---|---|---|
| p01_g1 | Derry | g1 | 8 | 88 | 57,2 |
| p01_g4 | Derry | g4 | 8 | 73 | 47,2 |
| p02_g2 | Akira | g2 | 8 | 83 | 39,8 |
| p02_g5 | Akira | g5 | 7 | 82 | 36,6 |
| p03_g3 | Warren | g3 | 7 | 78 | 59,6 |
| p03_g6 | Warren | g6 | 7 | 71 | 43,4 |
| full_discord | semua | g1-g6 | 45 | 475 | 275,0 |

## 2. WER per kondisi

![WER per kondisi](grafik/wer_per_kondisi.png)

| Kondisi | WER | S | D | I | N | WER tanpa filler | Selisih vs baseline |
|---|---|---|---|---|---|---|---|
| Baseline | 10,74% | 32 | 5 | 14 | 475 | 10,38% | - |
| E1 Discord | 11,58% | 32 | 8 | 15 | 475 | 11,23% | +0,84 poin |
| E2 (SNR 10 dB) | 16,00% | 56 | 10 | 10 | 475 | 15,47% | +5,26 poin |

Porsi kesalahan yang hanya **beda ejaan/penulisan** (makna sama, mis. "TemanBulu" -> "teman bulu", "nggak" -> "gak"). Kolom terakhir adalah WER jika kesalahan jenis ini tidak dihitung, sebagai gambaran berapa banyak error yang sebenarnya bukan salah dengar.

| Kondisi | Kata salah (S+D+I) | Beda ejaan | Porsi | WER tanpa beda ejaan |
|---|---|---|---|---|
| Baseline | 51 | 23 | 45,1% | 5,89% |
| E1 Discord | 55 | 17 | 30,9% | 8,00% |
| E2 (SNR 10 dB) | 76 | 20 | 26,3% | 11,79% |

## 3. WER per pembicara dan per giliran

![WER per pembicara](grafik/wer_per_pembicara.png)

| Pembicara | N | Baseline | E1 Discord | E2 (SNR 10 dB) |
|---|---|---|---|---|
| Derry (g1+g4) | 161 | 11,18% | 11,80% | 11,80% |
| Akira (g2+g5) | 165 | 7,88% | 9,09% | 16,97% |
| Warren (g3+g6) | 149 | 13,42% | 14,09% | 19,46% |

Per giliran (E1/E2: kesalahan dibagi ke giliran lewat penyejajaran, lihat `eval/per_giliran.py`):

| Giliran | Pembicara | N | Baseline | E1 Discord | E2 (SNR 10 dB) |
|---|---|---|---|---|---|
| g1 | Derry | 88 | 8,0% | 11,4% | 11,4% |
| g2 | Akira | 83 | 7,2% | 12,0% | 14,5% |
| g3 | Warren | 78 | 15,4% | 12,8% | 19,2% |
| g4 | Derry | 73 | 15,1% | 12,3% | 12,3% |
| g5 | Akira | 82 | 8,5% | 6,1% | 19,5% |
| g6 | Warren | 71 | 11,3% | 15,5% | 19,7% |

## 4. Level suara dan SNR lokal per giliran (rekaman Discord)

Posisi giliran di `full_discord.mp3` dicari dengan korelasi silang pola energi terhadap file gilirannya (r = kemiripan; 1 = identik). Level ucapan hanya dari bagian yang terdeteksi bicara (Silero VAD). SNR lokal = level ucapan giliran itu dibanding noise yang dicampur pada rentang waktu yang sama (kondisi utama E2, SNR rata-rata 10 dB).

| Giliran | Pembicara | Rentang (s) | r | Level ucapan (dBFS) | SNR lokal E2 (dB) | WER giliran E2 |
|---|---|---|---|---|---|---|
| g1 | Derry | 6,1-63,3 | 1,00 | -14,2 | 11,7 | 11,4% |
| g2 | Akira | 64,6-93,8 | 0,91 | -18,4 | 7,6 | 14,5% |
| g3 | Warren | 93,8-150,4 | 0,61 | -18,2 | 8,2 | 19,2% |
| g4 | Derry | 150,4-196,7 | 1,00 | -14,4 | 11,0 | 12,3% |
| g5 | Akira | 196,7-231,4 | 0,91 | -17,1 | 10,1 | 19,5% |
| g6 | Warren | 231,4-274,8 | 0,68 | -17,8 | 7,8 | 19,7% |

## 5. Latency dan kecepatan

![Latency per kondisi](grafik/latency_per_kondisi.png)

| Kondisi | Kata final | Partial median (s) | Partial p90 (s) | Final median (s) | Final p90 (s) | Final maks (s) | Teks pertama per ucapan median (s) | Komputasi per putaran median (s) | RTF |
|---|---|---|---|---|---|---|---|---|---|
| Baseline | 487 | 0,82 | 1,35 | 1,85 | 2,74 | 6,28 | 1,10 | 0,368 | 0,324 |
| E1 Discord | 483 | 0,86 | 1,42 | 1,83 | 2,61 | 5,08 | 1,11 | 0,362 | 0,334 |
| E2 (SNR 10 dB) | 475 | 0,91 | 1,51 | 1,87 | 2,84 | 5,73 | 1,10 | 0,361 | 0,324 |

Partial = waktu sejak ujung audio kata sampai kata itu pertama kali tampil (abu-abu). Final = sampai kata itu tetap (hitam). Teks pertama per ucapan = sejak VAD mendeteksi orang mulai bicara sampai teks pertama muncul. RTF = total waktu komputasi / durasi audio (< 1 berarti lebih cepat dari real-time).

![Latency sepanjang E1](grafik/latency_sepanjang_e1.png)

| Bagian aliran E1 | Kata | Latency final median (s) |
|---|---|---|
| Sepertiga awal | 161 | 1,88 |
| Sepertiga tengah | 161 | 1,78 |
| Sepertiga akhir | 161 | 1,85 |

## 6. Error analysis: jenis kesalahan

Jumlah KATA salah (S + D + I) per kategori. Aturan kategori ada di docstring `eval/build_analysis.py`.

![Kategori kesalahan](grafik/kategori_kesalahan.png)

| Kategori | Baseline | E1 Discord | E2 (SNR 10 dB) |
|---|---|---|---|
| Halusinasi / sisipan | 7 | 4 | 0 |
| Beda ejaan/penulisan | 23 | 17 | 20 |
| Nama orang | 6 | 8 | 9 |
| Istilah teknis/produk | 6 | 16 | 22 |
| Angka & waktu | 0 | 0 | 1 |
| Filler | 2 | 4 | 4 |
| Kata Inggris lain | 1 | 4 | 2 |
| Salah dengar lainnya | 6 | 2 | 18 |
| **Total** | 51 | 55 | 76 |

## 7. Contoh kesalahan (Reference / System Output / Error Type)

Contoh nyata dari hasil (teks sudah dinormalisasi). Daftar lengkap: `results/analisis/kesalahan_berkategori.csv`.

| Kategori | Kondisi | Reference | System Output | Error Type |
|---|---|---|---|---|
| Halusinasi / sisipan | Baseline | - | terima kasih telah menonton | Insertion |
| Halusinasi / sisipan | Baseline | - | hai | Insertion |
| Halusinasi / sisipan | Baseline | - | selamat menikmati | Insertion |
| Halusinasi / sisipan | E1 Discord | - | dari | Insertion |
| Beda ejaan/penulisan | Baseline | nyelesaiin | menyelesaikan | Substitution |
| Beda ejaan/penulisan | Baseline | cuma | cuman | Substitution |
| Beda ejaan/penulisan | Baseline | temanbulu | teman bulu | Insertion+Substitution |
| Beda ejaan/penulisan | Baseline | ngurus | mengurus | Substitution |
| Nama orang | Baseline | akira | akhirnya | Substitution |
| Nama orang | Baseline | warren | waran | Substitution |
| Nama orang | Baseline | lo derry | dari | Substitution+Deletion |
| Nama orang | Baseline | derry | dari | Substitution |
| Istilah teknis/produk | Baseline | deadlinenya | day lainnya | Insertion+Substitution |
| Istilah teknis/produk | Baseline | form | forum | Substitution |
| Istilah teknis/produk | Baseline | trello | trailer | Substitution |
| Istilah teknis/produk | Baseline | form | for | Substitution |
| Angka & waktu | E2 (SNR 10 dB) | dua | dulu | Substitution |
| Filler | Baseline | hmm | - | Deletion |
| Filler | Baseline | eee | - | Deletion |
| Filler | E1 Discord | hmm | hai | Substitution |
| Filler | E1 Discord | oke eh | - | Deletion |
| Kata Inggris lain | Baseline | good | - | Deletion |
| Kata Inggris lain | E1 Discord | progressnya | progress ya | Insertion+Substitution |
| Kata Inggris lain | E1 Discord | good job | - | Deletion |
| Salah dengar lainnya | Baseline | sip | simpuk | Substitution |
| Salah dengar lainnya | Baseline | sama halaman | dan kegemaran | Substitution |
| Salah dengar lainnya | Baseline | boleh | sanggup | Substitution |
| Salah dengar lainnya | Baseline | gue | - | Deletion |

## 8. Kesalahan yang tidak ada di baseline

Kesalahan di E1/E2 yang teks referensinya TIDAK salah di baseline (indikasi efek Discord/noise). Dihitung dalam jumlah kata salah.

| Kondisi | Kata salah | Baru (tidak salah di baseline) | Porsi | Contoh |
|---|---|---|---|---|
| E1 Discord | 55 | 22 | 40% | oke eh -> (hilang); katalog -> catalog; frontendnya -> peron endnya; backendnya -> back endnya; realtime saran -> real time sarang; derry sip -> dari simpuk; ha ... |
| E2 (SNR 10 dB) | 76 | 46 | 61% | bukan cuma crud -> cuman cerude; oke eh -> (hilang); katalog -> catalog; umur -> tumor; frontendnya -> peron endnya; nggak boleh -> gak sanggup; figma -> vigno; ... |

## 9. Evaluasi filter kata kasar dan filler

8 kasus berlabel di `naskah.json` (3 umpatan harus disensor, 5 literal/penguat tidak boleh). Karena jumlahnya kecil, ini evaluasi kualitatif.

| Teks yang difilter | Benar | TP | FP | FN | TN | Precision | Recall |
|---|---|---|---|---|---|---|---|
| Teks referensi | 7/8 | 3 | 1 | 0 | 4 | 0,750 | 1,000 |
| Baseline | 7/8 | 3 | 1 | 0 | 4 | 0,750 | 1,000 |
| E1 Discord | 7/8 | 3 | 1 | 0 | 4 | 0,750 | 1,000 |
| E2 (SNR 10 dB) | 5/8 | 1 | 1 | 2 | 4 | 0,500 | 0,333 |

| Kalimat | Kata | Label | Referensi | Baseline | E1 Discord | E2 (SNR 10 dB) |
|---|---|---|---|---|---|---|
| k05 | anjing | literal | tidak - benar | tidak - benar | tidak - benar | tidak - benar |
| k14 | monyet | literal | tidak - benar | tidak - benar | tidak - benar | tidak - benar |
| k17 | gila | penguat | disensor - **SALAH** | disensor - **SALAH** | disensor - **SALAH** | disensor - **SALAH** |
| k22 | anjing | literal | tidak - benar | tidak - benar | tidak - benar | tidak - benar |
| k33 | anjir | umpatan | disensor - benar | disensor - benar | disensor - benar | tidak - **SALAH** (ASR: kanji) |
| k36 | anjing | literal | tidak - benar | tidak - benar | tidak - benar | tidak - benar |
| k37 | anjing | umpatan | disensor - benar | disensor - benar | disensor - benar | disensor - benar |
| k43 | monyet | umpatan | disensor - benar | disensor - benar | disensor - benar | tidak - **SALAH** |

| Kondisi | Filler di referensi | Filler di output ASR | Dibuang filter | Sisa |
|---|---|---|---|---|
| Baseline | 3 | 1 | 1 | 0 |
| E1 Discord | 3 | 0 | 0 | 0 |
| E2 (SNR 10 dB) | 3 | 0 | 0 | 0 |

## 10. Analisis sensitivitas tingkat noise (pelengkap E2)

Kondisi utama E2 memakai SNR 10 dB. Sebagai pelengkap, rekaman Discord yang sama juga dicampur noise pada SNR 20 dB (ketikan pelan) dan 5 dB (ketikan keras di dekat mic). Cukup dibahas singkat.

![Sensitivitas SNR](grafik/sensitivitas_snr.png)

| Kondisi | WER | S/D/I | WER Derry | WER Akira | WER Warren | Latency final median (s) | RTF | Filter kata kasar benar |
|---|---|---|---|---|---|---|---|---|
| Tanpa noise (E1) | 11,58% | 32/8/15 | 11,8% | 9,1% | 14,1% | 1,83 | 0,334 | 7/8 |
| SNR 20 dB | 11,79% | 41/6/9 | 10,6% | 11,5% | 13,4% | 1,86 | 0,329 | 6/8 |
| SNR 10 dB | 16,00% | 56/10/10 | 11,8% | 17,0% | 19,5% | 1,87 | 0,324 | 5/8 |
| SNR 5 dB | 20,21% | 71/11/14 | 9,9% | 24,2% | 26,9% | 1,93 | 0,333 | 5/8 |

SNR lokal per giliran pada ketiga tingkat (SNR rata-rata file sama, tetapi tiap pembicara punya level suara berbeda):

![WER vs SNR lokal](grafik/wer_vs_snr_lokal.png)

| Giliran | Pembicara | SNR lokal @20 dB | @10 dB | @5 dB |
|---|---|---|---|---|
| g1 | Derry | 21,7 | 11,7 | 6,7 |
| g2 | Akira | 17,6 | 7,6 | 2,6 |
| g3 | Warren | 18,2 | 8,2 | 3,2 |
| g4 | Derry | 21,0 | 11,0 | 6,0 |
| g5 | Akira | 20,1 | 10,1 | 5,1 |
| g6 | Warren | 17,8 | 7,8 | 2,8 |
