"""
Mesin ASR streaming LiveNotes.

Masalah dasarnya: Whisper adalah model "offline". Ia menerima potongan audio (maks. 30 s)
dan mengeluarkan teks; ia tidak punya mode streaming bawaan. Supaya real-time, kita
pakai strategi dari whisper_streaming (Macháček dkk., 2023, ÚFAL), ditulis ulang di sini
dalam versi yang lebih sederhana:

  1. Audio masuk terus ke sebuah BUFFER.
  2. Setiap ada audio baru >= MIN_CHUNK detik, Whisper dijalankan ULANG pada seluruh buffer.
  3. LocalAgreement-2: kata yang muncul SAMA di dua hasil berturut-turut dianggap stabil
     -> jadi teks FINAL (hitam). Sisanya masih bisa berubah -> teks PARTIAL (abu-abu).
     Alasannya: ujung buffer sering terpotong di tengah kata sehingga tebakan Whisper di
     ujung belum pasti. Kalau dua tebakan berturut-turut setuju, kemungkinan besar benar.
  4. Buffer dipangkas supaya tidak tumbuh terus (Whisper maks. 30 s, dan makin panjang makin lambat).

Tambahan dari kita:
  - VAD (Silero) menentukan kapan orang mulai dan berhenti bicara. Saat hening, Whisper
    tidak dijalankan sama sekali (hemat GPU dan mencegah "halusinasi" Whisper pada hening,
    misalnya muncul "Terima kasih." padahal tidak ada yang bicara).
  - Saat hening >= SILENCE_END detik, ucapan dianggap selesai: buffer ditranskripsi
    sekali lagi dan SEMUA katanya difinalkan. Ini membuat teks final cepat muncul di
    jeda bicara, tidak perlu menunggu kata berikutnya.
  - Empat lapis anti-halusinasi untuk lingkungan ramai (lihat konstanta MIN_SPEECH dst.).
"""

import re
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from app.audio_utils import SR
from app.vad import StreamingVAD

# --- Parameter streaming (nilai awal; bisa diuji di eksperimen) -------------------
MIN_CHUNK = 1.0        # jalankan Whisper setiap ada >= 1 s audio baru
BUFFER_TRIM = 15.0     # kalau buffer > 15 s, pangkas sampai kata final terakhir
BUFFER_MAX = 28.0      # batas keras (Whisper hanya melihat 30 s pertama)
VAD_THRESHOLD = 0.5    # probabilitas Silero >= ini = ada suara orang bicara
VAD_NEG_THRESHOLD = 0.35  # di bawah ini baru dihitung hening (histeresis, sama seperti
                          # get_speech_timestamps bawaan Silero/faster-whisper: threshold - 0,15)
SILENCE_END = 0.6      # hening sepanjang ini menutup satu ucapan
PRE_ROLL = 0.3         # simpan 0,3 s audio sebelum suara terdeteksi (awal kata sering pelan)
VAD_WINDOW = 512       # Silero menilai per 512 sampel = 32 ms
MAX_TOKENS_PER_SEC = 12      # batas output Whisper per detik audio (anti halusinasi berulang)
COMPRESSION_RATIO_MAX = 2.4  # segmen dengan rasio kompresi di atas ini = teks berulang

# --- Anti-halusinasi --------------------------------------------------------------
# Ditambahkan setelah testing di tempat ramai: obrolan orang di sekitar memicu VAD,
# Whisper menerima potongan 1-2 s tanpa ucapan yang jelas, lalu mengarang kalimat seperti
# "Terima kasih telah menonton". Ada empat lapis pencegahan, dari hulu ke hilir:
#   1. MIN_SPEECH        : ucapan yang total bicaranya (menurut VAD) terlalu pendek tidak
#                          dikirim ke Whisper sama sekali (sebelum ASR).
#   2. NO_SPEECH_MAX     : segmen dibuang kalau Whisper sendiri menilai peluang "tidak ada
#                          ucapan" tinggi. Dulu syaratnya DAN keyakinan rendah; kalimat
#                          halusinasi justru ditulis dengan yakin, jadi lolos (di dalam ASR).
#   3. Daftar frasa      : segmen yang isinya HANYA frasa halusinasi khas dibuang
#                          (data/wordlists/halusinasi.txt) (di dalam ASR, sebelum LocalAgreement).
#   4. PROMPT_MIN_WORDS  : ucapan pendek tidak dipakai sebagai konteks prompt, supaya satu
#                          halusinasi tidak "mengajari" Whisper untuk mengulanginya.
MIN_SPEECH = 0.3          # detik bicara minimum dalam satu ucapan. Di data uji, halusinasi
                          # di awal file hanya 0,03 s bicara; ucapan asli terpendek ("anjir") 0,45 s
NO_SPEECH_MAX = 0.6       # ambang no_speech_prob (nilai bawaan Whisper)
PROMPT_MIN_WORDS = 4      # ucapan < 4 kata tidak masuk prompt riwayat
HALLUCINATION_FILE = Path(__file__).resolve().parent.parent / "data" / "wordlists" / "halusinasi.txt"


def normalize_phrase(text: str) -> str:
    """Huruf kecil, tanda baca jadi spasi: "Terima kasih telah menonton!" -> "terima kasih telah menonton"."""
    return " ".join(re.sub(r"[^\w\s]", " ", text.lower()).split())


def load_hallucinations(path: Path = HALLUCINATION_FILE) -> tuple[set[str], set[str]]:
    """Baca daftar frasa halusinasi (satu per baris, '#' = komentar).
    Mengembalikan (frasa utuh, awalan). Baris yang diakhiri '*' adalah AWALAN:
    "subtitle oleh *" cocok dengan "Subtitle oleh siapa pun"."""
    phrases, prefixes = set(), set()
    if not path.exists():
        return phrases, prefixes
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if line.endswith("*"):
            prefixes.add(normalize_phrase(line[:-1]))
        elif line:
            phrases.add(normalize_phrase(line))
    return phrases, prefixes


@dataclass
class Word:
    start: float   # detik, dihitung dari awal stream
    end: float
    text: str      # teks asli dari Whisper (biasanya diawali spasi, bisa ada tanda baca)

    @property
    def key(self) -> str:
        """Bentuk kata untuk dibandingkan: huruf kecil, tanpa tanda baca.
        Supaya "ya," dan "ya." dianggap kata yang sama oleh LocalAgreement."""
        return re.sub(r"[^\w]", "", self.text.lower())


# ---------------------------------------------------------------------------
# 1. Model Whisper (dipakai bersama oleh semua sumber audio)
# ---------------------------------------------------------------------------
class WhisperASR:
    def __init__(self, model_name="large-v3-turbo", device="cuda", compute_type="float16",
                 language="id", beam_size=5, hotwords: list[str] | None = None,
                 anti_hallucination: bool = True):
        from faster_whisper import WhisperModel
        self.model_name, self.device, self.compute_type = model_name, device, compute_type
        self.model = WhisperModel(model_name, device=device, compute_type=compute_type)
        self.language = language
        self.beam_size = beam_size
        self.hotwords = " ".join(hotwords) if hotwords else None
        # Satu GPU dipakai bergantian oleh sumber "Saya" dan "Peserta lain".
        # Lock memastikan hanya satu transkripsi berjalan pada satu waktu.
        self.lock = threading.Lock()
        # False = keempat lapis anti-halusinasi dimatikan (perilaku kode lama). Hanya dipakai
        # untuk eksperimen ablation (run_eval.py --tanpa-anti-halusinasi), bukan di aplikasi.
        self.anti_hallucination = anti_hallucination
        self.hallucinations, self.hallucination_prefixes = load_hallucinations()
        # Jumlah segmen yang dibuang per alasan (dicatat di ringkasan run/sesi)
        self.dropped = {"tanpa_ucapan": 0, "berulang": 0, "frasa_halusinasi": 0}

    def transcribe(self, audio: np.ndarray, prompt: str = "") -> list[Word]:
        # Batas token sebanding panjang audio. Orang bicara cepat pun jarang > 8 token/detik,
        # jadi batas 12 token/detik + 10 hanya memotong output yang "macet" berulang
        # ("semuanya semuanya semuanya ..."). Maks 300 supaya prompt (+-100 token) tetap muat
        # dalam batas 448 token decoder Whisper.
        max_tokens = min(int(len(audio) / SR * MAX_TOKENS_PER_SEC) + 10, 300)
        with self.lock:
            segments, _ = self.model.transcribe(
                audio,
                language=self.language,            # dikunci ke "id" (hasil uji cepat)
                beam_size=self.beam_size,
                word_timestamps=True,              # butuh waktu per kata untuk LocalAgreement & latency
                initial_prompt=prompt or None,     # konteks: teks final sebelumnya
                hotwords=self.hotwords,            # istilah yang sering salah dengar
                condition_on_previous_text=False,  # buffer pendek; konteks lewat prompt saja
                vad_filter=False,                  # VAD sudah kita jalankan sendiri
                # Bawaan faster-whisper: kalau hasil terlihat berulang, decoding diulang sampai
                # 6x dengan temperature lebih tinggi -> satu putaran bisa 6x lebih lambat dan
                # menahan GPU untuk sumber lain. Di mode streaming kita pakai satu decoding saja
                # (temperature 0) dan membuang segmen yang berulang (lihat di bawah).
                temperature=0.0,
                max_new_tokens=max_tokens,
            )
            words = []
            for seg in segments:  # generator: inferensi sebenarnya terjadi saat diiterasi
                # Whisper sendiri menilai peluang "tidak ada ucapan" tinggi -> buang.
                # (Aturan bawaan Whisper mensyaratkan keyakinan rendah juga, tetapi kalimat
                # halusinasi seperti "Terima kasih telah menonton" ditulis dengan sangat yakin.)
                # (Saat ablation: kembali ke aturan lama, wajib keyakinan rendah juga.)
                if seg.no_speech_prob > NO_SPEECH_MAX and (self.anti_hallucination or seg.avg_logprob < -1.0):
                    self.dropped["tanpa_ucapan"] += 1
                    continue
                # Teks yang sangat berulang mudah dikompres (rasio tinggi). Whisper sendiri
                # memakai ambang 2,4 sebagai tanda halusinasi berulang -> buang segmennya.
                if seg.compression_ratio > COMPRESSION_RATIO_MAX:
                    self.dropped["berulang"] += 1
                    continue
                # Segmen yang isinya HANYA frasa halusinasi khas -> buang. Dicocokkan utuh, jadi
                # "terima kasih telah menonton" dibuang, tetapi "oke, terima kasih ya" tidak.
                if self.anti_hallucination and self.is_hallucination(seg.text):
                    self.dropped["frasa_halusinasi"] += 1
                    continue
                for w in seg.words or []:
                    words.append(Word(w.start, w.end, w.word))
        return words

    def is_hallucination(self, text: str) -> bool:
        """True kalau seluruh teks segmen adalah frasa halusinasi khas (atau hanya simbol, mis. "♪")."""
        t = normalize_phrase(text)
        if not t:
            return bool(text.strip())  # hanya simbol/tanda baca -> bukan ucapan
        return t in self.hallucinations or any(t.startswith(p) for p in self.hallucination_prefixes)

    def warmup(self):
        """Inferensi pertama di GPU lambat (inisialisasi CUDA). Lakukan sebelum mulai mendengar."""
        self.transcribe(np.zeros(SR, dtype=np.float32))
        self.dropped = dict.fromkeys(self.dropped, 0)  # segmen hening warmup tidak dihitung


# ---------------------------------------------------------------------------
# 2. LocalAgreement-2
# ---------------------------------------------------------------------------
class HypothesisBuffer:
    """Menyimpan hipotesis sebelumnya dan memutuskan kata mana yang sudah final."""

    def __init__(self):
        self.prev: list[Word] = []          # hipotesis putaran sebelumnya (belum final)
        self.new: list[Word] = []           # hipotesis putaran ini
        self.committed_tail: list[Word] = []  # beberapa kata final terakhir
        self.last_committed_end = 0.0

    def insert(self, words: list[Word]):
        # Kata sebelum kata final terakhir sudah pernah dikomit -> abaikan
        # (toleransi 0,1 s karena timestamp Whisper sedikit bergeser antar-putaran)
        new = [w for w in words if w.start > self.last_committed_end - 0.1]
        # Kadang Whisper mengulang 1-5 kata final terakhir di awal hipotesis baru.
        # Kalau urutan kata itu sama persis, buang supaya tidak tercetak dua kali.
        if new and self.committed_tail and abs(new[0].start - self.last_committed_end) < 1.0:
            for n in range(min(5, len(self.committed_tail), len(new)), 0, -1):
                if [w.key for w in self.committed_tail[-n:]] == [w.key for w in new[:n]]:
                    new = new[n:]
                    break
        self.new = new

    def flush(self) -> list[Word]:
        """Komit prefiks terpanjang yang sama antara hipotesis lama dan baru."""
        commit = []
        while self.new and self.prev and self.new[0].key == self.prev[0].key:
            commit.append(self.new.pop(0))  # pakai versi terbaru (timestamp lebih akurat)
            self.prev.pop(0)
        self.prev = self.new  # sisa hipotesis baru jadi pembanding di putaran berikutnya
        self.new = []
        self._remember(commit)
        return commit

    def commit_all(self) -> list[Word]:
        """Akhir ucapan: semua sisa hipotesis langsung difinalkan."""
        commit, self.prev = self.prev, []
        self._remember(commit)
        return commit

    def _remember(self, commit: list[Word]):
        if commit:
            self.last_committed_end = commit[-1].end
            self.committed_tail = (self.committed_tail + commit)[-10:]


# ---------------------------------------------------------------------------
# 3. Transcriber streaming untuk SATU sumber audio
# ---------------------------------------------------------------------------
@dataclass
class Update:
    """Hasil satu putaran yang dikirim ke tampilan."""
    source: str
    utt_id: int                 # nomor ucapan (naik setiap VAD menutup ucapan)
    new_final: list[Word]       # kata yang BARU jadi final di putaran ini
    partial: list[Word]         # hipotesis yang belum final (boleh berubah)
    utt_final: list[Word]       # semua kata final di ucapan ini sejauh ini
    utt_done: bool              # True = ucapan selesai (jeda bicara)
    utt_speech_start: float     # detik stream saat VAD mendeteksi awal bicara
    compute_s: float = 0.0      # waktu Whisper di putaran ini
    buffer_s: float = 0.0       # panjang audio yang diproses
    final_by: str = "agreement"  # "agreement" (LocalAgreement) atau "end_of_utterance"


class StreamingTranscriber:
    def __init__(self, asr: WhisperASR, source_label: str, min_chunk=MIN_CHUNK,
                 silence_end=SILENCE_END, use_prompt=True):
        self.asr = asr
        self.label = source_label
        self.min_chunk = min_chunk
        self.silence_end = silence_end
        self.use_prompt = use_prompt      # False = Whisper tidak diberi teks final sebelumnya sebagai konteks
        # Ambang anti-halusinasi 1 dan 4; nol = tidak ada batas (ablation / perilaku kode lama)
        self.min_speech = MIN_SPEECH if asr.anti_hallucination else 0.0
        self.prompt_min_words = PROMPT_MIN_WORDS if asr.anti_hallucination else 0
        self.vad = StreamingVAD()         # Silero VAD (ONNX, CPU) yang menyimpan memori antar-potongan

        self.total_samples = 0            # jumlah sampel yang sudah diterima sejak awal stream
        self.buf = np.zeros(0, np.float32)  # buffer audio ucapan yang sedang berlangsung
        self.buf_offset = 0.0             # detik stream untuk sampel pertama di buffer
        self.vad_rest = np.zeros(0, np.float32)  # sisa sampel < 512 yang belum dinilai VAD
        self.in_speech = False
        self.silence_run = 0.0            # lama hening berturut-turut (detik)
        self.unprocessed = 0.0            # audio baru yang belum dilihat Whisper (detik)
        self.hyp = HypothesisBuffer()
        self.utt_id = 0
        self.utt_final: list[Word] = []
        self.utt_speech_start = 0.0
        self.utt_speech = 0.0             # total detik "bicara" (VAD >= 0,5) di ucapan ini
        self.dropped_utts = 0             # ucapan yang dibuang karena bicaranya < MIN_SPEECH
        self.history = ""                 # teks final sebelumnya (untuk prompt)

    # --- VAD -----------------------------------------------------------------
    def _vad_step(self, chunk: np.ndarray) -> tuple[bool, bool]:
        """Perbarui status bicara/hening. Mengembalikan (baru_mulai_bicara, ucapan_selesai).
        Dipanggil SETELAH total_samples ditambah panjang chunk."""
        x = np.concatenate([self.vad_rest, chunk])
        x_start = (self.total_samples - len(x)) / SR  # detik stream untuk sampel pertama x
        n = len(x) // VAD_WINDOW * VAD_WINDOW
        self.vad_rest = x[n:]
        started = ended = False
        if n == 0:
            return started, ended
        probs = self.vad(x[:n])
        for i, p in enumerate(probs):
            if p >= VAD_THRESHOLD:
                if not self.in_speech:
                    self.in_speech = True
                    started = True
                    self.utt_speech_start = x_start + i * VAD_WINDOW / SR
                    self.utt_speech = 0.0
                self.silence_run = 0.0
                self.utt_speech += VAD_WINDOW / SR  # total waktu yang benar-benar dinilai "bicara"
            elif p < VAD_NEG_THRESHOLD and self.in_speech:
                self.silence_run += VAD_WINDOW / SR
                if self.silence_run >= self.silence_end:
                    ended = True
            # 0,35 <= p < 0,5: zona ragu-ragu -> status tidak berubah, hitungan hening juga tidak
        return started, ended

    # --- input audio -----------------------------------------------------------
    def add_audio(self, chunk: np.ndarray) -> list[Update]:
        """Masukkan audio baru. Mengembalikan 0 atau lebih Update untuk ditampilkan."""
        if len(chunk) == 0:
            return []
        updates = []
        self.total_samples += len(chunk)
        self.buf = np.concatenate([self.buf, chunk])
        was_speech = self.in_speech
        started, ended = self._vad_step(chunk)

        if not was_speech and not started:
            # Masih hening: buang audio lama, sisakan PRE_ROLL detik terakhir saja
            keep = int(PRE_ROLL * SR)
            if len(self.buf) > keep:
                self.buf = self.buf[-keep:]
            self.buf_offset = self.total_samples / SR - len(self.buf) / SR
            return []

        if started:
            self.unprocessed = len(self.buf) / SR
        else:
            self.unprocessed += len(chunk) / SR

        if ended:
            upd = self._finish_utterance()
            if upd is not None:
                updates.append(upd)
        elif self.unprocessed >= self.min_chunk:
            if self.utt_speech >= self.min_speech:
                updates.append(self._process())
            else:
                # Bicaranya belum cukup panjang: Whisper belum dijalankan (anti-halusinasi 1).
                # Buffer tetap dijaga agar tidak tumbuh tanpa batas.
                self._trim()
        return updates

    def flush(self) -> list[Update]:
        """Sumber audio berhenti (Stop / file habis): finalkan ucapan yang tersisa."""
        if self.in_speech and len(self.buf):
            upd = self._finish_utterance()
            return [upd] if upd is not None else []
        return []

    # --- inferensi -------------------------------------------------------------
    def _prompt(self) -> str:
        if not self.use_prompt:
            return ""
        # 200 karakter teks final terakhir sebagai konteks (seperti whisper_streaming).
        # Membantu Whisper konsisten dalam ejaan, nama, dan gaya penulisan.
        text = self.history + "".join(w.text for w in self.utt_final)
        return text[-200:]

    def _run_whisper(self) -> tuple[float, list[Word]]:
        t = time.perf_counter()
        words = self.asr.transcribe(self.buf, self._prompt())
        compute = time.perf_counter() - t
        # timestamp Whisper relatif terhadap awal buffer -> ubah ke detik stream
        for w in words:
            w.start += self.buf_offset
            w.end += self.buf_offset
        self.unprocessed = 0.0
        return compute, words

    def _process(self) -> Update:
        buffer_s = len(self.buf) / SR
        compute, words = self._run_whisper()
        self.hyp.insert(words)
        commit = self.hyp.flush()
        self.utt_final += commit
        self._trim()
        return Update(self.label, self.utt_id, commit, list(self.hyp.prev), list(self.utt_final),
                      False, self.utt_speech_start, compute, buffer_s, "agreement")

    def _finish_utterance(self) -> Update | None:
        # Anti-halusinasi 1: total bicara terlalu pendek -> kemungkinan besar bunyi sesaat
        # (batuk, ketukan, potongan obrolan di latar). Whisper tidak dijalankan sama sekali.
        # Aman dibuang: Whisper belum pernah dijalankan di ucapan ini (lihat add_audio), jadi
        # belum ada teks apa pun yang tampil di layar.
        if self.utt_speech < self.min_speech:
            self.dropped_utts += 1
            self._reset_utterance()
            return None

        buffer_s = len(self.buf) / SR
        compute, words = self._run_whisper()
        self.hyp.insert(words)
        commit = self.hyp.flush() + self.hyp.commit_all()  # finalkan semuanya
        self.utt_final += commit
        upd = Update(self.label, self.utt_id, commit, [], list(self.utt_final), True,
                     self.utt_speech_start, compute, buffer_s, "end_of_utterance")
        # Teks final disimpan sebagai konteks prompt, KECUALI ucapan pendek (anti-halusinasi 4):
        # halusinasi hampir selalu pendek, dan kalau masuk prompt Whisper cenderung mengulanginya
        # di ucapan berikutnya. Ucapan pendek asli ("oke", "siap") juga hampir tidak menambah konteks.
        text = "".join(w.text for w in self.utt_final)
        if len(text.split()) >= self.prompt_min_words:
            self.history = (self.history + text)[-400:]
        self.utt_id += 1
        self._reset_utterance()
        return upd

    def _reset_utterance(self):
        """Kosongkan keadaan ucapan; siap untuk ucapan berikutnya."""
        self.utt_final = []
        self.utt_speech = 0.0
        self.in_speech = False
        self.silence_run = 0.0
        self.unprocessed = 0.0
        self.hyp.prev = []
        # audio ucapan lama sudah dibuang, jadi tidak mungkin terulang di hipotesis berikutnya;
        # kosongkan supaya kata yang memang diucapkan ulang ("ya ... ya") tidak ikut terbuang
        self.hyp.committed_tail = []
        keep = int(PRE_ROLL * SR)
        self.buf = self.buf[-keep:]
        self.buf_offset = self.total_samples / SR - len(self.buf) / SR

    def _trim(self):
        """Pangkas buffer di ujung kata final terakhir kalau buffer sudah terlalu panjang."""
        dur = len(self.buf) / SR
        if dur > BUFFER_TRIM and self.utt_final:
            cut = self.utt_final[-1].end
        elif dur > BUFFER_MAX:
            cut = self.buf_offset + dur - BUFFER_TRIM  # darurat: tidak ada kata final sama sekali
        else:
            return
        n = int((cut - self.buf_offset) * SR)
        if n > 0:
            self.buf = self.buf[n:]
            self.buf_offset = cut


# ---------------------------------------------------------------------------
# 4. Loop utama satu sumber: baca audio -> transcriber -> callback tampilan
# ---------------------------------------------------------------------------
def run_stream(source, transcriber: StreamingTranscriber, on_update, stop_event: threading.Event,
               start_source: bool = True):
    """Jalankan sampai stop_event diset atau sumber file habis.
    Dipisah sebagai fungsi supaya tiap sumber bisa jalan di thread sendiri.
    start_source=False: sumber sudah di-start oleh pemanggil (lihat live_terminal: stream
    audio Windows harus dibuka berurutan dari thread utama, bukan bersamaan dari thread lain)."""
    if start_source:
        source.start()
    try:
        while not stop_event.is_set():
            chunk = source.read(timeout=0.1)
            if len(chunk) == 0 and source.finished:
                chunk = source.read(timeout=0)  # ambil sisa terakhir (hindari race)
                for u in transcriber.add_audio(chunk):
                    on_update(u)
                break
            for u in transcriber.add_audio(chunk):
                on_update(u)
    finally:
        source.stop()
        for u in transcriber.flush():
            on_update(u)
