# Daftar kata untuk filter

| File | Isi | Perlakuan |
|---|---|---|
| `kasar_selalu.txt` | umpatan / kata vulgar | selalu disensor (`b******`) |
| `kasar_inggris.txt` | umpatan bahasa Inggris | selalu disensor; dicocokkan sebagai **awalan** (fuck → fucking) |
| `kasar_ambigu.txt` | kata yang bisa umpatan atau makna harfiah (hewan, makhluk halus, "gila") | disensor hanya bila konteksnya umpatan |
| `filler.txt` | bentuk dasar filler (eh, ehm, hmm, anu, ...) | dibuang dari teks terfilter |
| `halusinasi.txt` | frasa halusinasi khas Whisper ("terima kasih telah menonton", "selamat menikmati", ...); baris diakhiri `*` = awalan | segmen ASR yang isinya **hanya** frasa ini dibuang sebelum tampil (dipakai `app/asr_engine.py`, bukan filter teks) |

Kata yang tidak ada di daftar kasar dianggap **biasa**. `bukan_kasar.txt` berisi pengecualian:
kata yang tidak pernah disensor walaupun cocok dengan daftar (mis. *shiitake* yang diawali "shit").

## Sumber dan kurasi

Daftar kasar dikurasi dari `abusive.csv` milik Ibrohim & Budi (2019),
*Multi-label Hate Speech and Abusive Language Detection in Indonesian Twitter*:
https://github.com/okkyibrohim/id-multi-label-hate-speech-and-abusive-language-detection

Dataset itu berasal dari tweet ujaran kebencian, sehingga berisi banyak kata yang dalam
diskusi tugas kelompok bermakna netral (mis. *sampah, asing, rezim, komunis, seks, kejam,
cacat, buta, gendut*). Kata-kata itu **tidak** dimasukkan, karena menyensornya akan merusak
catatan diskusi biasa ("data sampah", "pengguna asing"). Kata bertanda `[tambahan]` tidak ada
di dataset tetapi umum di percakapan mahasiswa (mis. *cuk, asu, anjrit, goblog*).

Mengubah daftar tidak perlu mengubah kode: cukup edit file teks ini (satu kata per baris).
