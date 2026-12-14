"""Ekspor transkrip sesi terakhir ke Markdown atau teks biasa.

Versi 'terfilter' = filler dibuang dan kata kasar disensor; versi 'mentah' = output ASR
apa adanya. Keduanya berasal dari transkrip FINAL yang juga disimpan ke results/live/.
"""

from server.state import state
from server.utils.response import AppException


def _clock(sec: float) -> str:
    m, s = divmod(int(sec), 60)
    return f"{m:02d}:{s:02d}"


def build_export(fmt: str, versi: str) -> tuple[str, str, str]:
    """Mengembalikan (isi, media_type, nama_file)."""
    session = state.session
    if session is None or not session.logger.transcript:
        # Bisa terjadi kalau server di-restart: transkrip di browser masih tampil (localStorage),
        # tetapi server sudah tidak memegangnya. File lengkapnya tetap ada di results/live/.
        raise AppException(404, "Transkrip ini tidak ada lagi di server (mungkin server di-restart). "
                                "File lengkapnya ada di folder results/live/.", "NO_TRANSCRIPT")
    col = "teks_terfilter" if versi == "terfilter" else "teks"
    rows = [r for r in session.logger.transcript if r.get(col)]
    stamp = session.started_at.strftime("%Y%m%d_%H%M")

    if fmt == "md":
        lines = ["# Catatan Diskusi", "",
                 f"- Tanggal: {session.started_at:%d-%m-%Y %H:%M}",
                 f"- Sumber: {', '.join(s['label'] + ' (' + s['nama'] + ')' for s in session.describe_sources())}",
                 f"- Versi: {'terfilter (filler dibuang, kata kasar disensor)' if col == 'teks_terfilter' else 'mentah (output ASR apa adanya)'}",
                 "", "## Transkrip", ""]
        lines += [f"**[{_clock(r['mulai_s'])}] {r['sumber']}:** {r[col]}  " for r in rows]
        return "\n".join(lines) + "\n", "text/markdown", f"livenotes_{stamp}_{versi}.md"

    content = "".join(f"[{_clock(r['mulai_s'])}] {r['sumber']}: {r[col]}\n" for r in rows)
    return content, "text/plain", f"livenotes_{stamp}_{versi}.txt"
