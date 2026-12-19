"""
Sesi transkripsi untuk UI web.

LiveSession menjalankan pipeline yang SAMA PERSIS dengan live_terminal dan mode evaluasi
(sumber audio -> VAD -> Whisper LocalAgreement -> filter -> logger latency). Bedanya hanya
tujuan output: setiap Update dikirim ke browser lewat Broadcaster.

Alur:
    start_session() -> buka sumber audio berurutan, 1 thread per sumber (run_stream)
    tiap Update     -> _on_update -> catat latency -> broadcaster.emit(pesan) ke browser
    stop_session()  -> set stop_event, tunggu thread memfinalkan ucapan terakhir, tulis CSV

Jeda tampil di layar: setelah browser selesai menggambar sebuah update, browser mengirim
{"ack": seq}. Selisih waktu kirim -> ack diterima = BATAS ATAS jeda sampai teks terlihat
(termasuk perjalanan ack kembali ke server).
"""

import csv
import json
import statistics
import threading
import time
import traceback
from datetime import datetime
from pathlib import Path

from app.asr_engine import StreamingTranscriber, run_stream
from app.audio_capture import FileSource, LoopbackSource, MicSource
from app.filters import TextFilter
from app.latency_log import LatencyLogger
from server.state import model_label, state
from server.utils.response import AppException

ROOT = Path(__file__).resolve().parent.parent.parent


class LiveSession:
    def __init__(self, asr, emit, text_filter: TextFilter, mic=None, loopback=None,
                 use_loopback=True, file=None):
        self.asr = asr
        self.emit = emit
        self.text_filter = text_filter
        self.stop_event = threading.Event()
        self.started_at = datetime.now()
        self.out_dir = ROOT / "results" / "live" / self.started_at.strftime("%Y%m%d_%H%M%S")

        # --- sumber audio: label sumber = label pembicara ------------------------
        if file:
            self.sources = [FileSource(file)]
            self.sources[0].name = f"file {Path(file).name}"
        else:
            self.sources = [MicSource(mic)]
            if use_loopback:
                self.sources.append(LoopbackSource(loopback))

        self.logger = LatencyLogger(self.out_dir, {s.label: s for s in self.sources})
        self.logger.text_filter = text_filter
        self.transcribers = []
        self.threads = []
        self.t0 = None  # waktu jam saat sesi dimulai (untuk timestamp [mm:ss] di UI)

        # nomor urut pesan + waktu kirim, untuk mengukur jeda tampil di browser
        self._seq = 0
        self._seq_lock = threading.Lock()
        self.sent_at: dict[int, float] = {}
        self.ui_delays: list[float] = []

    def describe_sources(self) -> list[dict]:
        return [{"label": s.label, "nama": s.name.replace(" [Loopback]", "")} for s in self.sources]

    # ------------------------------------------------------------------
    def start(self):
        # hitungan segmen yang dibuang anti-halusinasi dimulai dari nol untuk setiap sesi
        self.asr.dropped = dict.fromkeys(self.asr.dropped, 0)
        for src in self.sources:
            tr = StreamingTranscriber(self.asr, src.label)
            self.transcribers.append(tr)
            self.threads.append(threading.Thread(target=self._worker, args=(src, tr), daemon=True))
        self.t0 = time.perf_counter()
        # Stream audio dibuka BERURUTAN dari satu thread: membukanya bersamaan dari dua
        # thread membuat WASAPI gagal ("Unanticipated host error"), terbukti di tahap 4.
        for src in self.sources:
            src.start()
        for t in self.threads:
            t.start()

    def _worker(self, src, tr):
        try:
            run_stream(src, tr, self._on_update, self.stop_event, start_source=False)
        except Exception as e:  # noqa: BLE001 - laporkan ke UI tanpa mematikan sumber lain
            traceback.print_exc()
            self.emit({"type": "error", "data": {"message": f"{src.label}: {e}"}})

    def _rel(self, source_label: str, stream_sec: float) -> float:
        """Detik stream sebuah sumber -> detik sejak sesi dimulai."""
        src = self.logger.sources[source_label]
        return max(src.t0 + stream_sec / src.speed - self.t0, 0.0)

    def _on_update(self, u):
        """Dipanggil dari thread sumber setiap putaran Whisper / akhir ucapan."""
        raw_final = "".join(w.text for w in u.utt_final).strip()
        # Filter hanya untuk teks FINAL dan selalu atas seluruh ucapan, karena aturan
        # konteks kata kasar butuh kata di sekitarnya. Partial tetap mentah.
        filtered = self.text_filter.apply(raw_final).text if raw_final else ""
        partial = "".join(w.text for w in u.partial).strip()
        last_word = (u.utt_final + u.partial)[-1:] or None

        # Waktu "tampil" diambil tepat sebelum pesan dikirim ke browser.
        t_send = time.perf_counter()
        lats = self.logger.record(u, t_send)
        all_lats = [w["latency_final_s"] for w in list(self.logger.words)]
        with self._seq_lock:
            self._seq += 1
            seq = self._seq
            self.sent_at[seq] = t_send
        self.emit({"type": "update", "data": {
            "seq": seq,
            "sumber": u.source,
            "ucapan": u.utt_id,
            "mulai_s": round(self._rel(u.source, u.utt_speech_start), 2),
            "akhir_s": round(self._rel(u.source, last_word[0].end), 2) if last_word else None,
            "final_mentah": raw_final,
            "final_terfilter": filtered,
            "partial": partial,
            "selesai": u.utt_done,
            # latency final rata-rata kata yang BARU final di update ini (None kalau tidak ada)
            "latency_final": round(sum(lats) / len(lats), 3) if lats else None,
            # median latency final semua kata sejak sesi dimulai (lebih stabil untuk dibaca)
            "latency_median_sesi": round(statistics.median(all_lats), 3) if all_lats else None,
        }})

    def ack(self, seq: int):
        """Browser sudah menggambar update `seq`."""
        t_sent = self.sent_at.pop(seq, None)
        if t_sent is not None:
            self.ui_delays.append(time.perf_counter() - t_sent)

    # ------------------------------------------------------------------
    def stop(self) -> dict:
        """Hentikan sesi. Thread memfinalkan ucapan terakhir sebelum berhenti."""
        self.stop_event.set()
        for t in self.threads:
            t.join()
        session_s = max((tr.total_samples for tr in self.transcribers), default=0) / 16000
        # berapa kali tiap lapis anti-halusinasi membuang sesuatu (sebelum referensi model dilepas)
        dropped = {"ucapan_terlalu_pendek": sum(tr.dropped_utts for tr in self.transcribers),
                   **{f"segmen_{k}": v for k, v in self.asr.dropped.items()}}
        # Sesi terakhir tetap disimpan (untuk ekspor transkrip), tetapi model tidak lagi
        # dibutuhkan. Lepas referensinya supaya saat model diganti di Settings, model lama
        # benar-benar keluar dari VRAM (terukur: tanpa ini +-580 MB model small tertahan).
        self.asr = None
        for tr in self.transcribers:
            tr.asr = None
        summary = self.logger.close(session_s)
        summary["jeda_ui_ack"] = self._ui_stats()
        summary["dibuang_anti_halusinasi"] = dropped
        (self.out_dir / "ringkasan.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        with open(self.out_dir / "jeda_ui.csv", "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(["jeda_kirim_sampai_ack_ms"])
            w.writerows([[round(x * 1000, 2)] for x in self.ui_delays])
        summary["folder"] = str(self.out_dir)
        return summary

    def _ui_stats(self) -> dict:
        d = self.ui_delays
        if not d:
            return {"n": 0}
        return {"n": len(d), "median_ms": round(statistics.median(d) * 1000, 2),
                "max_ms": round(max(d) * 1000, 2)}

    def is_finished(self) -> bool:
        """True kalau semua thread sudah selesai sendiri (mis. file yang diputar habis)."""
        return bool(self.threads) and not any(t.is_alive() for t in self.threads)


# =========================================================================
# Fungsi yang dipanggil routes
# =========================================================================
def status_data() -> dict:
    s = state.session
    return {"status": state.status, "message": state.message,
            "model": model_label(state.config) if state.config else "",
            "sumber": s.describe_sources() if s else [],
            "mulai": s.started_at.isoformat(timespec="seconds") if s else None}


def set_status(status: str, message: str = ""):
    state.status, state.message = status, message
    state.broadcaster.emit({"type": "status", "data": status_data()})


def start_session(file=None) -> dict:
    """Mulai sesi dengan perangkat audio dari config.yaml (diatur di halaman Settings).
    `file` hanya untuk mode putar ulang (uji tanpa mikrofon)."""
    from server.services import device_service, level_service

    with state.lock:
        if state.status != "idle":
            raise AppException(409, f"Tidak bisa mulai saat status '{state.status}'", "SESSION_NOT_IDLE")
        # Tes suara di Settings memakai perangkat yang sama -> tutup dulu
        level_service.stop_level_test()
        audio = state.config["audio"]
        mic = device_service.resolve_mic(audio["mikrofon"])
        loopback = device_service.resolve_loopback(audio["loopback"]) if audio["pakai_loopback"] else None
        # Perangkat yang disimpan bisa sudah dicabut -> pakai default Windows dan beri tahu
        warnings = []
        if audio["mikrofon"] and mic is None:
            warnings.append(f"Mikrofon '{audio['mikrofon']}' tidak ditemukan, memakai default Windows.")
        if audio["pakai_loopback"] and audio["loopback"] and loopback is None:
            warnings.append(f"Output '{audio['loopback']}' tidak ditemukan, memakai default Windows.")

        state.last_summary = None
        try:
            session = LiveSession(state.asr, state.broadcaster.emit, state.text_filter, mic=mic,
                                  loopback=loopback, use_loopback=audio["pakai_loopback"], file=file)
            session.start()
        except Exception as e:  # noqa: BLE001 - mis. perangkat audio tidak ada / dicabut
            traceback.print_exc()
            raise AppException(500, f"Gagal membuka audio: {e}", "AUDIO_OPEN_FAILED")
        state.session = session
        set_status("listening", " ".join(["Mendengarkan. Silakan bicara.", *warnings]))
    # mode file: hentikan otomatis saat file selesai diputar
    threading.Thread(target=_watch_finish, args=(session,), daemon=True).start()
    return status_data()


def stop_session() -> dict:
    with state.lock:
        if state.status != "listening":
            raise AppException(409, f"Tidak ada sesi yang berjalan (status '{state.status}')", "NO_ACTIVE_SESSION")
        set_status("stopping", "Memfinalkan ucapan terakhir...")
        summary = state.session.stop()
        state.last_summary = summary
        state.broadcaster.emit({"type": "summary", "data": summary})
        set_status("idle", "Sesi selesai.")
    return summary


def _watch_finish(session: LiveSession):
    while state.session is session and state.status == "listening":
        if session.is_finished():
            try:
                stop_session()
            except AppException:
                pass  # pengguna sudah menekan Stop pada saat yang sama
            return
        time.sleep(0.2)


def ack(seq: int):
    if state.session is not None:
        state.session.ack(seq)
