"""
Tahap 2: transkripsi streaming di terminal.

Contoh:
    python -m app.live_terminal                       # mikrofon default (WASAPI)
    python -m app.live_terminal --list-devices        # lihat daftar mikrofon
    python -m app.live_terminal --mic 17              # pilih mikrofon tertentu
    python -m app.live_terminal --file rekaman.m4a    # putar ulang file secara real-time

Tampilan:
    baris yang sedang berjalan: teks final (putih) + teks partial (abu-abu), terus ditimpa
    saat ucapan selesai (jeda bicara): dicetak satu baris final + latency-nya
Tekan Ctrl+C untuk berhenti. Hasil latency disimpan di results/live/<waktu>/.
"""

import argparse
import os
import shutil
import sys
import threading
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.cuda_setup import setup_cuda_dlls  # noqa: E402

GREY, BOLD, DIM, RESET = "\x1b[90m", "\x1b[1m", "\x1b[2m", "\x1b[0m"
CLEAR_LINE = "\r\x1b[2K"


class TerminalPrinter:
    """Menampilkan Update di terminal. Baris 'live' ditimpa terus dengan \\r."""

    def show(self, u, lats: list[float]):
        m, s = divmod(int(u.utt_speech_start), 60)
        prefix = f"[{m:02d}:{s:02d}] {u.source}: "
        final = "".join(w.text for w in u.utt_final).strip()
        if u.utt_done:
            info = f"  {DIM}(latency final rata-rata {sum(lats) / len(lats):.2f} s){RESET}" if lats else ""
            if final:
                sys.stdout.write(f"{CLEAR_LINE}{BOLD}{prefix}{RESET}{final}{info}\n")
            else:
                sys.stdout.write(CLEAR_LINE)
        else:
            partial = "".join(w.text for w in u.partial).strip()
            # Satu baris terminal saja: kalau terlalu panjang, tampilkan bagian akhirnya
            width = shutil.get_terminal_size((100, 20)).columns - len(prefix) - 4
            total = len(final) + 1 + len(partial)
            if total > width:
                cut = total - width + 1
                if cut <= len(final):
                    final = "…" + final[cut:]
                else:
                    partial = "…" + partial[cut - len(final) - 1:]
                    final = ""
            sys.stdout.write(f"{CLEAR_LINE}{BOLD}{prefix}{RESET}{final} {GREY}{partial}{RESET}")
        sys.stdout.flush()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", help="putar ulang file audio (mode eksperimen)")
    ap.add_argument("--mic", type=int, help="indeks mikrofon (lihat --list-devices)")
    ap.add_argument("--list-devices", action="store_true")
    ap.add_argument("--model", default="large-v3-turbo")
    ap.add_argument("--device", default="cuda", choices=["cuda", "cpu"])
    ap.add_argument("--compute-type", default=None, help="default: float16 (cuda) / int8 (cpu)")
    ap.add_argument("--min-chunk", type=float, default=1.0)
    ap.add_argument("--silence-end", type=float, default=0.6)
    ap.add_argument("--speed", type=float, default=1.0, help="HANYA debugging; eksperimen resmi = 1")
    ap.add_argument("--out", default=None, help="folder hasil (default results/live/<waktu>)")
    args = ap.parse_args()

    os.system("")  # mengaktifkan warna ANSI di terminal Windows (cmd/conhost)

    from app.audio_capture import FileSource, MicSource, list_input_devices
    if args.list_devices:
        for i, name, sr in list_input_devices():
            print(f"[{i}] {name} ({sr} Hz)")
        return

    setup_cuda_dlls()
    from app.asr_engine import StreamingTranscriber, WhisperASR, run_stream
    from app.latency_log import LatencyLogger

    ctype = args.compute_type or ("float16" if args.device == "cuda" else "int8")
    print(f"Memuat model {args.model} ({args.device}, {ctype})...")
    asr = WhisperASR(args.model, device=args.device, compute_type=ctype, language="id")
    asr.warmup()

    if args.file:
        source = FileSource(args.file, speed=args.speed)
        print(f"Sumber: file {args.file} ({source.duration:.1f} s, speed {args.speed}x)")
    else:
        source = MicSource(args.mic)
        print(f"Sumber: mikrofon [{source.device}] {source.name} ({source.sr_in} Hz, {source.channels} ch)")

    out = Path(args.out) if args.out else ROOT / "results" / "live" / datetime.now().strftime("%Y%m%d_%H%M%S")
    transcriber = StreamingTranscriber(asr, source.label, min_chunk=args.min_chunk, silence_end=args.silence_end)
    logger = LatencyLogger(out, {source.label: source})
    printer = TerminalPrinter()

    def on_update(u):
        # waktu tampil diambil tepat sebelum teks ditulis ke layar
        lats = logger.record(u, time.perf_counter())
        printer.show(u, lats)

    print(f"{BOLD}● Listening{RESET} — mulai bicara. Ctrl+C untuk berhenti.\n")
    stop = threading.Event()
    try:
        run_stream(source, transcriber, on_update, stop)
    except KeyboardInterrupt:
        pass

    summary = logger.close(transcriber.total_samples / 16000)
    if getattr(source, "overflows", 0):
        print(f"\n[peringatan] {source.overflows} kali buffer mikrofon overflow (audio hilang)")
    lf, la, lu = summary["latency_final"], summary["latency_awal"], summary["latency_tampil_pertama_ucapan"]
    print(f"\n\n=== Ringkasan ({summary['durasi_audio_s']} s audio, {summary['jumlah_kata_final']} kata final) ===")
    if lf["n"]:
        print(f"Latency final per kata     : median {lf['median']} s, p90 {lf['p90']} s, mean {lf['mean']} s")
        print(f"Latency tampil pertama/kata: median {la['median']} s, p90 {la['p90']} s")
    if lu["n"]:
        print(f"Teks pertama per ucapan    : median {lu['median']} s, p90 {lu['p90']} s (n={lu['n']})")
    print(f"RTF (komputasi/durasi)     : {summary['rtf']}")
    print(f"Tersimpan di {out}")


if __name__ == "__main__":
    main()
