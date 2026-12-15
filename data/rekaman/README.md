# Data uji rekaman sendiri

Simulasi diskusi kelompok tugas Software Engineering (membuat website): 3 pembicara × 2 putaran = 6 giliran, 45 kalimat.

| Giliran | Peran | Isi | Kalimat |
|---|---|---|---|
| g1 | A (Derry, p01) | membuka diskusi, tujuan & target | k01–k08 |
| g2 | B (Akira, p02) | ide fitur & teknologi | k09–k16 |
| g3 | C (Warren, p03) | saran & pendapat | k17–k23 |
| g4 | A (Derry, p01) | pembagian tugas | k24–k31 |
| g5 | B (Akira, p02) | kendala teknis | k32–k38 |
| g6 | C (Warren, p03) | rangkuman & penutup | k39–k45 |

- `naskah.json`: teks referensi, urutan diskusi, peran tiap giliran, dan label kata kasar untuk evaluasi filter.
- Audio ada di `data/test_data/` (tidak masuk git karena ukurannya besar):
  - D-GILIRAN, satu file = satu giliran, nama `<kode pembicara>_<giliran>`: Derry `p01_g1.m4a`, `p01_g4.m4a`,
    Akira `p02_g2.m4a`, `p02_g5.m4a`, Warren `p03_g3.m4a`, `p03_g6.m4a`.
  - D-DISCORD: `full_discord.mp3`, seluruh diskusi g1 -> g6 direkam di laptop Derry selama panggilan Discord.
    Suara Akira dan Warren di file ini adalah ucapan yang sama persis dengan file giliran mereka
    (mereka merekam sendiri di HP pada saat yang sama).
- Noise ketikan untuk kondisi E2: `data/noise/noise_voice.m4a` (juga tidak masuk git).

Manifest (sudah ada di repo, dibuat ulang dengan):
```
python eval/build_manifest_rekaman.py --audio-dir data/test_data --out data/test_data/manifest.json
python eval/build_manifest_rekaman.py --gabung data/test_data/full_discord.mp3 --out data/test_data/manifest_discord.json
```
Alur evaluasi lengkap ada di README utama, bagian "Evaluasi".

Kalau ada rekaman diskusi tanpa naskah, transkrip referensinya harus ditulis manual sambil mendengarkan audionya. Jangan hanya menyalin output LiveNotes/Whisper, karena referensinya jadi bias ke model yang diuji.
