# LiveNotes

Catatan diskusi kelompok otomatis. LiveNotes mentranskripsi panggilan online (Discord, Zoom,
WhatsApp Desktop) secara **real-time** dan **sepenuhnya lokal** di laptop, tanpa API speech
atau layanan cloud apa pun.

Final project mata kuliah COMP6822001 Speech Recognition, BINUS University.

## Fitur

- **Transkripsi real-time**: teks sementara (abu-abu) muncul selama orang bicara, lalu menjadi
  teks final (hitam). Memakai faster-whisper `large-v3-turbo` dengan bahasa dikunci ke Indonesia,
  dan strategi streaming LocalAgreement (whisper_streaming, ÚFAL).
- **Label pembicara tanpa diarization**: suara dari mikrofon diberi label **Saya**, suara
  dari panggilan (audio yang keluar ke headphone, ditangkap lewat WASAPI loopback) diberi label
  **Peserta lain**.
- **Filter teks**: membuang filler ("eh", "ehm", "anu") dan menyensor kata kasar sesuai
  konteks. Contoh: "anjing" sebagai umpatan disensor, "anjing" sebagai hewan tidak. Transkrip
  mentah selalu ikut disimpan.
- **Latency terlihat langsung** di layar, dan tercatat ke CSV per sesi.
- **Ekspor** catatan ke `.md` atau `.txt`, versi terfilter atau mentah.
- **Halaman Pengaturan**: pilih mikrofon dan perangkat output, tes level suara, ganti model
  (small / medium / large-v3-turbo) dan CPU/GPU, hotwords, serta toggle filter. Semuanya
  disimpan ke `config.yaml`, jadi tidak perlu mengubah kode.

## Kebutuhan sistem

| | |
|---|---|
| OS | **Windows 10/11 64-bit** (wajib, karena perekaman audio panggilan memakai WASAPI loopback) |
| Python | Anaconda atau Miniconda. setup.bat membuat env Python 3.11 sendiri |
| Node.js | versi 20 atau lebih baru (untuk membangun halaman web, sekali saat setup) |
| GPU | **Opsional.** Ada GPU NVIDIA → `large-v3-turbo` (diuji di RTX 4050 Laptop 6 GB; model memakai ±1,8 GB VRAM). Tanpa GPU → `small` di CPU |
| Disk | dengan GPU sekitar 4,5 GB (env Python ±2,4 GB termasuk DLL CUDA, model large-v3-turbo ±1,6 GB, dependensi web). Tanpa GPU lebih kecil (model small ±0,5 GB, tanpa DLL CUDA) |
| Internet | hanya saat setup (install library dan unduh model sekali). Transkripsi berjalan offline |

## Setup (sekali per laptop)

1. Install [Miniconda](https://docs.conda.io/en/latest/miniconda.html) (atau Anaconda) dan
   [Node.js](https://nodejs.org).
2. Klik dua kali **`setup.bat`** (atau jalankan dari Anaconda Prompt). Skrip ini:
   - membuat env conda `livenotes` (Python 3.11) di folder conda, bukan di folder project;
   - memasang library dari `requirements.txt`, termasuk DLL CUDA 12 (cuBLAS, cuDNN 9) kalau
     ada GPU NVIDIA, jadi CUDA Toolkit tidak perlu dipasang terpisah;
   - membangun halaman web (React);
   - mengecek instalasi dan mengunduh model default.

## Menjalankan

Klik dua kali **`run.bat`**. Server lokal menyala di `http://127.0.0.1:8000` dan browser
terbuka otomatis. Tutup jendela terminalnya untuk mematikan aplikasi.

> Jangan menjalankan `python -m server.main` dengan Python sistem. Library ASR hanya ada di
> env `livenotes`, dan run.bat selalu memakai env itu.

## Cara pakai saat diskusi online

1. **Beri tahu peserta lain** bahwa panggilan akan ditranskripsi.
2. **Pakai headphone.** Kalau suara teman keluar dari speaker laptop, suara itu ikut masuk ke
   mikrofon dan tercatat dobel sebagai "Saya".
3. Buka **Pengaturan**:
   - **Mikrofon (Saya)**: mikrofon yang kamu pakai bicara.
   - **Perangkat output**: samakan dengan *Output Device* di Discord/Zoom.
   - Tekan **Mulai tes**. Bicara, dan batang "Saya" harus bergerak. Putar suara, dan batang
     "Peserta lain" harus bergerak.
   - Opsional: isi **Hotwords** dengan istilah yang sering salah dengar (nama orang, nama
     produk, istilah mata kuliah), satu per baris.
4. Kembali ke halaman **Sesi**, tekan tombol mikrofon, lalu diskusi seperti biasa.
5. Tekan Stop. Ringkasan sesi (durasi, latency, RTF) muncul, lalu ekspor catatan ke `.md`/`.txt`.
6. Matikan audio lain (musik, video) selama panggilan, karena semua yang keluar ke perangkat
   output akan ikut ditranskripsi sebagai "Peserta lain".

Setiap sesi disimpan di `results/live/<tanggal_waktu>/`: transkrip mentah dan terfilter,
latency per kata (`kata.csv`), dan `ringkasan.json`.

## Troubleshooting

| Masalah | Penyebab dan solusi |
|---|---|
| `cublas64_12.dll not found` atau `No module named 'sounddevice'` | Server dijalankan dengan Python yang salah. Pakai `run.bat`, atau jalankan ulang `setup.bat`. |
| "Peserta lain" tidak pernah muncul | Perangkat output di Pengaturan tidak sama dengan output Discord/Zoom. Cek dengan **Tes suara**. Headset Bluetooth bisa pindah ke perangkat "Headset (…)" saat mikrofonnya dipakai; coba pilih *Output default Windows*. |
| Suara teman tercatat sebagai "Saya" juga | Suara keluar dari speaker laptop dan masuk ke mikrofon. Pakai headphone. |
| Kualitas transkripsi "Saya" turun saat memakai mic headset Bluetooth | Mode hands-free Bluetooth menurunkan kualitas mikrofon. Pakai mic laptop atau mic kabel, dan headset hanya untuk mendengar. |
| Teks muncul lambat | Di CPU, pakai model `small`. Di GPU, tutup aplikasi lain yang memakai VRAM. |
| `Gagal membuka audio` | Perangkat dicabut atau sedang dipakai eksklusif aplikasi lain. Pilih ulang perangkat di Pengaturan. |
| Halaman menampilkan "Client belum di-build" | Jalankan `setup.bat` lagi, atau `cd client && npm install && npm run build`. |
| Model gagal diunduh | Butuh internet saat pertama kali memakai sebuah model. Setelah itu model tersimpan di `%USERPROFILE%\.cache\huggingface`. |

## Struktur project

```
app/        inti ASR: sumber audio, VAD, streaming Whisper, filter teks, pencatat latency
server/     FastAPI + WebSocket (routes -> services), config.yaml, tes level suara
client/     halaman web React + TypeScript + Tailwind
eval/       evaluasi WER dan latency lewat mode putar ulang file
data/       daftar kata filter (wordlists/) dan manifest data uji
results/    hasil evaluasi resmi (results/live/ = sesi pribadi, tidak di-commit)
scripts/    cek environment dan setup
setup.bat   setup sekali per laptop
run.bat     menjalankan aplikasi
```

## Untuk pengembang

```bat
:: mode terminal (tanpa UI), juga bisa memutar ulang file audio
%PY% -m app.live_terminal --list-devices
%PY% -m app.live_terminal --file contoh.wav

:: development client dengan hot reload (server tetap jalan di port 8000)
cd client && npm run dev
```

`%PY%` = python.exe milik env `livenotes` (lokasinya tersimpan di `.livenotes_python` setelah setup).

## Evaluasi

Semua angka di laporan berasal dari perintah di bawah, dijalankan berurutan dari folder project.
Evaluasi memakai **pipeline streaming yang sama** dengan aplikasi: audio diputar ulang dengan kecepatan
real-time, jadi satu run butuh waktu sepanjang audionya (sekitar 5 menit per kondisi). Jalankan saat laptop
tersambung ke charger, karena dalam mode baterai clock GPU turun dan latency ikut naik.

Audio data uji tidak ada di repo (ukurannya besar). Letakkan dulu di `data/test_data/` dan
`data/noise/`; teks referensinya ada di `data/rekaman/naskah.json` (lihat `data/rekaman/README.md`).

```bat
:: 1. manifest: 6 file giliran (baseline) dan rekaman Discord satu file (E1)
%PY% eval\build_manifest_rekaman.py --audio-dir data\test_data --out data\test_data\manifest.json
%PY% eval\build_manifest_rekaman.py --gabung data\test_data\full_discord.mp3 --out data\test_data\manifest_discord.json

:: 2. baseline dan E1
%PY% eval\run_eval.py --manifest data\test_data\manifest.json --name baseline_giliran
%PY% eval\run_eval.py --manifest data\test_data\manifest_discord.json --name e1_discord
%PY% eval\run_eval.py --manifest data\test_data\manifest.json --name baseline_giliran_tanpa_antihalusinasi --tanpa-anti-halusinasi

:: 3. E2 utama: campur noise ketikan + suasana ramai + percakapan pelan (seed tetap);
::    10 dB = kondisi utama, 20/5 dB = sensitivitas, plus ablation tanpa anti-halusinasi
%PY% eval\make_condition_noise_campuran.py
%PY% eval\run_eval.py --manifest data\kondisi\e2_campuran\manifest_snr10.json --name e2_campuran_snr10
%PY% eval\run_eval.py --manifest data\kondisi\e2_campuran\manifest_snr20.json --name e2_campuran_snr20
%PY% eval\run_eval.py --manifest data\kondisi\e2_campuran\manifest_snr5.json --name e2_campuran_snr5
%PY% eval\run_eval.py --manifest data\kondisi\e2_campuran\manifest_snr10.json --name e2_campuran_snr10_tanpa_antihalusinasi --tanpa-anti-halusinasi

:: 4. pembanding jenis noise: ketikan saja
%PY% eval\make_condition_noise.py
%PY% eval\run_eval.py --manifest data\kondisi\e2_discord\manifest_snr10.json --name e2_discord_snr10
%PY% eval\run_eval.py --manifest data\kondisi\e2_discord\manifest_snr20.json --name e2_discord_snr20
%PY% eval\run_eval.py --manifest data\kondisi\e2_discord\manifest_snr5.json --name e2_discord_snr5

:: 5. WER per giliran, evaluasi filter, tabel ringkasan, tabel & grafik analisis
set RUNS=baseline_giliran e1_discord e2_campuran_snr20 e2_campuran_snr10 e2_campuran_snr5 e2_campuran_snr10_tanpa_antihalusinasi e2_discord_snr20 e2_discord_snr10 e2_discord_snr5
%PY% eval\per_giliran.py %RUNS%
%PY% eval\eval_filter.py %RUNS%
%PY% eval\build_summary.py
%PY% eval\build_analysis.py
```

| Hasil | Isi |
|---|---|
| `results/<kondisi>/` | ringkasan.json (WER, S/D/I/N, latency, RTF, konfigurasi), per_kalimat.csv, kesalahan.csv, data latency per kata |
| `results/filter_eval/` | hasil filter kata kasar per kasus dan penghapusan filler |
| `results/ringkasan_eksperimen.md` | tabel ringkasan semua kondisi |
| `results/analisis/analisis_hasil.md` | semua tabel analisis + grafik di `results/analisis/grafik/` |

Evaluasi tambahan dengan FLEURS (bahasa baku, bukan bagian evaluasi utama):
`%PY% eval\prepare_fleurs.py --n 50 --seed 42` lalu
`%PY% eval\run_eval.py --manifest data\fleurs\manifest.json --name fleurs_baseline`.

## Batasan

- Hanya Windows (WASAPI loopback). Versi multi-platform termasuk future work.
- Label pembicara hanya dua (Saya / Peserta lain). Beberapa peserta lain tidak dibedakan,
  karena diarization belum diterapkan.
- Filter kata kasar berbasis aturan dan daftar kata. Kata atau konteks di luar daftar bisa lolos.
- Aplikasi tidak di-deploy ke server: model dan perekaman audio harus berjalan di laptop pengguna.
