"""
Tabel ringkasan semua kondisi eksperimen, dibuat OTOMATIS dari file hasil (bukan diketik).

Sumber angka:
  results/<kondisi>/ringkasan.json   WER, S/D/I/N, latency, RTF (dari run_eval.py)
  results/<kondisi>/per_kalimat.csv  untuk WER per giliran/pembicara (eval/per_giliran.py)
  data/kondisi/e2_campuran/ringkasan.json  SNR terukur E2 utama (eval/make_condition_noise_campuran.py)
  data/kondisi/e2_discord/ringkasan.json   SNR terukur E2 ketikan saja (eval/make_condition_noise.py)
  results/filter_eval/ringkasan.json        evaluasi filter (eval/eval_filter.py)
Kondisi yang folder hasilnya belum ada ditulis "BELUM DIJALANKAN".

Pemakaian:
    python eval/build_summary.py
Hasil: results/ringkasan_eksperimen.csv dan results/ringkasan_eksperimen.md
"""

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from eval.per_giliran import per_giliran, per_pembicara  # noqa: E402

RESULTS = ROOT / "results"
BELUM = "BELUM DIJALANKAN"

# (folder hasil, nama kondisi, keterangan audio)
KONDISI = [
    ("baseline_giliran", "Baseline", "D-GILIRAN: 6 rekaman giliran, mikrofon langsung"),
    ("e1_discord", "E1 Discord nyata", "D-DISCORD: full_discord.mp3"),
    # E2 utama = campuran tiga noise (ketikan + suasana ramai + percakapan) pada SNR total 10 dB;
    # 20 dan 5 dB hanya analisis sensitivitas (dibahas singkat)
    ("e2_campuran_snr10", "E2 Discord + noise campuran 10 dB (utama)",
     "D-DISCORD + ketikan + ramai + percakapan, SNR total 10 dB"),
    ("e2_campuran_snr20", "Sensitivitas: noise campuran 20 dB", "D-DISCORD + noise campuran, SNR total 20 dB"),
    ("e2_campuran_snr5", "Sensitivitas: noise campuran 5 dB", "D-DISCORD + noise campuran, SNR total 5 dB"),
    # Ablation: E2 utama yang sama, keempat lapis anti-halusinasi dimatikan
    ("e2_campuran_snr10_tanpa_antihalusinasi", "Ablation: E2 utama tanpa anti-halusinasi",
     "sama dengan E2 utama, run_eval.py --tanpa-anti-halusinasi"),
    # Ablation pada audio bersih: baseline yang sama, keempat lapis anti-halusinasi dimatikan
    ("baseline_giliran_tanpa_antihalusinasi", "Ablation: baseline tanpa anti-halusinasi",
     "sama dengan Baseline, run_eval.py --tanpa-anti-halusinasi"),
    # Pembanding jenis noise: ketikan saja (E2 versi awal)
    ("e2_discord_snr10", "Pembanding: noise ketikan saja 10 dB", "D-DISCORD + ketikan, SNR 10 dB"),
    ("e2_discord_snr20", "Pembanding: noise ketikan saja 20 dB", "D-DISCORD + ketikan, SNR 20 dB"),
    ("e2_discord_snr5", "Pembanding: noise ketikan saja 5 dB", "D-DISCORD + ketikan, SNR 5 dB"),
]


def load(folder: str) -> dict | None:
    f = RESULTS / folder / "ringkasan.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else None


def row_for(folder, nama, ket) -> dict:
    s = load(folder)
    base = {"kondisi": nama, "folder": folder, "audio": ket}
    if s is None:
        return {**base, "status": BELUM}
    rt = s["realtime"]
    return {**base, "status": "selesai", "waktu_run": s["waktu_run"], "daya": s["perangkat"]["daya"],
            "durasi_audio_s": rt["durasi_audio_s"], "N": s["N"], "S": s["S"], "D": s["D"], "I": s["I"],
            "wer": s["wer_korpus"], "wer_tanpa_filler": s["wer_korpus_tanpa_filler"],
            "latency_final_median_s": rt["latency_final"]["median"],
            "latency_final_p90_s": rt["latency_final"]["p90"],
            "latency_partial_pertama_median_s": rt["latency_awal"]["median"],
            "latency_partial_pertama_p90_s": rt["latency_awal"]["p90"],
            "teks_pertama_per_ucapan_median_s": rt["latency_tampil_pertama_ucapan"]["median"],
            "rtf": rt["rtf"], "anti_halusinasi_aktif": s["konfigurasi"]["anti_halusinasi"].get("aktif", True),
            **{f"dibuang_{k}": v for k, v in s.get("dibuang_anti_halusinasi", {}).items()}}


def pct(x) -> str:
    return f"{x * 100:.2f}%".replace(".", ",") if isinstance(x, float) else str(x)


def num(x) -> str:
    return str(x).replace(".", ",")


def main():
    rows = [row_for(*k) for k in KONDISI]
    fields = list(dict.fromkeys(k for r in rows for k in r))  # gabungan semua kolom, urutan tetap
    with open(RESULTS / "ringkasan_eksperimen.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields, restval="")
        w.writeheader()
        w.writerows(rows)

    md = ["# Ringkasan Eksperimen LiveNotes", "",
          "Dibuat otomatis oleh `eval/build_summary.py` dari file di `results/`. Jangan diedit manual.",
          "Semua kondisi: large-v3-turbo, `language=\"id\"`, mode streaming `run_eval.py`, normalisasi "
          "`eval/wer_utils.py`. WER dihitung pada output ASR mentah (sebelum filter).", "",
          "## 1. Semua kondisi", "",
          "| Kondisi | WER | S | D | I | N | WER tanpa filler | Latency final median / p90 (s) "
          "| Latency partial pertama median (s) | RTF | Daya |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        if r["status"] == BELUM:
            md.append(f"| {r['kondisi']} | {BELUM} | | | | | | | | | |")
            continue
        md.append(f"| {r['kondisi']} | {pct(r['wer'])} | {r['S']} | {r['D']} | {r['I']} | {r['N']} "
                  f"| {pct(r['wer_tanpa_filler'])} | {num(r['latency_final_median_s'])} / "
                  f"{num(r['latency_final_p90_s'])} | {num(r['latency_partial_pertama_median_s'])} "
                  f"| {num(r['rtf'])} | {r['daya']} |")

    # WER per giliran dan per pembicara untuk kondisi yang sudah ada
    done = [(folder, nama) for folder, nama, _ in KONDISI
            if load(folder)]
    turns = {folder: per_giliran(RESULTS / folder) for folder, _ in done}
    if turns:
        md += ["", "## 2. WER per giliran", "",
               "Baseline: satu file per giliran. E1/E2: satu file panjang, kesalahan dibagi ke giliran "
               "lewat penyejajaran referensi-hipotesis (lihat `eval/per_giliran.py`).", "",
               "| Giliran | Pembicara | " + " | ".join(n for _, n in done) + " |",
               "|---|---|" + "---|" * len(done)]
        first = turns[done[0][0]]
        for i, t in enumerate(first):
            cells = []
            for folder, _ in done:
                x = turns[folder][i]
                cells.append(f"{pct(x['wer'])} (S{x['S']} D{x['D']} I{x['I']} / N{x['N']})")
            md.append(f"| {t['giliran']} | {t['pembicara']} | " + " | ".join(cells) + " |")

        md += ["", "## 3. WER per pembicara", "",
               "| Pembicara | " + " | ".join(n for _, n in done) + " |", "|---|" + "---|" * len(done)]
        spk = {folder: per_pembicara(turns[folder]) for folder, _ in done}
        for i, p in enumerate(spk[done[0][0]]):
            md.append(f"| {p['pembicara']} ({p['giliran']}) | "
                      + " | ".join(pct(spk[folder][i]["wer"]) for folder, _ in done) + " |")

    camp = ROOT / "data" / "kondisi" / "e2_campuran" / "ringkasan.json"
    if camp.is_file():
        info = json.loads(camp.read_text(encoding="utf-8"))
        md += ["", "## 4a. Pembuatan kondisi E2 utama (noise campuran)", "", info["metode"], "",
               "| Noise | File | Seed | Offset awal (s) | Durasi asli (s) |", "|---|---|---|---|---|"]
        for n, v in info["noise"].items():
            md.append(f"| {n} | {v['file']} | {v['seed']} | {num(v['offset_awal_s'])} | {num(v['durasi_asli_s'])} |")
        names = list(info["noise"])
        md += ["", "| SNR target total (dB) | SNR terukur total (dB) | "
               + " | ".join(f"SNR {n} (dB)" for n in names) + " | Skala anti-clipping |",
               "|---|---|" + "---|" * len(names) + "---|"]
        for k in info["kondisi"]:
            md.append(f"| {k['snr_target_db']} | {num(k['snr_terukur_total_db'])} | "
                      + " | ".join(num(k["snr_terukur_per_noise_db"][n]) for n in names)
                      + f" | {num(k['skala_anti_clipping'])} |")

    e2 = ROOT / "data" / "kondisi" / "e2_discord" / "ringkasan.json"
    if e2.is_file():
        info = json.loads(e2.read_text(encoding="utf-8"))
        md += ["", "## 4b. Pembuatan kondisi pembanding (noise ketikan saja)", "", info["metode"], "",
               f"Seed {info['seed']}, offset awal noise {num(info['offset_awal_noise_s'])} s, crossfade "
               f"{num(info['crossfade_s'])} s, proporsi bagian bicara {pct(info['proporsi_bicara'])}.", "",
               "| SNR target (dB) | SNR terukur (dB) | Gain noise | Skala anti-clipping |", "|---|---|---|---|"]
        for k in info["kondisi"]:
            md.append(f"| {k['snr_target_db']} | {num(k['snr_terukur_db'])} | {num(k['gain_noise'])} "
                      f"| {num(k['skala_anti_clipping'])} |")

    fe = RESULTS / "filter_eval" / "ringkasan.json"
    if fe.is_file():
        info = json.loads(fe.read_text(encoding="utf-8"))
        md += ["", "## 5. Evaluasi filter kata kasar (8 kasus, kualitatif)", "",
               "| Teks yang difilter | Benar | TP | FP | FN | TN | Precision | Recall |",
               "|---|---|---|---|---|---|---|---|"]
        for k, m in info["kata_kasar"].items():
            md.append(f"| {k} | {m['benar']}/{m['jumlah_kasus']} | {m['TP']} | {m['FP']} | {m['FN']} "
                      f"| {m['TN']} | {num(m['precision'])} | {num(m['recall'])} |")
        md += ["", "Rincian per kasus: `results/filter_eval/kasus_kata_kasar.csv`.", "",
               "| Filler | Di referensi | Di output ASR | Dibuang filter | Sisa |", "|---|---|---|---|---|"]
        for f in info["filler"]:
            md.append(f"| {f['kondisi']} | {f['filler_di_referensi']} | {f['filler_di_output_asr']} "
                      f"| {f['dibuang_filter']} | {f['sisa_setelah_filter']} |")

    (RESULTS / "ringkasan_eksperimen.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))


if __name__ == "__main__":
    main()
