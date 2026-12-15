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
| E2 20 dB | 11,79% | 41 | 6 | 9 | 475 | 11,23% | +1,05 poin |
| E2 10 dB | 16,00% | 56 | 10 | 10 | 475 | 15,47% | +5,26 poin |
| E2 5 dB | 20,21% | 71 | 11 | 14 | 475 | 19,49% | +9,47 poin |

Porsi kesalahan yang hanya **beda ejaan/penulisan** (makna sama, mis. "TemanBulu" -> "teman bulu", "nggak" -> "gak"). Kolom terakhir adalah WER jika kesalahan jenis ini tidak dihitung, sebagai gambaran berapa banyak error yang sebenarnya bukan salah dengar.

| Kondisi | Kata salah (S+D+I) | Beda ejaan | Porsi | WER tanpa beda ejaan |
|---|---|---|---|---|
| Baseline | 51 | 23 | 45,1% | 5,89% |
| E1 Discord | 55 | 17 | 30,9% | 8,00% |
| E2 20 dB | 56 | 14 | 25,0% | 8,84% |
| E2 10 dB | 76 | 20 | 26,3% | 11,79% |
| E2 5 dB | 96 | 22 | 22,9% | 15,58% |

## 3. WER per pembicara dan per giliran

![WER per pembicara](grafik/wer_per_pembicara.png)

| Pembicara | N | Baseline | E1 Discord | E2 20 dB | E2 10 dB | E2 5 dB |
|---|---|---|---|---|---|---|
| Derry (g1+g4) | 161 | 11,18% | 11,80% | 10,56% | 11,80% | 9,94% |
| Akira (g2+g5) | 165 | 7,88% | 9,09% | 11,52% | 16,97% | 24,24% |
| Warren (g3+g6) | 149 | 13,42% | 14,09% | 13,42% | 19,46% | 26,85% |

Per giliran (E1/E2: kesalahan dibagi ke giliran lewat penyejajaran, lihat `eval/per_giliran.py`):

| Giliran | Pembicara | N | Baseline | E1 Discord | E2 20 dB | E2 10 dB | E2 5 dB |
|---|---|---|---|---|---|---|---|
| g1 | Derry | 88 | 8,0% | 11,4% | 10,2% | 11,4% | 8,0% |
| g2 | Akira | 83 | 7,2% | 12,0% | 8,4% | 14,5% | 22,9% |
| g3 | Warren | 78 | 15,4% | 12,8% | 11,5% | 19,2% | 30,8% |
| g4 | Derry | 73 | 15,1% | 12,3% | 11,0% | 12,3% | 12,3% |
| g5 | Akira | 82 | 8,5% | 6,1% | 14,6% | 19,5% | 25,6% |
| g6 | Warren | 71 | 11,3% | 15,5% | 15,5% | 19,7% | 22,5% |

## 4. Level suara dan SNR lokal per giliran (rekaman Discord)

Posisi giliran di `full_discord.mp3` dicari dengan korelasi silang pola energi terhadap file gilirannya (r = kemiripan; 1 = identik). Level ucapan hanya dari bagian yang terdeteksi bicara (Silero VAD). SNR lokal = level ucapan giliran itu dibanding noise yang dicampur pada rentang waktu yang sama.

![WER vs SNR lokal](grafik/wer_vs_snr_lokal.png)

| Giliran | Pembicara | Rentang (s) | r | Level ucapan (dBFS) | SNR lokal @20 dB | @10 dB | @5 dB |
|---|---|---|---|---|---|---|---|
| g1 | Derry | 6,1-63,3 | 1,00 | -14,2 | 21,7 | 11,7 | 6,7 |
| g2 | Akira | 64,6-93,8 | 0,91 | -18,4 | 17,6 | 7,6 | 2,6 |
| g3 | Warren | 93,8-150,4 | 0,61 | -18,2 | 18,2 | 8,2 | 3,2 |
| g4 | Derry | 150,4-196,7 | 1,00 | -14,4 | 21,0 | 11,0 | 6,0 |
| g5 | Akira | 196,7-231,4 | 0,91 | -17,1 | 20,1 | 10,1 | 5,1 |
| g6 | Warren | 231,4-274,8 | 0,68 | -17,8 | 17,8 | 7,8 | 2,8 |

## 5. Latency dan kecepatan

![Latency per kondisi](grafik/latency_per_kondisi.png)

| Kondisi | Kata final | Partial median (s) | Partial p90 (s) | Final median (s) | Final p90 (s) | Final maks (s) | Teks pertama per ucapan median (s) | Komputasi per putaran median (s) | RTF |
|---|---|---|---|---|---|---|---|---|---|
| Baseline | 487 | 0,82 | 1,35 | 1,85 | 2,74 | 6,28 | 1,10 | 0,368 | 0,324 |
| E1 Discord | 483 | 0,86 | 1,42 | 1,83 | 2,61 | 5,08 | 1,11 | 0,362 | 0,334 |
| E2 20 dB | 476 | 0,86 | 1,40 | 1,86 | 2,63 | 4,50 | 1,10 | 0,365 | 0,329 |
| E2 10 dB | 475 | 0,91 | 1,51 | 1,87 | 2,84 | 5,73 | 1,10 | 0,361 | 0,324 |
| E2 5 dB | 478 | 0,96 | 1,67 | 1,93 | 2,93 | 4,96 | 1,10 | 0,369 | 0,333 |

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

| Kategori | Baseline | E1 Discord | E2 20 dB | E2 10 dB | E2 5 dB |
|---|---|---|---|---|---|
| Halusinasi / sisipan | 7 | 4 | 0 | 0 | 0 |
| Beda ejaan/penulisan | 23 | 17 | 14 | 20 | 22 |
| Nama orang | 6 | 8 | 5 | 9 | 10 |
| Istilah teknis/produk | 6 | 16 | 16 | 22 | 35 |
| Angka & waktu | 0 | 0 | 0 | 1 | 4 |
| Filler | 2 | 4 | 4 | 4 | 4 |
| Kata Inggris lain | 1 | 4 | 0 | 2 | 0 |
| Salah dengar lainnya | 6 | 2 | 17 | 18 | 21 |
| **Total** | 51 | 55 | 56 | 76 | 96 |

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
| Angka & waktu | E2 10 dB | dua | dulu | Substitution |
| Angka & waktu | E2 5 dB | kamis jam tujuh | kami | Substitution+Deletion |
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
| E2 20 dB | 56 | 30 | 54% | cuma crud -> cuman cerude; oke eh -> (hilang); frontendnya -> peron endnya; saran -> sekarang; dokumen -> dong kumen; balik -> kembali; lo -> derry go; halaman  ... |
| E2 10 dB | 76 | 46 | 61% | bukan cuma crud -> cuman cerude; oke eh -> (hilang); katalog -> catalog; umur -> tumor; frontendnya -> peron endnya; nggak boleh -> gak sanggup; figma -> vigno; ... |
| E2 5 dB | 96 | 69 | 72% | crud -> cerude; oke eh -> (hilang); katalog -> catalog; umur -> food mode; frontendnya -> peran endnya; backendnya -> paketnya; chat -> check; nggak boleh -> ud ... |

## 9. Evaluasi filter kata kasar dan filler

8 kasus berlabel di `naskah.json` (3 umpatan harus disensor, 5 literal/penguat tidak boleh). Karena jumlahnya kecil, ini evaluasi kualitatif.

| Teks yang difilter | Benar | TP | FP | FN | TN | Precision | Recall |
|---|---|---|---|---|---|---|---|
| referensi | 7/8 | 3 | 1 | 0 | 4 | 0,750 | 1,000 |
| baseline_giliran | 7/8 | 3 | 1 | 0 | 4 | 0,750 | 1,000 |
| e1_discord | 7/8 | 3 | 1 | 0 | 4 | 0,750 | 1,000 |
| e2_discord_snr20 | 6/8 | 2 | 1 | 1 | 4 | 0,667 | 0,667 |
| e2_discord_snr10 | 5/8 | 1 | 1 | 2 | 4 | 0,500 | 0,333 |
| e2_discord_snr5 | 5/8 | 1 | 1 | 2 | 4 | 0,500 | 0,333 |

| Kalimat | Kata | Label | Referensi | Baseline | E1 Discord | E2 20 dB | E2 10 dB | E2 5 dB |
|---|---|---|---|---|---|---|---|---|
| k05 | anjing | literal | tidak - benar | tidak - benar | tidak - benar | tidak - benar | tidak - benar | tidak - benar |
| k14 | monyet | literal | tidak - benar | tidak - benar | tidak - benar | tidak - benar | tidak - benar | tidak - benar |
| k17 | gila | penguat | disensor - **SALAH** | disensor - **SALAH** | disensor - **SALAH** | disensor - **SALAH** | disensor - **SALAH** | disensor - **SALAH** |
| k22 | anjing | literal | tidak - benar | tidak - benar | tidak - benar | tidak - benar | tidak - benar | tidak - benar (ASR: kanjig) |
| k33 | anjir | umpatan | disensor - benar | disensor - benar | disensor - benar | disensor - benar | tidak - **SALAH** (ASR: kanji) | tidak - **SALAH** (ASR: kanji) |
| k36 | anjing | literal | tidak - benar | tidak - benar | tidak - benar | tidak - benar | tidak - benar | tidak - benar |
| k37 | anjing | umpatan | disensor - benar | disensor - benar | disensor - benar | disensor - benar | disensor - benar | disensor - benar |
| k43 | monyet | umpatan | disensor - benar | disensor - benar | disensor - benar | tidak - **SALAH** | tidak - **SALAH** | tidak - **SALAH** |

| Kondisi | Filler di referensi | Filler di output ASR | Dibuang filter | Sisa |
|---|---|---|---|---|
| baseline_giliran | 3 | 1 | 1 | 0 |
| e1_discord | 3 | 0 | 0 | 0 |
| e2_discord_snr20 | 3 | 0 | 0 | 0 |
| e2_discord_snr10 | 3 | 0 | 0 | 0 |
| e2_discord_snr5 | 3 | 1 | 1 | 0 |
