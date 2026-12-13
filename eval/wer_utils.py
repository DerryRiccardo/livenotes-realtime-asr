"""
Normalisasi teks dan perhitungan WER.

WER = (S + D + I) / N
  S = substitusi (kata diganti kata lain), D = deletion (kata hilang),
  I = insertion (kata tambahan), N = jumlah kata di referensi.
Penyelarasan (alignment) referensi-hipotesis dilakukan oleh jiwer dengan
edit distance (Levenshtein) di tingkat kata: dicari urutan operasi S/D/I paling sedikit
yang mengubah referensi menjadi hipotesis.

Sebelum dihitung, referensi DAN hipotesis dinormalisasi dengan aturan yang sama supaya
perbedaan penulisan yang tidak mengubah makna tidak dihitung sebagai error.
Aturannya sama persis dengan normalize() di ../LiveNotes_UjiCepat/uji_cepat.py:
  - huruf kecil, tanda baca dibuang
  - angka ditulis sebagai kata ("2000" -> "dua ribu", "80%" -> "delapan puluh persen")
  - tanda hubung dibuang ("frontend-nya" -> "frontendnya")
  - klitik "nya" yang terpisah digabung ("error nya" -> "errornya")
  - "gua" disamakan dengan "gue" (dua ejaan informal untuk kata yang sama)
"""

import re

import jiwer

_SATUAN = ["nol", "satu", "dua", "tiga", "empat", "lima", "enam", "tujuh",
           "delapan", "sembilan", "sepuluh", "sebelas"]


def terbilang(n: int) -> str:
    """Angka -> kata dalam bahasa Indonesia."""
    if n < 12:
        return _SATUAN[n]
    if n < 20:
        return f"{_SATUAN[n - 10]} belas"
    if n < 100:
        puluh, sisa = divmod(n, 10)
        return f"{_SATUAN[puluh]} puluh" + (f" {_SATUAN[sisa]}" if sisa else "")
    if n < 200:
        return "seratus" + (f" {terbilang(n - 100)}" if n > 100 else "")
    if n < 1000:
        ratus, sisa = divmod(n, 100)
        return f"{_SATUAN[ratus]} ratus" + (f" {terbilang(sisa)}" if sisa else "")
    if n < 2000:
        return "seribu" + (f" {terbilang(n - 1000)}" if n > 1000 else "")
    if n < 1_000_000:
        ribu, sisa = divmod(n, 1000)
        return f"{terbilang(ribu)} ribu" + (f" {terbilang(sisa)}" if sisa else "")
    if n < 1_000_000_000:
        juta, sisa = divmod(n, 1_000_000)
        return f"{terbilang(juta)} juta" + (f" {terbilang(sisa)}" if sisa else "")
    return str(n)


FILLER_RE = re.compile(r"^(e+h*|e+m+|h+m+|u+h+|u+m+|a+h+|anu)$")


def normalize(text: str) -> str:
    t = text.lower()
    t = re.sub(r"(\d)[.:]00\b", r"\1", t)          # "19.00" / "7:00" -> jam saja
    t = re.sub(r"(\d)\.(\d{3})\b", r"\1\2", t)      # "2.000" -> "2000" (titik ribuan)
    t = t.replace("%", " persen ")
    t = re.sub(r"\d+", lambda m: f" {terbilang(int(m.group()))} ", t)
    t = t.replace("-", "")                          # frontend-nya -> frontendnya
    t = re.sub(r"[^\w\s]", " ", t)
    t = re.sub(r"_", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    t = re.sub(r"(\w) nya\b", r"\1nya", t)        # "error nya" -> "errornya"
    t = re.sub(r"\bgua\b", "gue", t)              # varian ejaan informal
    return t


def strip_fillers(norm_text: str) -> str:
    """Buang filler (eh, eee, hmm, anu, ...) dari teks yang SUDAH dinormalisasi."""
    return " ".join(w for w in norm_text.split() if not FILLER_RE.match(w))


def word_errors(ref_norm: str, hyp_norm: str) -> dict:
    """Hitung S, D, I, H (benar), N dan WER untuk satu pasangan teks ternormalisasi."""
    n_ref = len(ref_norm.split())
    if n_ref == 0:
        raise ValueError("referensi kosong")
    if not hyp_norm:  # hipotesis kosong: semua kata referensi terhitung deletion
        return {"S": 0, "D": n_ref, "I": 0, "H": 0, "N": n_ref, "wer": 1.0}
    o = jiwer.process_words(ref_norm, hyp_norm)
    s, d, i, h = o.substitutions, o.deletions, o.insertions, o.hits
    n = s + d + h
    return {"S": s, "D": d, "I": i, "H": h, "N": n, "wer": (s + d + i) / n}


def alignment_rows(ref_norm: str, hyp_norm: str) -> list[dict]:
    """Daftar kesalahan (untuk tabel error analysis: Reference / System Output / Error Type).

    Kesalahan yang bersebelahan digabung jadi satu baris. Contoh: "kucing" -> "kucink banget"
    ditulis sebagai satu baris Substitution+Insertion. Alasannya, kalau ada beberapa susunan
    yang sama-sama optimal, jiwer bisa memasangkan kata secara kurang intuitif (mis. "kucing"
    dengan "banget"). Jumlah S/D/I tidak berubah; ini hanya untuk keterbacaan tabel.
    """
    if not hyp_norm:
        return [{"tipe": "Deletion", "referensi": ref_norm, "output": "",
                 "S": 0, "D": len(ref_norm.split()), "I": 0}]
    o = jiwer.process_words(ref_norm, hyp_norm)
    ref, hyp = o.references[0], o.hypotheses[0]
    names = {"substitute": "Substitution", "delete": "Deletion", "insert": "Insertion"}
    rows, region = [], []
    for c in o.alignments[0] + [None]:  # None = penanda akhir supaya region terakhir ikut ditulis
        if c is not None and c.type != "equal":
            region.append(c)
            continue
        if region:
            counts = {"S": 0, "D": 0, "I": 0}
            for r in region:
                k = {"substitute": "S", "delete": "D", "insert": "I"}[r.type]
                counts[k] += max(r.ref_end_idx - r.ref_start_idx, r.hyp_end_idx - r.hyp_start_idx)
            rows.append({
                "tipe": "+".join(dict.fromkeys(names[r.type] for r in region)),
                "referensi": " ".join(ref[region[0].ref_start_idx:region[-1].ref_end_idx]),
                "output": " ".join(hyp[region[0].hyp_start_idx:region[-1].hyp_end_idx]),
                **counts,
            })
            region = []
    return rows
