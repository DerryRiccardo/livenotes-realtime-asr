"""
Membuat manifest evaluasi dari rekaman data uji (data/rekaman/).

Rekaman diletakkan di data/rekaman/audio/ dengan nama:
    <kode pembicara>_<id giliran>.<ext>   contoh: p02_g1.m4a (satu file = satu giliran bicara)
    <kode pembicara>_<id kalimat>.<ext>   contoh: p02_k05.m4a (kalau ada kalimat yang direkam sendiri)
Untuk file per giliran, referensinya adalah gabungan semua kalimat di giliran itu, berurutan.

Teks referensi diambil dari data/rekaman/naskah.json.
Hasil: data/rekaman/manifest.json, formatnya sama dengan manifest FLEURS
(daftar {"id", "pembicara", "audio", "ref"}, path audio relatif terhadap folder manifest),
jadi bisa langsung dipakai:
    python eval/run_eval.py --manifest data/rekaman/manifest.json --name rekaman_baseline

Pemakaian:
    python eval/build_manifest_rekaman.py
    python eval/build_manifest_rekaman.py --audio-dir data/test_data --out data/test_data/manifest.json

Rekaman satu file berisi SELURUH diskusi (mis. sesi Discord g1 -> g6 tanpa dipotong):
    python eval/build_manifest_rekaman.py --gabung data/test_data/full_discord.mp3 --out data/test_data/manifest_discord.json
Referensinya = semua kalimat semua giliran, disambung sesuai urutan_rapat di naskah.json.
"""

import argparse

import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REKAMAN = ROOT / "data" / "rekaman"
NASKAH = REKAMAN / "naskah.json"
AUDIO_EXTS = {".m4a", ".wav", ".mp3", ".ogg", ".opus", ".aac", ".flac", ".webm"}
NAME_RE = re.compile(r"^(p\d{2})_([a-z]+\d+)$", re.IGNORECASE)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--audio-dir", default=str(REKAMAN / "audio"), help="folder rekaman")
    ap.add_argument("--out", default=str(REKAMAN / "manifest.json"), help="file manifest keluaran")
    ap.add_argument("--gabung", default=None,
                    help="satu file berisi seluruh diskusi; ref = semua giliran sesuai urutan_rapat")
    args = ap.parse_args()
    AUDIO_DIR = Path(args.audio_dir).resolve()
    OUT = Path(args.out).resolve()

    naskah = json.loads(NASKAH.read_text(encoding="utf-8"))
    kalimat, blok = naskah["kalimat"], naskah["blok"]

    if args.gabung:
        # Satu item saja. Referensinya disambung per giliran supaya urutannya sama dengan
        # urutan bicara di rekaman (g1 Derry, g2 Akira, g3 Warren, g4 Derry, ...).
        f = Path(args.gabung).resolve()
        if not f.is_file():
            sys.exit(f"File {f} tidak ditemukan.")
        ref = " ".join(kalimat[k] for g in naskah["urutan_rapat"] for k in blok[g])
        item = {"id": f.stem, "pembicara": "semua", "giliran": naskah["urutan_rapat"],
                "audio": Path(os.path.relpath(f, OUT.parent)).as_posix(), "ref": ref}
        OUT.write_text(json.dumps([item], ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"1 rekaman gabungan ({len(ref.split())} kata referensi, giliran "
              f"{' -> '.join(naskah['urutan_rapat'])}) -> {OUT}")
        return

    if not AUDIO_DIR.is_dir():
        sys.exit(f"Folder {AUDIO_DIR} belum ada. Taruh rekaman di sana dulu.")

    items, dilewati = [], []
    for f in sorted(AUDIO_DIR.iterdir()):
        if f.suffix.lower() not in AUDIO_EXTS:
            continue
        m = NAME_RE.match(f.stem)
        if not m:
            dilewati.append(f"{f.name} (nama tidak sesuai pola)")
            continue
        spk, unit = m.group(1).lower(), m.group(2).lower()
        if unit in blok:
            ref = " ".join(kalimat[k] for k in blok[unit])
        elif unit in kalimat:
            ref = kalimat[unit]
        else:
            dilewati.append(f"{f.name} (id '{unit}' tidak ada di naskah)")
            continue
        items.append({
            "id": f"{spk}_{unit}",
            "pembicara": spk,
            "audio": Path(os.path.relpath(f, OUT.parent)).as_posix(),  # relatif terhadap folder manifest
            "ref": ref,
        })

    OUT.write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")

    print(f"{len(items)} rekaman masuk manifest -> {OUT}")
    # Ringkasan supaya mudah mengecek rekaman yang kurang.
    # Tiap pembicara hanya membaca giliran perannya (A/B/C), jadi yang dicek adalah giliran milik perannya.
    peran = naskah.get("peran", {})
    for spk in sorted({it["pembicara"] for it in items}):
        punya = {it["id"].split("_", 1)[1] for it in items if it["pembicara"] == spk}
        perannya = sorted({peran[u] for u in punya if u in peran})
        harus = [g for g, r in peran.items() if r in perannya]
        kurang = [g for g in harus if g not in punya]
        status = "lengkap" if not kurang else f"kurang giliran: {', '.join(kurang)}"
        print(f"  {spk} (peran {'/'.join(perannya) or '?'}): {len(punya)} file, {status}")
    belum = [g for g in naskah.get("urutan_rapat", blok) if not any(it["id"].endswith("_" + g) for it in items)]
    if belum:
        print(f"  Giliran yang belum direkam siapa pun: {', '.join(belum)}")
    for d in dilewati:
        print(f"  [dilewati] {d}")


if __name__ == "__main__":
    main()
