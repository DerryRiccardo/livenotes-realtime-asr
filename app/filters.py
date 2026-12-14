"""
Filter teks FINAL: membuang filler dan menyensor kata kasar secara kontekstual.

Hanya dijalankan pada teks final (bukan partial), dan transkrip MENTAH tetap disimpan,
jadi filter tidak pernah menghilangkan data. WER juga dihitung pada teks mentah.

1. Filler ("eh", "eee", "hmm", "anu", ...)
   Huruf berulang diringkas dulu ("eeee" -> "e", "hmmm" -> "hm"), lalu dicocokkan dengan
   data/wordlists/filler.txt. Token filler dibuang beserta koma/titik yang menempel.

2. Kata kasar, tiga kelompok (data/wordlists/):
   - selalu kasar (kasar_selalu.txt)  -> selalu disensor: "bangsat" -> "b******"
   - kasar Inggris (kasar_inggris.txt) -> selalu disensor, dicocokkan sebagai AWALAN kata
                                        ("fuck" juga menangkap "fucking", "fucked")
   - ambigu (kasar_ambigu.txt)        -> dicek konteksnya dengan aturan di bawah
   - biasa (kata lain)                -> dibiarkan

   Aturan konteks untuk kata ambigu, dicek berurutan (yang pertama cocok menang):
     a. bentuk ulang "anjing-anjing"                       -> harfiah (jamak, hewan)
     b. ada penanda makna harfiah di sekitarnya:
          sebelum: "seekor", "gambar", "punya", "daging", angka/jumlah, ...
          sesudah: "peliharaan", "liar", "hutan", "guling", ...
          "kucing sama anjing" / "anjing dan kucing" (hewan lain + kata sambung)
                                                            -> harfiah
     c. ada penanda umpatan:
          di awal kalimat/ucapan ("Anjing, laptop gue ...")
          berdiri sendiri sebagai seruan ("Anjing!")
          diikuti kata ganti orang kedua ("anjing lu", "babi kau")
          didahului "dasar" ("dasar monyet")                 -> umpatan (disensor)
     d. selain itu                                          -> harfiah (tidak disensor)
   Bawaan (d) sengaja "tidak menyensor": lebih baik sesekali lolos daripada catatan
   diskusi tentang hewan/film horor rusak. Keterbatasan ini dibahas di laporan.

   Sebelum dicocokkan, huruf yang berulang diringkas di KEDUA sisi (kata & daftar):
   "bangsaaat" -> "bangsat", "anjinggg" -> "anjing", "asshole" -> "ashole".
   Kata Indonesia dicocokkan PERSIS (bukan awalan), karena awalan akan salah kena:
   "tai" -> "taiwan", "babi" -> "babinsa".

   Keterbatasan: kata yang salah didengar ASR (mis. "Anding" untuk "Anjing") tidak
   bisa ditangkap oleh daftar kata.
"""

import re
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORDLIST_DIR = ROOT / "data" / "wordlists"

# --- penanda konteks (bisa ditambah tanpa mengubah logika) -------------------------
LITERAL_BEFORE = {"seekor", "ekor", "gambar", "foto", "video", "punya", "pelihara", "peliharaan",
                  "daging", "kandang", "anak", "bulu", "makanan", "jenis", "ras", "film",
                  "cerita", "dua", "tiga", "empat", "lima", "banyak", "beberapa", "para", "sekawanan"}
LITERAL_AFTER = {"peliharaan", "liar", "kampung", "hutan", "guling", "panggang", "ternak",
                 "kecil", "besar", "gede", "lucu", "galak", "laut", "ekor"}
ANIMALS = {"kucing", "anjing", "babi", "monyet", "ayam", "sapi", "kambing", "kuda", "tikus",
           "ular", "burung", "ikan", "kelinci", "domba", "celeng", "harimau", "singa", "gajah"}
CONJUNCTIONS = {"sama", "dan", "atau", "dengan", "vs", "versus"}
SECOND_PERSON = {"lu", "lo", "loe", "elu", "elo", "lho", "kau", "kamu", "kalian", "anda"}
INSULT_BEFORE = {"dasar"}

TOKEN_RE = re.compile(r"^(\W*)(.*?)(\W*)$")  # tanda baca depan, inti kata, tanda baca belakang


def squeeze(word: str) -> str:
    """Ringkas huruf yang berulang: "bangsaaat" -> "bangsat", "eeee" -> "e"."""
    return re.sub(r"(.)\1+", r"\1", word)


def load_wordlist(path: Path) -> set[str]:
    words = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip().lower()  # buang komentar
        if line:
            words.add(line)
    return words


@dataclass
class Token:
    raw: str       # token asli, mis. "Anjing,"
    lead: str      # tanda baca di depan
    core: str      # inti kata, mis. "Anjing"
    trail: str     # tanda baca di belakang, mis. ","

    @property
    def key(self) -> str:
        return self.core.lower()


@dataclass
class FilterResult:
    text: str                                     # teks terfilter
    fillers: list[str] = field(default_factory=list)          # filler yang dibuang
    censored: list[tuple[str, str]] = field(default_factory=list)  # (kata, alasan)
    labels: list[str | None] = field(default_factory=list)    # label per token teks mentah


class TextFilter:
    def __init__(self, wordlist_dir: Path = WORDLIST_DIR, remove_fillers=True, censor=True):
        # daftar kasar disimpan dalam bentuk ringkas (huruf berulang diringkas)
        self.always = {squeeze(w) for w in load_wordlist(wordlist_dir / "kasar_selalu.txt")}
        self.ambiguous = {squeeze(w) for w in load_wordlist(wordlist_dir / "kasar_ambigu.txt")}
        self.english = {squeeze(w) for w in load_wordlist(wordlist_dir / "kasar_inggris.txt")}
        # pengecualian: kata yang tidak pernah disensor (mis. "shiitake" diawali "shit")
        self.never = {squeeze(w) for w in load_wordlist(wordlist_dir / "bukan_kasar.txt")}
        self.fillers = load_wordlist(wordlist_dir / "filler.txt")
        self.remove_fillers = remove_fillers
        self.censor = censor

    # --- klasifikasi -----------------------------------------------------------
    @staticmethod
    def _tokens(text: str) -> list[Token]:
        out = []
        for raw in text.split():
            lead, core, trail = TOKEN_RE.match(raw).groups()
            out.append(Token(raw, lead, core, trail))
        return out

    def is_filler(self, key: str) -> bool:
        return bool(key) and squeeze(key) in self.fillers  # "eeee" -> "e", "hmmm" -> "hm"

    @staticmethod
    def _base(key: str) -> str:
        """Buang akhiran yang tidak mengubah sifat kasar: "bangsatnya" -> "bangsat"."""
        for suf in ("nya", "lah"):
            if key.endswith(suf) and len(key) > len(suf) + 2:
                return key[: -len(suf)]
        return key

    def classify(self, toks: list[Token]) -> list[str | None]:
        """Label tiap token: "filler", "kasar" (selalu), "umpatan" (ambigu, konteks umpatan),
        "harfiah" (ambigu, makna harfiah), atau None (kata biasa)."""
        keys = [t.key for t in toks]
        labels = []
        for i, t in enumerate(toks):
            k = keys[i]
            parts = k.split("-")
            base = squeeze(self._base(parts[0]))
            if self.is_filler(k):
                labels.append("filler")
            elif squeeze(k) in self.never or base in self.never:
                labels.append(None)
            elif base in self.always or self._is_english_profanity(squeeze(k)):
                labels.append("kasar")
            elif base in self.ambiguous:
                labels.append(self._ambiguous_label(toks, keys, i))
            else:
                labels.append(None)
        return labels

    def _is_english_profanity(self, key: str) -> bool:
        """Awalan: "fucking" diawali "fuck" -> kasar. key sudah diringkas."""
        return any(key.startswith(root) for root in self.english)

    def _ambiguous_label(self, toks, keys, i) -> str:
        k = keys[i]
        p1 = keys[i - 1] if i >= 1 else ""
        p2 = keys[i - 2] if i >= 2 else ""
        n1 = keys[i + 1] if i + 1 < len(keys) else ""
        n2 = keys[i + 2] if i + 2 < len(keys) else ""
        # awal kalimat: token pertama ucapan, atau token sebelumnya diakhiri . ! ?
        sentence_start = i == 0 or any(c in toks[i - 1].trail for c in ".!?")

        # a. bentuk ulang -> jamak -> hewan sungguhan
        parts = k.split("-")
        if len(parts) == 2 and parts[0] == parts[1]:
            return "harfiah"
        # b. penanda makna harfiah
        if p1 in LITERAL_BEFORE or n1 in LITERAL_AFTER or p1.isdigit():
            return "harfiah"
        if (p1 in CONJUNCTIONS and p2 in ANIMALS) or (n1 in CONJUNCTIONS and n2 in ANIMALS):
            return "harfiah"
        # c. penanda umpatan
        if "!" in toks[i].trail or n1 in SECOND_PERSON or p1 in INSULT_BEFORE:
            return "umpatan"
        if sentence_start:
            return "umpatan"
        # d. bawaan: anggap harfiah
        return "harfiah"

    # --- penerapan ---------------------------------------------------------------
    def apply(self, text: str) -> FilterResult:
        toks = self._tokens(text)
        labels = self.classify(toks)
        res = FilterResult(text="", labels=labels)
        out: list[str] = []
        cap_next = False  # perlu huruf kapital setelah filler di awal kalimat dibuang
        for i, (t, lab) in enumerate(zip(toks, labels)):
            if lab == "filler" and self.remove_fillers:
                res.fillers.append(t.core)
                # filler di awal kalimat yang berhuruf kapital -> kata berikutnya dikapitalkan
                at_start = not out or any(c in out[-1][-1:] for c in ".!?")
                cap_next = cap_next or (at_start and t.core[:1].isupper())
                # tanda akhir kalimat (. ! ?) dipertahankan, koma/elipsis ikut dibuang
                end = "".join(c for c in t.trail if c in "!?")
                if end and out:
                    out[-1] += end
                continue
            word = t.core
            if self.censor and lab in ("kasar", "umpatan"):
                word = word[0] + "*" * (len(word) - 1)
                res.censored.append((t.core, lab))
            if cap_next and word:
                word = word[0].upper() + word[1:]
                cap_next = False
            out.append(t.lead + word + t.trail)
        res.text = " ".join(out)
        return res
