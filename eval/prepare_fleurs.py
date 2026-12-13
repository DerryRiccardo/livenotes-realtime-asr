"""
Siapkan subset FLEURS id_id (split test) untuk baseline bahasa Indonesia baku.

FLEURS (Conneau dkk., 2022): kalimat Wikipedia yang dibacakan, 16 kHz, lisensi CC BY 4.0.
https://huggingface.co/datasets/google/fleurs

Langkah:
  1. Unduh test.tsv + audio/test.tar.gz dari Hugging Face ke cache (di luar OneDrive).
     Ini hanya mengunduh DATA; transkripsi tetap dijalankan lokal.
  2. Split test berisi 687 rekaman dari 328 kalimat unik (satu kalimat dibaca 1-3 orang).
     Pilih N kalimat unik secara acak dengan seed tetap, satu rekaman per kalimat, supaya
     tidak ada kalimat yang dihitung dua kali dan subset bisa dibuat ulang persis sama.
  3. Ekstrak HANYA rekaman terpilih ke data/fleurs/audio/ (di-gitignore).
  4. Tulis manifest (id, file, referensi) ke eval/manifests/ (masuk repo).

Contoh:
    python eval/prepare_fleurs.py            # default 50 kalimat, seed 42
"""

import argparse
import csv
import json
import random
import re
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AUDIO_DIR = ROOT / "data" / "fleurs" / "audio"
MANIFEST_DIR = ROOT / "eval" / "manifests"


def fix_mojibake(text: str) -> str:
    """Perbaiki teks UTF-8 yang pernah salah dibaca sebagai Latin-1 (mis. "CochamÃ³" -> "Cochamó").

    Beberapa baris test.tsv FLEURS id_id memang rusak seperti ini di sumbernya. Kalau
    dibiarkan, Whisper yang menulis "Cochamó" dengan benar malah dihitung sebagai error.
    """
    if not re.search("[ÃÂ]", text):
        return text
    try:
        return text.encode("latin-1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return text  # bukan pola mojibake yang dikenali; biarkan apa adanya


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=50)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    from huggingface_hub import hf_hub_download
    tsv = hf_hub_download("google/fleurs", "data/id_id/test.tsv", repo_type="dataset")
    tar = hf_hub_download("google/fleurs", "data/id_id/audio/test.tar.gz", repo_type="dataset")

    # Kolom test.tsv: id, file_name, raw_transcription, transcription, phonemes, num_samples, gender
    with open(tsv, encoding="utf-8") as f:
        rows = list(csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE))
    by_sentence: dict[str, list] = {}
    for r in rows:
        by_sentence.setdefault(r[0], []).append(r)
    print(f"test.tsv: {len(rows)} rekaman, {len(by_sentence)} kalimat unik")

    rng = random.Random(args.seed)
    chosen_ids = rng.sample(sorted(by_sentence, key=int), args.n)
    chosen = [rng.choice(sorted(by_sentence[sid], key=lambda r: r[1])) for sid in chosen_ids]
    chosen.sort(key=lambda r: int(r[0]))
    wanted = {r[1] for r in chosen}

    # Ekstrak hanya file terpilih. Isi file dibaca lalu ditulis dengan nama file saja
    # (bukan tar.extract) supaya path di dalam arsip tidak bisa menulis ke luar folder.
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    found = 0
    with tarfile.open(tar, "r:gz") as t:
        for m in t:
            name = Path(m.name).name
            if m.isfile() and name in wanted:
                (AUDIO_DIR / name).write_bytes(t.extractfile(m).read())
                found += 1
                if found == len(wanted):
                    break
    if found != len(wanted):
        sys.exit(f"Hanya {found}/{len(wanted)} file ditemukan di arsip")

    manifest = [{
        "id": f"fleurs_{r[0]}",
        "fleurs_id": int(r[0]),
        "file": r[1],
        "audio": f"../../data/fleurs/audio/{r[1]}",  # relatif terhadap folder manifest
        "ref": fix_mojibake(r[2]),                    # raw_transcription (ada huruf besar & tanda baca)
        "gender": r[6],
        "durasi_s": round(int(r[5]) / 16000, 2),
    } for r in chosen]
    MANIFEST_DIR.mkdir(parents=True, exist_ok=True)
    out = MANIFEST_DIR / f"fleurs_id_test_{args.n}_seed{args.seed}.json"
    out.write_text(json.dumps(manifest, indent=1, ensure_ascii=False), encoding="utf-8")

    dur = sum(m["durasi_s"] for m in manifest)
    genders = {g: sum(m["gender"] == g for m in manifest) for g in {m["gender"] for m in manifest}}
    print(f"{len(manifest)} rekaman dipilih, total {dur / 60:.1f} menit audio, gender {genders}")
    print(f"Manifest: {out}\nAudio   : {AUDIO_DIR}")


if __name__ == "__main__":
    main()
