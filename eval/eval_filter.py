"""
Evaluasi filter kata kasar kontekstual dan penghapusan filler (CLAUDE.md 5.6).

Kata kasar: 8 kasus berlabel di naskah.json (label_kata_kasar).
  'umpatan'            -> SEHARUSNYA disensor (kelas positif)
  'literal' / 'penguat' -> TIDAK boleh disensor
Filter dijalankan pada:
  (a) teks referensi: setiap kalimat berlabel difilter sendiri-sendiri;
  (b) output ASR mentah dari hasil run (baseline, E1, ...): filter dijalankan per UCAPAN
      (baris transkrip.csv), sama persis dengan aplikasi yang memfilter seluruh teks final
      satu ucapan (server/services/session_service.py).
Untuk (b), kata target dicari lewat penyejajaran (alignment) referensi-hipotesis yang sama
dengan perhitungan WER: kata hipotesis yang sejajar dengan kata target di referensi.
Kalau ASR salah dengar (mis. "anjir" jadi kata lain), kasus itu tetap dinilai dari apakah
kata di posisi itu disensor, dan kata hasil ASR-nya ikut dicatat.

Cara mengetahui kata mana yang disensor: teks ucapan dinormalisasi dua kali, (1) mentah dan
(2) setelah disensor (filler TIDAK dibuang supaya jumlah kata sama). Sensor mengubah
"anjing" -> "a*****" -> setelah normalisasi "a", jadi posisi yang berbeda = kata yang disensor.

Precision = TP / (TP + FP), recall = TP / (TP + FN), positif = "disensor".
Jumlah kasus sangat kecil (8), jadi ini evaluasi kualitatif, bukan klaim statistik.

Pemakaian:
    python eval/eval_filter.py                      # referensi + baseline_giliran + e1_discord
    python eval/eval_filter.py baseline_giliran e1_discord e2_discord_snr10
Hasil: results/filter_eval/ (kasus_kata_kasar.csv, filler.csv, ringkasan.json)
"""

import csv
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

import jiwer

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.filters import TextFilter  # noqa: E402
from eval.wer_utils import FILLER_RE, normalize  # noqa: E402

NASKAH = json.loads((ROOT / "data" / "rekaman" / "naskah.json").read_text(encoding="utf-8"))
LABELS = {k: v for k, v in NASKAH["label_kata_kasar"].items() if k != "keterangan"}
OUT = ROOT / "results" / "filter_eval"
GILIRAN_RE = re.compile(r"^p\d{2}_(g\d+)$")

SENSOR = TextFilter(remove_fillers=False, censor=True)   # untuk mencari kata yang disensor
FILLER = TextFilter(remove_fillers=True, censor=False)   # untuk cek penghapusan filler


def censored_positions(text: str) -> tuple[list[str], set[int]]:
    """Kata ternormalisasi dari teks mentah + indeks kata yang disensor filter."""
    raw = normalize(text).split()
    cen = normalize(SENSOR.apply(text).text).split()
    assert len(raw) == len(cen), f"jumlah kata berubah setelah sensor: {text!r}"
    return raw, {i for i, (a, b) in enumerate(zip(raw, cen)) if a != b}


def target_index(sentence_words: list[str], kata: str) -> int:
    """Posisi kata target di dalam kalimat (kemunculan pertama, boleh berakhiran -nya)."""
    for i, w in enumerate(sentence_words):
        if w == kata or w == kata + "nya":
            return i
    raise ValueError(f"kata {kata!r} tidak ada di kalimat {' '.join(sentence_words)}")


def judge(label: str, censored: bool) -> str:
    should = label == "umpatan"
    return {(True, True): "TP", (False, True): "FP", (True, False): "FN", (False, False): "TN"}[
        (should, censored)]


def eval_reference() -> list[dict]:
    rows = []
    for k, lab in LABELS.items():
        text = NASKAH["kalimat"][k]
        words, cens = censored_positions(text)
        i = target_index(words, lab["kata"])
        rows.append({"kondisi": "referensi", "kalimat": k, "kata": lab["kata"], "label": lab["label"],
                     "kata_asr": words[i], "jenis_sejajar": "teks referensi",
                     "disensor": i in cens, "hasil": judge(lab["label"], i in cens),
                     "teks_dinilai": SENSOR.apply(text).text})
    return rows


def eval_run(name: str) -> tuple[list[dict], dict]:
    d = ROOT / "results" / name
    with open(d / "transkrip.csv", encoding="utf-8-sig") as f:
        utts = defaultdict(list)  # id item (file) -> daftar teks ucapan berurutan
        for r in csv.DictReader(f):
            utts[r["kalimat"]].append(r["teks"])

    rows = []
    filler = {"kondisi": name, "filler_di_referensi": 0, "filler_di_output_asr": 0,
              "dibuang_filter": 0, "sisa_setelah_filter": 0, "contoh_dibuang": []}
    for item, texts in utts.items():
        m = GILIRAN_RE.match(item)
        turns = [m.group(1)] if m else NASKAH["urutan_rapat"]  # file giliran vs seluruh rapat

        # referensi: kata ternormalisasi + posisi awal setiap kalimat
        ref_words, start = [], {}
        for g in turns:
            for k in NASKAH["blok"][g]:
                start[k] = len(ref_words)
                ref_words += normalize(NASKAH["kalimat"][k]).split()

        # hipotesis: gabungan semua ucapan, dengan indeks kata yang disensor
        hyp_words, cens, utt_of = [], set(), []
        for u, t in enumerate(texts):
            w, c = censored_positions(t)
            cens |= {len(hyp_words) + i for i in c}
            hyp_words += w
            utt_of += [u] * len(w)

        # peta: indeks kata referensi -> (indeks kata hipotesis atau None, jenis)
        align = {}
        o = jiwer.process_words(" ".join(ref_words), " ".join(hyp_words))
        for c in o.alignments[0]:
            for j in range(c.ref_start_idx, c.ref_end_idx):
                h = c.hyp_start_idx + (j - c.ref_start_idx) if c.type in ("equal", "substitute") else None
                align[j] = (h, c.type)

        for k, lab in LABELS.items():
            if k not in start:
                continue
            i = start[k] + target_index(normalize(NASKAH["kalimat"][k]).split(), lab["kata"])
            h, typ = align[i]
            censored = h is not None and h in cens
            rows.append({"kondisi": name, "kalimat": k, "kata": lab["kata"], "label": lab["label"],
                         "kata_asr": hyp_words[h] if h is not None else "",
                         "jenis_sejajar": {"equal": "sama", "substitute": "salah dengar",
                                           "delete": "hilang"}[typ],
                         "disensor": censored, "hasil": judge(lab["label"], censored),
                         "teks_dinilai": SENSOR.apply(texts[utt_of[h]]).text if h is not None else ""})

        # filler: berapa di referensi, berapa yang muncul di output ASR, berapa dibuang filter
        filler["filler_di_referensi"] += sum(bool(FILLER_RE.match(w)) for w in ref_words)
        for t in texts:
            filler["filler_di_output_asr"] += sum(bool(FILLER_RE.match(w)) for w in normalize(t).split())
            res = FILLER.apply(t)
            filler["dibuang_filter"] += len(res.fillers)
            filler["contoh_dibuang"] += res.fillers
            filler["sisa_setelah_filter"] += sum(bool(FILLER_RE.match(w)) for w in normalize(res.text).split())
    filler["contoh_dibuang"] = " ".join(filler["contoh_dibuang"])
    return rows, filler


def metrics(rows: list[dict]) -> dict:
    c = {x: sum(r["hasil"] == x for r in rows) for x in ("TP", "FP", "FN", "TN")}
    p = c["TP"] / (c["TP"] + c["FP"]) if c["TP"] + c["FP"] else None
    r = c["TP"] / (c["TP"] + c["FN"]) if c["TP"] + c["FN"] else None
    return {**c, "jumlah_kasus": len(rows), "benar": c["TP"] + c["TN"],
            "precision": round(p, 3) if p is not None else "tidak terdefinisi (tidak ada yang disensor)",
            "recall": round(r, 3) if r is not None else "tidak terdefinisi"}


def write_csv(path, rows):
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def main():
    runs = sys.argv[1:] or ["baseline_giliran", "e1_discord"]
    OUT.mkdir(parents=True, exist_ok=True)

    all_rows, fillers, summary = eval_reference(), [], {}
    summary["referensi"] = metrics(all_rows)
    for name in runs:
        rows, fil = eval_run(name)
        all_rows += rows
        fillers.append(fil)
        summary[name] = metrics(rows)

    write_csv(OUT / "kasus_kata_kasar.csv", all_rows)
    write_csv(OUT / "filler.csv", fillers)
    (OUT / "ringkasan.json").write_text(json.dumps({"kata_kasar": summary, "filler": fillers},
                                                   indent=2, ensure_ascii=False), encoding="utf-8")

    for r in all_rows:
        mark = "benar" if r["hasil"] in ("TP", "TN") else "SALAH"
        asr = "" if r["kondisi"] == "referensi" else f" | ASR: {r['kata_asr'] or '-'} ({r['jenis_sejajar']})"
        print(f"{r['kondisi']:<17} {r['kalimat']} {r['kata']:<7} {r['label']:<8} "
              f"disensor={str(r['disensor']):<5} {r['hasil']} {mark}{asr}")
    print()
    for k, m in summary.items():
        print(f"{k:<17} benar {m['benar']}/{m['jumlah_kasus']}  TP={m['TP']} FP={m['FP']} "
              f"FN={m['FN']} TN={m['TN']}  precision={m['precision']}  recall={m['recall']}")
    for f in fillers:
        print(f"filler {f['kondisi']}: referensi {f['filler_di_referensi']}, output ASR "
              f"{f['filler_di_output_asr']}, dibuang {f['dibuang_filter']}, sisa {f['sisa_setelah_filter']}")
    print(f"\nTersimpan di {OUT}")


if __name__ == "__main__":
    main()
