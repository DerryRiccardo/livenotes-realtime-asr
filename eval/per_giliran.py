"""
WER per giliran (g1-g6) dan per pembicara dari hasil run_eval.py.

- Baseline (6 file giliran): satu file = satu giliran, jadi S/D/I/N tiap baris
  per_kalimat.csv langsung menjadi angka giliran itu.
- E1/E2 (satu file panjang full_discord): file TIDAK dipotong. Referensi lengkap
  disusun dari teks tiap giliran (sudah dinormalisasi), sehingga setiap kata referensi
  tahu milik giliran siapa. Setelah referensi dan hipotesis disejajarkan (jiwer, sama
  dengan perhitungan WER korpus):
    * kata benar (H), substitusi (S), dan deletion (D) -> giliran pemilik kata referensi;
    * insertion (I) tidak punya kata referensi -> dimasukkan ke giliran kata referensi
      TEPAT SEBELUMNYA (insertion di paling awal -> giliran pertama).
  Jumlah S/D/I/N semua giliran = angka korpus, jadi tidak ada error yang hilang/dobel.
  Keterbatasan: insertion tepat di perbatasan dua giliran bisa masuk ke giliran sebelumnya.

Pemakaian:
    python eval/per_giliran.py baseline_giliran e1_discord
    -> menulis results/<nama>/per_giliran.csv
"""

import csv
import json
import re
import sys
from pathlib import Path

import jiwer

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from eval.wer_utils import normalize  # noqa: E402

NASKAH = json.loads((ROOT / "data" / "rekaman" / "naskah.json").read_text(encoding="utf-8"))
GILIRAN_RE = re.compile(r"^p\d{2}_(g\d+)$")


def turn_text(g: str) -> str:
    return " ".join(NASKAH["kalimat"][k] for k in NASKAH["blok"][g])


def speaker_of(g: str) -> str:
    return NASKAH["pembicara"][NASKAH["peran"][g]]["nama"]


def split_by_turn(hyp_norm: str) -> dict[str, dict]:
    """Bagi S/D/I/H hipotesis satu file panjang (seluruh rapat) ke giliran g1-g6."""
    order = NASKAH["urutan_rapat"]
    owner, ref_words = [], []  # owner[i] = giliran pemilik kata referensi ke-i
    for g in order:
        words = normalize(turn_text(g)).split()
        ref_words += words
        owner += [g] * len(words)

    counts = {g: {"S": 0, "D": 0, "I": 0, "H": 0} for g in order}
    o = jiwer.process_words(" ".join(ref_words), hyp_norm)
    for c in o.alignments[0]:
        if c.type == "insert":
            g = owner[max(c.ref_start_idx - 1, 0)]
            counts[g]["I"] += c.hyp_end_idx - c.hyp_start_idx
            continue
        key = {"equal": "H", "substitute": "S", "delete": "D"}[c.type]
        for i in range(c.ref_start_idx, c.ref_end_idx):
            counts[owner[i]][key] += 1
    return counts


def per_giliran(result_dir: Path) -> list[dict]:
    with open(result_dir / "per_kalimat.csv", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))

    counts = {}
    for r in rows:
        m = GILIRAN_RE.match(r["kalimat"])
        if m:  # file per giliran
            counts[m.group(1)] = {x: int(r[x]) for x in "SDIH"}
        else:  # file seluruh rapat
            counts.update(split_by_turn(r["hyp_norm"]))

    out = []
    for g in NASKAH["urutan_rapat"]:
        if g not in counts:
            continue
        c = counts[g]
        n = c["S"] + c["D"] + c["H"]
        out.append({"giliran": g, "pembicara": speaker_of(g), **c, "N": n,
                    "wer": round((c["S"] + c["D"] + c["I"]) / n, 4)})
    return out


def per_pembicara(turns: list[dict]) -> list[dict]:
    """Gabung giliran milik pembicara yang sama (jumlahkan S/D/I/N, bukan rata-rata WER)."""
    out = {}
    for t in turns:
        p = out.setdefault(t["pembicara"], {"pembicara": t["pembicara"], "giliran": [],
                                            "S": 0, "D": 0, "I": 0, "H": 0, "N": 0})
        p["giliran"].append(t["giliran"])
        for x in "SDIHN":
            p[x] += t[x]
    for p in out.values():
        p["wer"] = round((p["S"] + p["D"] + p["I"]) / p["N"], 4)
        p["giliran"] = "+".join(p["giliran"])
    return list(out.values())


def main():
    for name in sys.argv[1:]:
        d = ROOT / "results" / name
        turns = per_giliran(d)
        with open(d / "per_giliran.csv", "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=list(turns[0].keys()))
            w.writeheader()
            w.writerows(turns)
        print(f"\n{name}")
        for t in turns:
            print(f"  {t['giliran']} {t['pembicara']:<7} WER {t['wer']:.1%}  "
                  f"(S={t['S']} D={t['D']} I={t['I']} N={t['N']})")
        for p in per_pembicara(turns):
            print(f"  {p['pembicara']:<10} WER {p['wer']:.1%}  (N={p['N']})")


if __name__ == "__main__":
    main()
