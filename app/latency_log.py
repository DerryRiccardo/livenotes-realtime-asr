"""
Pencatat latency: setiap kata final dicatat dengan waktu ujung audionya dan waktu tampilnya.

Definisi yang dipakai (dijelaskan juga di laporan):
  t_ucap(kata)   = t0 + akhir_kata / speed
                   t0  = waktu jam untuk sampel ke-0 stream (dari sumber audio)
                   akhir_kata = timestamp akhir kata dari Whisper (detik stream)
  latency_final  = waktu kata tampil sebagai FINAL      - t_ucap
  latency_awal   = waktu kata PERTAMA KALI tampil (boleh masih partial) - t_ucap
  latency_ucapan = waktu tampilan pertama untuk sebuah ucapan - waktu VAD mendeteksi awal bicara
                   ("seberapa cepat teks mulai muncul setelah orang mulai bicara")
  RTF            = total waktu komputasi Whisper / total durasi audio stream

Catatan jujur: timestamp kata Whisper punya ketidakpastian sekitar ±0,1–0,2 s,
jadi latency per kata yang sangat kecil (bahkan negatif) bisa muncul. Yang dilaporkan
adalah statistik (median, p90), bukan satu nilai.
"""

import csv
import json
import statistics
import threading
import time
from pathlib import Path

MATCH_TOL = 0.5  # kata partial dianggap "kata yang sama" jika teks sama & ujungnya beda <= 0,5 s


class LatencyLogger:
    def __init__(self, run_dir: Path, sources: dict):
        """sources: {label: AudioSource} untuk mengambil t0 dan speed per sumber."""
        self.dir = Path(run_dir)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.sources = sources
        self.t_start = time.perf_counter()
        self.words, self.updates, self.utts = [], [], {}
        self.seen = {}        # (konteks, source, utt_id) -> [(key, end, t_tampil)]
        self.transcript = []  # baris transkrip final
        # Opsional: TextFilter. Kalau diisi, transkrip disimpan dalam dua versi
        # (mentah + terfilter). Versi mentah selalu disimpan.
        self.text_filter = None
        # Kolom tambahan untuk setiap baris, mis. {"kalimat": "s01"} saat evaluasi banyak file.
        # Juga masuk ke kunci ucapan, karena nomor ucapan mulai dari 0 lagi di setiap file.
        self.context: dict = {}
        # record() dipanggil dari thread "Saya" dan thread "Peserta lain" -> perlu lock
        self._lock = threading.Lock()

    def _t_ucap(self, source: str, stream_sec: float) -> float:
        src = self.sources[source]
        return src.t0 + stream_sec / src.speed

    def record(self, u, t_display: float) -> list[float]:
        """Catat satu Update. Mengembalikan latency_final kata-kata yang baru final."""
        with self._lock:
            return self._record(u, t_display)

    def _record(self, u, t_display: float) -> list[float]:
        rel = round(t_display - self.t_start, 3)
        self.updates.append({
            **self.context, "t_sesi_s": rel, "sumber": u.source, "ucapan": u.utt_id, "buffer_s": round(u.buffer_s, 3),
            "komputasi_s": round(u.compute_s, 3), "kata_final_baru": len(u.new_final),
            "kata_partial": len(u.partial), "ucapan_selesai": u.utt_done, "final_oleh": u.final_by,
        })
        key = (tuple(self.context.values()), u.source, u.utt_id)
        seen = self.seen.setdefault(key, [])
        for w in u.partial + u.new_final:
            seen.append((w.key, w.end, t_display))

        # latency ucapan: tampilan pertama untuk ucapan ini
        if key not in self.utts and (u.partial or u.new_final):
            self.utts[key] = {
                **self.context, "sumber": u.source, "ucapan": u.utt_id,
                "mulai_bicara_stream_s": round(u.utt_speech_start, 3),
                "latency_tampil_pertama_s": round(t_display - self._t_ucap(u.source, u.utt_speech_start), 3),
            }

        lats = []
        for w in u.new_final:
            t_ucap = self._t_ucap(u.source, w.end)
            first = min([t for k, e, t in seen if k == w.key and abs(e - w.end) <= MATCH_TOL] or [t_display])
            lat = t_display - t_ucap
            lats.append(lat)
            self.words.append({
                **self.context, "sumber": u.source, "ucapan": u.utt_id, "kata": w.text.strip(),
                "mulai_s": round(w.start, 3), "akhir_s": round(w.end, 3),
                "latency_awal_s": round(first - t_ucap, 3), "latency_final_s": round(lat, 3),
                "final_oleh": u.final_by,
            })

        if u.utt_done:
            text = "".join(w.text for w in u.utt_final).strip()
            if text:
                row = {**self.context, "sumber": u.source, "ucapan": u.utt_id,
                       "mulai_s": round(u.utt_speech_start, 2), "teks": text}
                if self.text_filter is not None:
                    row["teks_terfilter"] = self.text_filter.apply(text).text
                self.transcript.append(row)
            self.seen.pop(key, None)
        return lats

    # ------------------------------------------------------------------
    def close(self, audio_s: float) -> dict:
        """Tulis semua CSV dan kembalikan ringkasan statistik."""
        self._csv("kata.csv", self.words)
        self._csv("putaran.csv", self.updates)
        self._csv("ucapan.csv", list(self.utts.values()))
        self._csv("transkrip.csv", self.transcript)
        versions = [("transkrip.txt", "teks")]
        if self.text_filter is not None:
            versions.append(("transkrip_terfilter.txt", "teks_terfilter"))
        for name, col in versions:
            with open(self.dir / name, "w", encoding="utf-8") as f:
                for t in self.transcript:
                    m, s = divmod(int(t["mulai_s"]), 60)
                    if t[col]:
                        f.write(f"[{m:02d}:{s:02d}] {t['sumber']}: {t[col]}\n")

        compute = sum(r["komputasi_s"] for r in self.updates)
        summary = {
            "durasi_audio_s": round(audio_s, 2),
            "jumlah_kata_final": len(self.words),
            "jumlah_putaran_whisper": len(self.updates),
            "total_komputasi_s": round(compute, 2),
            "rtf": round(compute / audio_s, 3) if audio_s else None,
            "latency_final": _stats([w["latency_final_s"] for w in self.words]),
            "latency_awal": _stats([w["latency_awal_s"] for w in self.words]),
            "latency_tampil_pertama_ucapan": _stats([u["latency_tampil_pertama_s"] for u in self.utts.values()]),
            "komputasi_per_putaran": _stats([r["komputasi_s"] for r in self.updates]),
        }
        (self.dir / "ringkasan.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        return summary

    def _csv(self, name, rows):
        if not rows:
            return
        with open(self.dir / name, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)


def _stats(xs: list[float]) -> dict:
    if not xs:
        return {"n": 0}
    xs = sorted(xs)
    p90 = xs[min(len(xs) - 1, int(round(0.9 * (len(xs) - 1))))]
    return {"n": len(xs), "mean": round(statistics.mean(xs), 3), "median": round(statistics.median(xs), 3),
            "p90": round(p90, 3), "min": round(xs[0], 3), "max": round(xs[-1], 3)}
