"""
Evaluasi WER + latency lewat MODE PUTAR ULANG (pipeline streaming yang sama dengan mikrofon).

Setiap file audio di manifest dialirkan potongan 100 ms dengan kecepatan real-time ke
StreamingTranscriber. Teks hipotesis = gabungan semua kata FINAL (kata partial tidak
dihitung karena masih bisa berubah). WER dihitung pada output ASR MENTAH (sebelum filter
filler/kata kasar), karena filter memang sengaja menghapus kata.

Contoh:
    python eval/run_eval.py --manifest ujicepat --name dev_ujicepat
    python eval/run_eval.py --manifest data/fleurs/manifest.json --name fleurs_baseline
    python eval/run_eval.py --manifest ujicepat --name dev_ujicepat_offline --mode offline

--mode offline : transkripsi sekali untuk seluruh file (BUKAN real-time). Hanya pembanding
                 untuk melihat berapa "biaya" streaming terhadap akurasi.

Hasil di results/<name>/:
    ringkasan.json   WER korpus + S/D/I/N, statistik latency, RTF, konfigurasi, perangkat
    per_kalimat.csv  referensi, hipotesis, S/D/I/H/N, WER per kalimat
    kesalahan.csv    daftar kesalahan per kata (bahan error analysis)
    kata.csv, putaran.csv, ucapan.csv, transkrip.*   data latency mentah (mode streaming)
"""

import argparse
import csv
import json
import platform
import subprocess
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.cuda_setup import setup_cuda_dlls  # noqa: E402
from eval.wer_utils import alignment_rows, normalize, strip_fillers, word_errors  # noqa: E402

UJI_CEPAT = ROOT.parent / "LiveNotes_UjiCepat"


def load_manifest(spec: str) -> list[dict]:
    """Daftar {"id", "audio", "ref"}. 'ujicepat' = s01-s10 dari folder uji cepat."""
    if spec == "ujicepat":
        refs = json.loads((UJI_CEPAT / "references.json").read_text(encoding="utf-8"))
        return [{"id": k, "audio": str(UJI_CEPAT / "audio" / f"{k}.m4a"), "ref": v}
                for k, v in sorted(refs.items())]
    path = Path(spec)
    items = json.loads(path.read_text(encoding="utf-8"))
    for it in items:  # path audio di manifest relatif terhadap folder manifest
        it["audio"] = str((path.parent / it["audio"]).resolve())
    return items


def run_streaming(asr, audio, logger, args) -> tuple[str, float, int]:
    """Alirkan satu file lewat pipeline streaming.
    Mengembalikan teks final, durasi stream, dan jumlah ucapan yang dibuang karena terlalu pendek."""
    from app.asr_engine import StreamingTranscriber, run_stream
    from app.audio_capture import FileSource

    src = FileSource(audio=audio, label="Saya")  # speed = 1 (real-time), selalu
    logger.sources["Saya"] = src
    tr = StreamingTranscriber(asr, "Saya", min_chunk=args.min_chunk, silence_end=args.silence_end,
                              use_prompt=not args.no_prompt)
    finals = []

    def on_update(u):
        logger.record(u, time.perf_counter())
        finals.extend(u.new_final)

    run_stream(src, tr, on_update, threading.Event())
    return "".join(w.text for w in finals).strip(), tr.total_samples / 16000, tr.dropped_utts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True, help="'ujicepat' atau path manifest.json")
    ap.add_argument("--name", required=True, help="nama folder hasil di results/")
    ap.add_argument("--mode", default="streaming", choices=["streaming", "offline"])
    ap.add_argument("--model", default="large-v3-turbo")
    ap.add_argument("--device", default="cuda", choices=["cuda", "cpu"])
    ap.add_argument("--min-chunk", type=float, default=1.0)
    ap.add_argument("--silence-end", type=float, default=0.6)
    ap.add_argument("--no-prompt", action="store_true", help="matikan prompt teks final sebelumnya")
    ap.add_argument("--tanpa-anti-halusinasi", action="store_true",
                    help="ablation: matikan keempat lapis anti-halusinasi (perilaku kode lama)")
    ap.add_argument("--limit", type=int, default=None, help="hanya N item pertama (debug)")
    args = ap.parse_args()

    setup_cuda_dlls()
    from app.asr_engine import MIN_SPEECH, NO_SPEECH_MAX, PROMPT_MIN_WORDS, WhisperASR
    from app.audio_utils import load_audio
    from app.latency_log import LatencyLogger

    items = load_manifest(args.manifest)[: args.limit]
    out = ROOT / "results" / args.name
    out.mkdir(parents=True, exist_ok=True)

    ctype = "float16" if args.device == "cuda" else "int8"
    print(f"Memuat {args.model} ({args.device}, {ctype}); {len(items)} item; mode {args.mode}")
    asr = WhisperASR(args.model, device=args.device, compute_type=ctype, language="id",
                     anti_hallucination=not args.tanpa_anti_halusinasi)
    asr.warmup()
    logger = LatencyLogger(out, {})

    rows, errors, total_audio, offline_compute, dropped_utts = [], [], 0.0, 0.0, 0
    for k, it in enumerate(items, 1):
        audio = load_audio(it["audio"])
        if args.mode == "streaming":
            logger.context = {"kalimat": it["id"]}
            hyp, dur, n_drop = run_streaming(asr, audio, logger, args)
            dropped_utts += n_drop
        else:
            t = time.perf_counter()
            hyp = "".join(w.text for w in asr.transcribe(audio)).strip()
            offline_compute += time.perf_counter() - t
            dur = len(audio) / 16000
        total_audio += dur

        ref_n, hyp_n = normalize(it["ref"]), normalize(hyp)
        e = word_errors(ref_n, hyp_n)
        e_nf = word_errors(strip_fillers(ref_n), strip_fillers(hyp_n))
        rows.append({"kalimat": it["id"], "referensi": it["ref"], "hipotesis": hyp,
                     "ref_norm": ref_n, "hyp_norm": hyp_n,
                     **{x: e[x] for x in "SDIHN"}, "wer": round(e["wer"], 4),
                     "wer_tanpa_filler": round(e_nf["wer"], 4),
                     "durasi_audio_s": round(len(audio) / 16000, 2)})
        for r in alignment_rows(ref_n, hyp_n):
            errors.append({"kalimat": it["id"], **r})
        print(f"[{k}/{len(items)}] {it['id']}  WER {e['wer']:.1%}  | {hyp}", flush=True)

    # WER korpus: JUMLAHKAN S, D, I, N dari semua kalimat, lalu bagi (bukan rata-rata WER per
    # kalimat, karena kalimat pendek akan berbobot terlalu besar)
    tot = {x: sum(r[x] for r in rows) for x in "SDIHN"}
    nf = [word_errors(strip_fillers(r["ref_norm"]), strip_fillers(r["hyp_norm"])) for r in rows]
    nf_tot = {x: sum(v[x] for v in nf) for x in "SDIN"}
    summary = {
        "nama_run": args.name, "waktu_run": datetime.now().isoformat(timespec="seconds"),
        "manifest": args.manifest, "jumlah_item": len(rows), "mode": args.mode,
        "konfigurasi": {"model": args.model, "device": args.device, "compute_type": ctype,
                        "language": "id", "beam_size": asr.beam_size, "min_chunk": args.min_chunk,
                        "silence_end": args.silence_end, "prompt_riwayat": not args.no_prompt,
                        "anti_halusinasi": {"aktif": asr.anti_hallucination, "min_speech_s": MIN_SPEECH, "no_speech_max": NO_SPEECH_MAX,
                                            "prompt_min_kata": PROMPT_MIN_WORDS,
                                            "jumlah_frasa_halusinasi": len(asr.hallucinations) + len(asr.hallucination_prefixes)}},
        "perangkat": {"os": platform.platform(), "python": platform.python_version(),
                      "gpu": gpu_name(args.device), "daya": power_state()},
        "wer_korpus": round((tot["S"] + tot["D"] + tot["I"]) / tot["N"], 4), **tot,
        # berapa kali tiap lapis anti-halusinasi membuang sesuatu di run ini
        "dibuang_anti_halusinasi": {"ucapan_terlalu_pendek": dropped_utts,
                                    **{f"segmen_{k}": v for k, v in asr.dropped.items()}},
        "wer_korpus_tanpa_filler": round((nf_tot["S"] + nf_tot["D"] + nf_tot["I"]) / nf_tot["N"], 4),
    }
    if args.mode == "streaming":
        summary["realtime"] = logger.close(total_audio)
    else:
        summary["realtime"] = {"durasi_audio_s": round(total_audio, 2),
                               "total_komputasi_s": round(offline_compute, 2),
                               "rtf": round(offline_compute / total_audio, 3)}

    write_csv(out / "per_kalimat.csv", rows)
    write_csv(out / "kesalahan.csv", errors)
    (out / "ringkasan.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"\n=== {args.name} ===")
    print(f"WER korpus {summary['wer_korpus']:.2%}  (S={tot['S']} D={tot['D']} I={tot['I']} N={tot['N']})"
          f"  | tanpa filler {summary['wer_korpus_tanpa_filler']:.2%}")
    rt = summary["realtime"]
    if args.mode == "streaming":
        print(f"Latency final/kata  median {rt['latency_final']['median']} s, p90 {rt['latency_final']['p90']} s")
        print(f"Latency awal/kata   median {rt['latency_awal']['median']} s, p90 {rt['latency_awal']['p90']} s")
        print(f"Teks pertama/ucapan median {rt['latency_tampil_pertama_ucapan']['median']} s")
    print(f"RTF {rt['rtf']}")
    print(f"Tersimpan di {out}")


def gpu_name(device):
    if device != "cuda":
        return None
    try:
        return subprocess.check_output(["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"],
                                       text=True).strip()
    except Exception:  # noqa: BLE001
        return "tidak diketahui"


def power_state():
    """'charger' atau 'baterai'. Di mode baterai clock GPU laptop diturunkan, sehingga
    latency/RTF bisa naik ~20-40% (terlihat saat run ulang FLEURS). Dicatat supaya hasil
    latency hanya dibandingkan antar-run dengan kondisi daya yang sama."""
    import ctypes

    class SystemPowerStatus(ctypes.Structure):
        _fields_ = [("ACLineStatus", ctypes.c_byte), ("BatteryFlag", ctypes.c_byte),
                    ("BatteryLifePercent", ctypes.c_byte), ("SystemStatusFlag", ctypes.c_byte),
                    ("BatteryLifeTime", ctypes.c_ulong), ("BatteryFullLifeTime", ctypes.c_ulong)]
    try:
        s = SystemPowerStatus()
        ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(s))
        return {1: "charger", 0: "baterai"}.get(s.ACLineStatus, "tidak diketahui")
    except Exception:  # noqa: BLE001
        return "tidak diketahui"


def write_csv(path, rows):
    if not rows:
        return
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
