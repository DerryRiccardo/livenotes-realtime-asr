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
| Baseline | 10,11% | 34 | 6 | 8 | 475 | 9,75% | - |
| E1 Discord | 10,53% | 34 | 5 | 11 | 475 | 10,17% | +0,42 poin |
| E2 (campuran 10 dB) | 19,58% | 64 | 14 | 15 | 475 | 19,07% | +9,47 poin |

Porsi kesalahan yang hanya **beda ejaan/penulisan** (makna sama, mis. "TemanBulu" -> "teman bulu", "nggak" -> "gak"). Kolom terakhir adalah WER jika kesalahan jenis ini tidak dihitung, sebagai gambaran berapa banyak error yang sebenarnya bukan salah dengar.

| Kondisi | Kata salah (S+D+I) | Beda ejaan | Porsi | WER tanpa beda ejaan |
|---|---|---|---|---|
| Baseline | 48 | 24 | 50,0% | 5,05% |
| E1 Discord | 50 | 18 | 36,0% | 6,74% |
| E2 (campuran 10 dB) | 93 | 13 | 14,0% | 16,84% |

## 3. WER per pembicara dan per giliran

![WER per pembicara](grafik/wer_per_pembicara.png)

| Pembicara | N | Baseline | E1 Discord | E2 (campuran 10 dB) |
|---|---|---|---|---|
| Derry (g1+g4) | 161 | 11,80% | 11,80% | 10,56% |
| Akira (g2+g5) | 165 | 9,09% | 8,48% | 24,85% |
| Warren (g3+g6) | 149 | 9,40% | 11,41% | 23,49% |

Per giliran (E1/E2: kesalahan dibagi ke giliran lewat penyejajaran, lihat `eval/per_giliran.py`):

| Giliran | Pembicara | N | Baseline | E1 Discord | E2 (campuran 10 dB) |
|---|---|---|---|---|---|
| g1 | Derry | 88 | 9,1% | 10,2% | 11,4% |
| g2 | Akira | 83 | 7,2% | 10,8% | 26,5% |
| g3 | Warren | 78 | 10,3% | 12,8% | 25,6% |
| g4 | Derry | 73 | 15,1% | 13,7% | 9,6% |
| g5 | Akira | 82 | 11,0% | 6,1% | 23,2% |
| g6 | Warren | 71 | 8,5% | 9,9% | 21,1% |

## 4. Level suara dan SNR lokal per giliran (rekaman Discord)

Posisi giliran di `full_discord.mp3` dicari dengan korelasi silang pola energi terhadap file gilirannya (r = kemiripan; 1 = identik). Level ucapan hanya dari bagian yang terdeteksi bicara (Silero VAD). SNR lokal = level ucapan giliran itu dibanding noise yang dicampur pada rentang waktu yang sama (kondisi utama E2, SNR rata-rata 10 dB).

| Giliran | Pembicara | Rentang (s) | r | Level ucapan (dBFS) | SNR lokal E2 (dB) | WER giliran E2 |
|---|---|---|---|---|---|---|
| g1 | Derry | 6,1-63,3 | 1,00 | -14,2 | 11,9 | 11,4% |
| g2 | Akira | 64,6-93,8 | 0,91 | -18,4 | 7,4 | 26,5% |
| g3 | Warren | 93,8-150,4 | 0,61 | -18,2 | 7,8 | 25,6% |
| g4 | Derry | 150,4-196,7 | 1,00 | -14,4 | 11,6 | 9,6% |
| g5 | Akira | 196,7-231,4 | 0,91 | -17,1 | 9,5 | 23,2% |
| g6 | Warren | 231,4-274,8 | 0,68 | -17,8 | 8,0 | 21,1% |

## 5. Latency dan kecepatan

![Latency per kondisi](grafik/latency_per_kondisi.png)

| Kondisi | Kata final | Partial median (s) | Partial p90 (s) | Final median (s) | Final p90 (s) | Final maks (s) | Teks pertama per ucapan median (s) | Komputasi per putaran median (s) | RTF |
|---|---|---|---|---|---|---|---|---|---|
| Baseline | 479 | 0,84 | 1,33 | 1,85 | 2,78 | 6,25 | 1,10 | 0,365 | 0,318 |
| E1 Discord | 482 | 0,84 | 1,40 | 1,83 | 2,79 | 5,04 | 1,10 | 0,361 | 0,333 |
| E2 (campuran 10 dB) | 474 | 0,96 | 1,63 | 2,06 | 3,29 | 11,59 | 1,11 | 0,383 | 0,352 |

Partial = waktu sejak ujung audio kata sampai kata itu pertama kali tampil (abu-abu). Final = sampai kata itu tetap (hitam). Teks pertama per ucapan = sejak VAD mendeteksi orang mulai bicara sampai teks pertama muncul. RTF = total waktu komputasi / durasi audio (< 1 berarti lebih cepat dari real-time).

![Latency sepanjang E1](grafik/latency_sepanjang_e1.png)

| Bagian aliran E1 | Kata | Latency final median (s) |
|---|---|---|
| Sepertiga awal | 161 | 1,84 |
| Sepertiga tengah | 161 | 1,79 |
| Sepertiga akhir | 160 | 1,92 |

## 6. Error analysis: jenis kesalahan

Jumlah KATA salah (S + D + I) per kategori. Aturan kategori ada di docstring `eval/build_analysis.py`.

![Kategori kesalahan](grafik/kategori_kesalahan.png)

| Kategori | Baseline | E1 Discord | E2 (campuran 10 dB) |
|---|---|---|---|
| Halusinasi / sisipan | 0 | 1 | 3 |
| Beda ejaan/penulisan | 24 | 18 | 13 |
| Nama orang | 5 | 8 | 11 |
| Istilah teknis/produk | 6 | 15 | 39 |
| Angka & waktu | 0 | 0 | 0 |
| Filler | 2 | 4 | 4 |
| Kata Inggris lain | 1 | 2 | 0 |
| Salah dengar lainnya | 10 | 2 | 23 |
| **Total** | 48 | 50 | 93 |

## 7. Contoh kesalahan (Reference / System Output / Error Type)

Contoh nyata dari hasil (teks sudah dinormalisasi). Daftar lengkap: `results/analisis/kesalahan_berkategori.csv`.

| Kategori | Kondisi | Reference | System Output | Error Type |
|---|---|---|---|---|
| Halusinasi / sisipan | E1 Discord | - | dari | Insertion |
| Halusinasi / sisipan | E2 (campuran 10 dB) | - | terima kasih | Insertion |
| Halusinasi / sisipan | E2 (campuran 10 dB) | - | buku | Insertion |
| Beda ejaan/penulisan | Baseline | cuma | cuman | Substitution |
| Beda ejaan/penulisan | Baseline | temanbulu | teman bulu | Insertion+Substitution |
| Beda ejaan/penulisan | Baseline | ngurus | mengurus | Substitution |
| Beda ejaan/penulisan | Baseline | dipush | di push | Insertion+Substitution |
| Nama orang | Baseline | akira | akhira | Substitution |
| Nama orang | Baseline | akira | akhirnya | Substitution |
| Nama orang | Baseline | warren | waran | Substitution |
| Nama orang | Baseline | derry | dari | Substitution |
| Istilah teknis/produk | Baseline | deadlinenya | day lainnya | Insertion+Substitution |
| Istilah teknis/produk | Baseline | form | forum | Substitution |
| Istilah teknis/produk | Baseline | trello | trailer | Substitution |
| Istilah teknis/produk | Baseline | form | empat | Substitution |
| Filler | Baseline | hmm | - | Deletion |
| Filler | Baseline | eee | - | Deletion |
| Filler | E1 Discord | hmm | hai | Substitution |
| Filler | E1 Discord | oke eh | - | Deletion |
| Kata Inggris lain | Baseline | good | - | Deletion |
| Kata Inggris lain | E1 Discord | progressnya | progress ya | Insertion+Substitution |
| Salah dengar lainnya | Baseline | nyelesaiin | nyelesain | Substitution |
| Salah dengar lainnya | Baseline | sip | simpuk | Substitution |
| Salah dengar lainnya | Baseline | sama halaman | dan kegemaran | Substitution |
| Salah dengar lainnya | Baseline | boleh | sanggup | Substitution |

## 8. Kesalahan yang tidak ada di baseline

Kesalahan di E1/E2 yang teks referensinya TIDAK salah di baseline (indikasi efek Discord/noise). Dihitung dalam jumlah kata salah.

| Kondisi | Kata salah | Baru (tidak salah di baseline) | Porsi | Contoh |
|---|---|---|---|---|
| E1 Discord | 50 | 20 | 40% | cuma crud -> cuman cerude; oke eh -> (hilang); frontendnya -> peron endnya; backendnya -> back endnya; realtime saran -> real time sarang; derry sip -> dari sim ... |
| E2 (campuran 10 dB) | 93 | 72 | 77% | cuma crud -> cuman cerude; oke eh -> (hilang); gue fitur utamanya -> wifi terutamanya; umur -> tumor; frontendnya -> perangannya; responsive di hp backendnya -> ... |

## 9. Evaluasi filter kata kasar dan filler

8 kasus berlabel di `naskah.json` (3 umpatan harus disensor, 5 literal/penguat tidak boleh). Karena jumlahnya kecil, ini evaluasi kualitatif.

| Teks yang difilter | Benar | TP | FP | FN | TN | Precision | Recall |
|---|---|---|---|---|---|---|---|
| Teks referensi | 7/8 | 3 | 1 | 0 | 4 | 0,750 | 1,000 |
| Baseline | 7/8 | 3 | 1 | 0 | 4 | 0,750 | 1,000 |
| E1 Discord | 7/8 | 3 | 1 | 0 | 4 | 0,750 | 1,000 |
| E2 (campuran 10 dB) | 5/8 | 0 | 0 | 3 | 5 | tidak terdefinisi (tidak ada yang disensor) | 0,000 |

| Kalimat | Kata | Label | Referensi | Baseline | E1 Discord | E2 (campuran 10 dB) |
|---|---|---|---|---|---|---|
| k05 | anjing | literal | tidak - benar | tidak - benar | tidak - benar | tidak - benar |
| k14 | monyet | literal | tidak - benar | tidak - benar | tidak - benar | tidak - benar |
| k17 | gila | penguat | disensor - **SALAH** | disensor - **SALAH** | disensor - **SALAH** | tidak - benar (ASR: iya) |
| k22 | anjing | literal | tidak - benar | tidak - benar | tidak - benar | tidak - benar |
| k33 | anjir | umpatan | disensor - benar | disensor - benar | disensor - benar | tidak - **SALAH** (ASR: kanji) |
| k36 | anjing | literal | tidak - benar | tidak - benar | tidak - benar | tidak - benar |
| k37 | anjing | umpatan | disensor - benar | disensor - benar | disensor - benar | tidak - **SALAH** |
| k43 | monyet | umpatan | disensor - benar | disensor - benar | disensor - benar | tidak - **SALAH** |

| Kondisi | Filler di referensi | Filler di output ASR | Dibuang filter | Sisa |
|---|---|---|---|---|
| Baseline | 3 | 1 | 1 | 0 |
| E1 Discord | 3 | 0 | 0 | 0 |
| E2 (campuran 10 dB) | 3 | 0 | 0 | 0 |

## 10. Analisis sensitivitas tingkat noise (pelengkap E2)

Kondisi utama E2 memakai SNR total 10 dB. Sebagai pelengkap, rekaman Discord yang sama juga dicampur noise campuran yang sama pada SNR total 20 dB (lebih pelan) dan 5 dB (lebih keras). Cukup dibahas singkat.

![Sensitivitas SNR](grafik/sensitivitas_snr.png)

| Kondisi | WER | S/D/I | WER Derry | WER Akira | WER Warren | Latency final median (s) | RTF | Filter kata kasar benar |
|---|---|---|---|---|---|---|---|---|
| Tanpa noise (E1) | 10,53% | 34/5/11 | 11,8% | 8,5% | 11,4% | 1,83 | 0,333 | 7/8 |
| SNR 20 dB | 14,53% | 49/10/10 | 11,8% | 15,8% | 16,1% | 1,88 | 0,341 | 6/8 |
| SNR 10 dB | 19,58% | 64/14/15 | 10,6% | 24,9% | 23,5% | 2,06 | 0,352 | 5/8 |
| SNR 5 dB | 28,84% | 89/29/19 | 13,0% | 38,8% | 34,9% | 2,23 | 0,347 | 6/8 |

SNR lokal per giliran pada ketiga tingkat (SNR rata-rata file sama, tetapi tiap pembicara punya level suara berbeda):

![WER vs SNR lokal](grafik/wer_vs_snr_lokal.png)

| Giliran | Pembicara | SNR lokal @20 dB | @10 dB | @5 dB |
|---|---|---|---|---|
| g1 | Derry | 21,9 | 11,9 | 6,9 |
| g2 | Akira | 17,4 | 7,4 | 2,4 |
| g3 | Warren | 17,8 | 7,8 | 2,8 |
| g4 | Derry | 21,6 | 11,6 | 6,6 |
| g5 | Akira | 19,5 | 9,5 | 4,5 |
| g6 | Warren | 18,0 | 8,0 | 3,0 |

## 11. Pengaruh jenis noise (SNR total sama, 10 dB)

Audio Discord sama persis; yang berbeda hanya isi noise-nya. Ketikan saja = versi awal E2; campuran = ketikan + suasana ramai + percakapan pelan (E2 utama).

| Kondisi | WER | S | D | I | WER Derry | WER Akira | WER Warren | Latency final median (s) |
|---|---|---|---|---|---|---|---|---|
| Tanpa noise (E1) | 10,53% | 34 | 5 | 11 | 11,8% | 8,5% | 11,4% | 1,83 |
| Ketikan saja 10 dB | 16,21% | 59 | 9 | 9 | 11,2% | 20,0% | 17,4% | 1,87 |
| Campuran 10 dB | 19,58% | 64 | 14 | 15 | 10,6% | 24,9% | 23,5% | 2,06 |

## 12. Teks di luar ucapan asli dan ablation anti-halusinasi

Kata di luar ucapan = kata final yang waktunya tidak menyentuh bagian bicara rekaman Discord ASLI (Silero VAD pada file tanpa noise, dilebarkan 0,5 s). Kata ini pasti bukan ucapan peserta rapat: bisa halusinasi Whisper atau ucapan percakapan latar yang ikut tertangkap. Frasa halusinasi = baris transkrip yang memuat frasa di `data/wordlists/halusinasi.txt`. Daftar lengkap: `results/analisis/teks_di_luar_ucapan.csv`.

| Kondisi | Kata final | Kata di luar ucapan | Per menit | Ucapan berisi frasa halusinasi |
|---|---|---|---|---|
| E1 Discord | 482 | 0 | 0,00 | 0 |
| SNR 20 dB | 477 | 2 | 0,44 | 0 |
| SNR 10 dB | 474 | 2 | 0,44 | 0 |
| SNR 5 dB | 464 | 4 | 0,87 | 0 |
| Ketikan saja 10 dB | 477 | 0 | 0,00 | 0 |

Ablation: E2 utama (campuran 10 dB) dijalankan dua kali, keempat lapis anti-halusinasi dimatikan (`run_eval.py --tanpa-anti-halusinasi`, perilaku kode sebelum perbaikan) dan dinyalakan.

| Run | WER | S | D | I | Kata di luar ucapan | Per menit | Frasa halusinasi | Dibuang: ucapan < 0,3 s | Dibuang: no_speech | Dibuang: frasa | Dibuang: berulang | Latency final median (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Anti-halusinasi MATI | 19,58% | 65 | 12 | 16 | 4 | 0,87 | 0 | 0 | 0 | 0 | 0 | 2,01 |
| Anti-halusinasi AKTIF | 19,58% | 64 | 14 | 15 | 2 | 0,44 | 0 | 1 | 0 | 1 | 0 | 2,06 |

Contoh kata di luar ucapan:

| Run | Contoh (maks. 25 kata pertama) | Contoh frasa halusinasi |
|---|---|---|
| Anti-halusinasi MATI | Terima / kasih. / terima / kasih | - |
| Anti-halusinasi AKTIF | Terima / kasih. | - |

Ablation pada audio bersih: baseline (6 file giliran) dijalankan dengan keempat lapis anti-halusinasi dimatikan dan dinyalakan. Frasa halusinasi = ucapan final yang memuat frasa di `halusinasi.txt`.

| Run | WER | S | D | I | WER Warren | Ucapan berisi frasa halusinasi | Contoh | Dibuang: ucapan < 0,3 s | Dibuang: no_speech | Dibuang: frasa | Latency final median (s) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Anti-halusinasi MATI | 10,74% | 29 | 6 | 16 | 13,42% | 3 | Akhirnya pegang UI di Figma, sama kegembangan katalog di React selamat menikmati / Terima kasih telah menonton / Selamat menikmati | 0 | 0 | 0 | 1,85 |
| Anti-halusinasi AKTIF | 10,11% | 34 | 6 | 8 | 9,40% | 0 | - | 2 | 0 | 0 | 1,85 |
