"""
Transkripsi streaming di terminal: mikrofon ("Saya") + audio sistem ("Peserta lain").

Contoh:
    python -m app.live_terminal                       # mikrofon + loopback output default
    python -m app.live_terminal --no-loopback         # mikrofon saja
    python -m app.live_terminal --list-devices        # daftar mikrofon & perangkat loopback
    python -m app.live_terminal --mic 17 --loopback 21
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
import traceback
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.cuda_setup import setup_cuda_dlls  # noqa: E402

GREY, BOLD, DIM, RESET = "\x1b[90m", "\x1b[1m", "\x1b[2m", "\x1b[0m"
COLORS = {"Saya": "\x1b[36m", "Peserta lain": "\x1b[33m"}  # cyan / kuning
CLEAR_LINE = "\r\x1b[2K"


class TerminalPrinter:
    """Menampilkan Update di terminal.

    Terminal hanya bisa menimpa satu baris dengan mudah, jadi baris 'live' (partial)
    selalu milik sumber yang terakhir diperbarui. Baris final setiap ucapan dicetak
    permanen. Lock mencegah dua thread menulis ke layar bersamaan.
    """

    def __init__(self, text_filter=None):
        self.lock = threading.Lock()
        # Filter hanya untuk teks FINAL; teks partial (abu-abu) tetap mentah karena masih
        # bisa berubah. None = tampilkan teks mentah.
        self.text_filter = text_filter

    def show(self, u, t_rel: float, lats: list[float]):
        """t_rel = detik sejak sesi dimulai, saat ucapan ini mulai diucapkan."""
        m, s = divmod(int(t_rel), 60)
        color = COLORS.get(u.source, "")
        prefix_plain = f"[{m:02d}:{s:02d}] {u.source}: "
        prefix = f"{BOLD}{color}{prefix_plain}{RESET}"
        final = "".join(w.text for w in u.utt_final).strip()
        if self.text_filter is not None and final:
            # filter seluruh teks final ucapan (bukan hanya kata baru), karena aturan
            # konteks butuh kata sebelum/sesudahnya ("anjing lu", "kucing sama anjing")
            final = self.text_filter.apply(final).text
        with self.lock:
            if u.utt_done:
                info = f"  {DIM}(latency final rata-rata {sum(lats) / len(lats):.2f} s){RESET}" if lats else ""
                sys.stdout.write(f"{CLEAR_LINE}{prefix}{final}{info}\n" if final else CLEAR_LINE)
            else:
                partial = "".join(w.text for w in u.partial).strip()
                # Satu baris terminal saja: kalau terlalu panjang, tampilkan bagian akhirnya
                width = shutil.get_terminal_size((100, 20)).columns - len(prefix_plain) - 4
                total = len(final) + 1 + len(partial)
                if total > width:
                    cut = total - width + 1
                    if cut <= len(final):
                        final = "…" + final[cut:]
                    else:
                        partial = "…" + partial[cut - len(final) - 1:]
                        final = ""
                sys.stdout.write(f"{CLEAR_LINE}{prefix}{final} {GREY}{partial}{RESET}")
            sys.stdout.flush()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", help="putar ulang file audio (mode eksperimen)")
    ap.add_argument("--mic", type=int, help="indeks mikrofon (lihat --list-devices)")
    ap.add_argument("--loopback", type=int, help="indeks perangkat loopback (default: output default)")
    ap.add_argument("--no-loopback", action="store_true", help="mikrofon saja")
    ap.add_argument("--list-devices", action="store_true")
    ap.add_argument("--model", default="large-v3-turbo")
    ap.add_argument("--device", default="cuda", choices=["cuda", "cpu"])
    ap.add_argument("--compute-type", default=None, help="default: float16 (cuda) / int8 (cpu)")
    ap.add_argument("--min-chunk", type=float, default=1.0)
    ap.add_argument("--silence-end", type=float, default=0.6)
    ap.add_argument("--speed", type=float, default=1.0, help="HANYA debugging; eksperimen resmi = 1")
    ap.add_argument("--raw", action="store_true", help="tampilkan teks mentah (tanpa filter)")
    ap.add_argument("--no-filler-filter", action="store_true", help="jangan buang filler")
    ap.add_argument("--no-censor", action="store_true", help="jangan sensor kata kasar")
    ap.add_argument("--seconds", type=float, default=None, help="berhenti otomatis setelah N detik")
    ap.add_argument("--out", default=None, help="folder hasil (default results/live/<waktu>)")
    args = ap.parse_args()

    os.system("")  # mengaktifkan warna ANSI di terminal Windows (cmd/conhost)

    from app.audio_capture import (FileSource, LoopbackSource, MicSource, list_input_devices,
                                   list_loopback_devices)
    if args.list_devices:
        print("Mikrofon (WASAPI):")
        for i, name, sr in list_input_devices():
            print(f"  [{i}] {name} ({sr} Hz)")
        print("Loopback (audio sistem):")
        for i, name, sr in list_loopback_devices():
            print(f"  [{i}] {name} ({sr} Hz)")
        return

    setup_cuda_dlls()
    from app.asr_engine import StreamingTranscriber, WhisperASR, run_stream
    from app.latency_log import LatencyLogger

    ctype = args.compute_type or ("float16" if args.device == "cuda" else "int8")
    print(f"Memuat model {args.model} ({args.device}, {ctype})...")
    asr = WhisperASR(args.model, device=args.device, compute_type=ctype, language="id")
    asr.warmup()

    # --- sumber audio: masing-masing akan punya transcriber dan thread sendiri --------
    sources = []
    if args.file:
        sources.append(FileSource(args.file, speed=args.speed))
        print(f"Sumber: file {args.file} ({sources[0].duration:.1f} s, speed {args.speed}x)")
    else:
        mic = MicSource(args.mic)
        sources.append(mic)
        print(f"Saya         : mikrofon [{mic.device}] {mic.name} ({mic.sr_in} Hz, {mic.channels} ch)")
        if not args.no_loopback:
            lb = LoopbackSource(args.loopback)
            sources.append(lb)
            print(f"Peserta lain : loopback [{lb.device}] {lb.name} ({lb.sr_in} Hz, {lb.channels} ch)")
            print(f"{DIM}  Pakai headphone supaya suara peserta lain tidak ikut masuk ke mikrofon.{RESET}")

    out = Path(args.out) if args.out else ROOT / "results" / "live" / datetime.now().strftime("%Y%m%d_%H%M%S")
    logger = LatencyLogger(out, {s.label: s for s in sources})
    from app.filters import TextFilter
    text_filter = TextFilter(remove_fillers=not args.no_filler_filter, censor=not args.no_censor)
    logger.text_filter = text_filter  # transkrip mentah + terfilter sama-sama disimpan
    printer = TerminalPrinter(None if args.raw else text_filter)
    session_t0 = time.perf_counter()

    def on_update(u):
        # waktu tampil diambil tepat sebelum teks ditulis ke layar
        lats = logger.record(u, time.perf_counter())
        src = logger.sources[u.source]
        t_rel = src.t0 + u.utt_speech_start / src.speed - session_t0
        printer.show(u, t_rel, lats)

    stop = threading.Event()
    transcribers = []

    def worker(src, tr):
        try:
            run_stream(src, tr, on_update, stop, start_source=False)
        except Exception:  # noqa: BLE001 - tampilkan error tanpa mematikan sumber lain
            traceback.print_exc()

    threads = []
    for src in sources:
        tr = StreamingTranscriber(asr, src.label, min_chunk=args.min_chunk, silence_end=args.silence_end)
        transcribers.append(tr)
        threads.append(threading.Thread(target=worker, args=(src, tr), daemon=True))

    # Buka stream audio BERURUTAN dari thread utama. Membukanya bersamaan dari dua thread
    # membuat WASAPI/PortAudio gagal ("Unanticipated host error"), terbukti saat diuji.
    for src in sources:
        src.start()
    print(f"\n{BOLD}● Listening{RESET} — mulai bicara. Ctrl+C untuk berhenti.\n")
    for t in threads:
        t.start()
    try:
        while any(t.is_alive() for t in threads):
            if args.seconds and time.perf_counter() - session_t0 > args.seconds:
                break
            for t in threads:
                t.join(timeout=0.2)  # join bertimeout supaya Ctrl+C tetap tertangkap
    except KeyboardInterrupt:
        pass
    stop.set()
    for t in threads:
        t.join()  # tiap thread memfinalkan ucapan terakhirnya sebelum berhenti

    # Dengan dua sumber, total komputasi dibagi durasi SESI: artinya fraksi waktu GPU sibuk
    session_s = max(tr.total_samples for tr in transcribers) / 16000
    summary = logger.close(session_s)
    for src in sources:
        if getattr(src, "overflows", 0):
            print(f"\n[peringatan] {src.label}: {src.overflows} kali buffer overflow (audio hilang)")
    lf, la, lu = summary["latency_final"], summary["latency_awal"], summary["latency_tampil_pertama_ucapan"]
    print(f"\n\n=== Ringkasan ({summary['durasi_audio_s']} s sesi, {summary['jumlah_kata_final']} kata final) ===")
    for src in sources:
        n = sum(1 for w in logger.words if w["sumber"] == src.label)
        print(f"Kata final {src.label:<13}: {n}")
    if lf["n"]:
        print(f"Latency final per kata     : median {lf['median']} s, p90 {lf['p90']} s, mean {lf['mean']} s")
        print(f"Latency tampil pertama/kata: median {la['median']} s, p90 {la['p90']} s")
    if lu["n"]:
        print(f"Teks pertama per ucapan    : median {lu['median']} s, p90 {lu['p90']} s (n={lu['n']})")
    print(f"RTF (komputasi/durasi sesi): {summary['rtf']}")
    print(f"Tersimpan di {out}")


if __name__ == "__main__":
    main()
