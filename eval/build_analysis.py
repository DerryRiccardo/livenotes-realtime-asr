"""
Bahan analisis untuk laporan (Bab 5 & 7): tabel dan grafik, SEMUANYA dihitung dari file hasil.

Masukan (harus sudah ada; dibuat oleh run_eval.py, per_giliran.py, eval_filter.py,
make_condition_noise_campuran.py):
  results/<kondisi>/ringkasan.json, kesalahan.csv, kata.csv, per_kalimat.csv, transkrip.csv
  results/filter_eval/ringkasan.json
  data/kondisi/e2_campuran/ringkasan.json + noise_campuran_snr*.wav, data/test_data/*

Keluaran di results/analisis/:
  analisis_hasil.md            semua tabel + tautan grafik (siap disalin ke laporan)
  kesalahan_berkategori.csv    setiap kesalahan + kategorinya (bahan tabel error analysis)
  level_per_giliran.csv        level suara & SNR lokal per giliran di rekaman Discord
  grafik/*.png                 grafik (PNG 200 dpi, latar putih, untuk Word/PDF)

KATEGORI KESALAHAN (aturan sederhana, dicek berurutan, yang pertama cocok menang):
  1. Halusinasi / sisipan  : Insertion murni (tidak ada kata referensi), mis. "terima kasih telah menonton"
  2. Beda ejaan/penulisan  : maknanya sama, hanya tulisannya beda, mis. "TemanBulu"->"teman bulu",
                             "nggak"->"gak", "responsive"->"responsif" (daftar VARIAN di bawah)
  3. Nama orang            : referensi memuat Derry / Akira / Warren / Hendra
  4. Istilah teknis/produk : referensi memuat kata di daftar ISTILAH (Firebase, Trello, deadline, ...)
  5. Angka & waktu         : referensi memuat kata bilangan atau "jam"
  6. Filler                : referensi memuat filler (eh, eee, hmm, ...)
  7. Kata Inggris lain     : referensi memuat kata Inggris umum di daftar INGGRIS (guys, scope, good job, ...)
  8. Salah dengar lainnya  : sisanya (kata Indonesia sehari-hari)
Daftar kata ditulis eksplisit supaya mudah dicek dan dijelaskan saat demo.
"""

import csv
import json
import statistics
import sys
import wave
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # tanpa jendela, langsung simpan ke file
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.audio_utils import SR, load_audio  # noqa: E402
from app.vad import WINDOW, StreamingVAD  # noqa: E402
from eval.per_giliran import NASKAH, per_giliran, per_pembicara  # noqa: E402
from eval.wer_utils import FILLER_RE  # noqa: E402

RESULTS = ROOT / "results"
OUT = RESULTS / "analisis"
FIG = OUT / "grafik"

# Kondisi UTAMA yang dibahas di laporan: (folder, label pendek untuk grafik/tabel).
# E2 utama = noise campuran (ketikan + suasana ramai + percakapan pelan) pada SNR total 10 dB.
KONDISI = [
    ("baseline_giliran", "Baseline"),
    ("e1_discord", "E1 Discord"),
    ("e2_campuran_snr10", "E2 (campuran 10 dB)"),
]
# Analisis sensitivitas (hanya satu tabel + satu grafik): E1 tanpa noise lalu tiga tingkat SNR.
SENSITIVITAS = [
    ("e1_discord", "Tanpa noise (E1)"),
    ("e2_campuran_snr20", "SNR 20 dB"),
    ("e2_campuran_snr10", "SNR 10 dB"),
    ("e2_campuran_snr5", "SNR 5 dB"),
]
# Pembanding jenis noise (SNR sama 10 dB) dan ablation anti-halusinasi
JENIS_NOISE = [
    ("e1_discord", "Tanpa noise (E1)"),
    ("e2_discord_snr10", "Ketikan saja 10 dB"),
    ("e2_campuran_snr10", "Campuran 10 dB"),
]
ABLATION = [
    ("e2_campuran_snr10_tanpa_antihalusinasi", "Anti-halusinasi MATI"),
    ("e2_campuran_snr10", "Anti-halusinasi AKTIF"),
]
# Ablation pada audio bersih (baseline). Dibahas terpisah karena baseline terdiri dari 6 file,
# jadi "kata di luar ucapan" (butuh masker rekaman Discord) tidak bisa dihitung di sini.
ABLATION_BASELINE = [
    ("baseline_giliran_tanpa_antihalusinasi", "Anti-halusinasi MATI"),
    ("baseline_giliran", "Anti-halusinasi AKTIF"),
]
SEMUA = list(dict.fromkeys(f for f, _ in KONDISI + SENSITIVITAS + JENIS_NOISE + ABLATION))  # folder yang dibaca
LABEL = dict(ABLATION) | dict(JENIS_NOISE) | dict(SENSITIVITAS) | dict(KONDISI)
# Kata dianggap "di luar ucapan asli" kalau rentangnya tidak menyentuh bagian bicara rekaman
# Discord asli (Silero VAD, file tanpa noise) yang dilebarkan MARGIN detik di kedua sisi.
MARGIN_UCAPAN_S = 0.5

# --- daftar kata untuk kategori ------------------------------------------------------
NAMA = {"derry", "akira", "warren", "hendra"}
ISTILAH = {"temanbulu", "firebase", "npm", "node", "nodejs", "jsnya", "srs", "figma", "trello",
           "kaggle", "github", "react", "crud", "frontendnya", "backendnya", "deadlinenya",
           "dataset", "database", "authentication", "package", "dipush", "pull", "request",
           "realtime", "responsive", "form", "ui", "dummy", "dummynya", "slidenya", "scopenya",
           "chat", "chatnya", "login", "register", "submit", "website", "websitenya",
           "development", "use", "case", "diagram", "difilter", "install", "error", "katalog"}
INGGRIS = {"guys", "call", "project", "software", "engineering", "user", "shelter", "good", "job",
           "miss", "thanks", "oke", "progressnya", "update", "versi"}
ANGKA = {"satu", "dua", "tiga", "empat", "lima", "enam", "tujuh", "delapan", "sembilan", "sepuluh",
         "sebelas", "belas", "puluh", "ratus", "ribu", "jam"}
# varian penulisan -> bentuk di naskah (maknanya sama, hanya ejaan/bentuk informal yang beda)
VARIAN = {"gak": "nggak", "enggak": "nggak", "ga": "nggak", "responsif": "responsive",
          "catalog": "katalog", "kalo": "kalau", "cuman": "cuma", "ade": "adek", "tau": "tahu",
          "pake": "pakai", "mengurus": "ngurus", "menyelesaikan": "nyelesaiin", "temen": "teman",
          "progresnya": "progressnya", "skopnya": "scopenya", "dipilter": "difilter"}

# --- gaya grafik (palet kategorikal tervalidasi, urutan tetap) ---------------------------
WARNA = ["#257de0", "#f47230", "#00b894"]  # slot 1-3: biru, oranye, hijau toska
TEKS, TEKS2, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({
    "font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": TEKS2, "xtick.color": TEKS2,
    "ytick.color": TEKS2, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
    "axes.axisbelow": True, "axes.spines.top": False, "axes.spines.right": False,
    "axes.titlesize": 11, "axes.titleweight": "bold", "axes.titlecolor": TEKS,
    "legend.frameon": False, "figure.dpi": 100, "savefig.dpi": 200, "savefig.bbox": "tight",
})


def koma(x, d=2) -> str:
    """Format angka gaya Indonesia (koma desimal)."""
    return f"{x:.{d}f}".replace(".", ",")


def pct(x, d=2) -> str:
    return koma(x * 100, d) + "%"


def read_csv(path: Path) -> list[dict]:
    with open(path, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, rows: list[dict]):
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def md_table(header: list[str], rows: list[list]) -> list[str]:
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return out


# --- kategori kesalahan ------------------------------------------------------------------
def kategori(tipe: str, ref: str, hyp: str) -> str:
    r = ref.split()
    if not r:
        return "Halusinasi / sisipan"
    canon = "".join(VARIAN.get(w, w) for w in hyp.split())
    if canon == "".join(r):  # sama persis setelah spasi dibuang & varian disamakan
        return "Beda ejaan/penulisan"
    if NAMA & set(r):
        return "Nama orang"
    if ISTILAH & set(r):
        return "Istilah teknis/produk"
    if ANGKA & set(r):
        return "Angka & waktu"
    if any(FILLER_RE.match(w) for w in r):
        return "Filler"
    if INGGRIS & set(r):
        return "Kata Inggris lain"
    return "Salah dengar lainnya"


URUTAN_KATEGORI = ["Halusinasi / sisipan", "Beda ejaan/penulisan", "Nama orang",
                   "Istilah teknis/produk", "Angka & waktu", "Filler", "Kata Inggris lain",
                   "Salah dengar lainnya"]


# --- level suara & SNR lokal per giliran di rekaman Discord ------------------------------
def envelope(x: np.ndarray, hop=160) -> np.ndarray:
    """Pola energi (log RMS per 10 ms), dinormalisasi; dipakai untuk mencari posisi giliran."""
    a = x[: len(x) // hop * hop].reshape(-1, hop)
    e = np.log10(np.sqrt((a ** 2).mean(1)) + 1e-4)
    return (e - e.mean()) / (e.std() + 1e-9)


def read_wav(path: Path) -> np.ndarray:
    with wave.open(str(path)) as w:
        return np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32) / 32768


def full_discord_mask() -> tuple[np.ndarray, np.ndarray]:
    """Rekaman Discord asli (tanpa noise) dan masker per sampel 'ada orang bicara' (Silero VAD)."""
    full = load_audio(ROOT / "data" / "test_data" / "full_discord.mp3")
    n = len(full) // WINDOW * WINDOW
    mask = np.concatenate([np.repeat(StreamingVAD()(full[:n]) >= 0.5, WINDOW),
                           np.zeros(len(full) - n, bool)])
    return full, mask


def level_per_giliran(full: np.ndarray, mask: np.ndarray) -> list[dict]:
    """Posisi tiap giliran di full_discord dicari dengan korelasi silang pola energi terhadap
    file gilirannya. Lalu dihitung level ucapan (hanya jendela VAD bicara) dan, untuk E2,
    SNR LOKAL = level ucapan giliran itu dibanding level noise yang dicampur di rentang yang sama.
    Ini menjelaskan kenapa noise berdampak beda pada tiap pembicara walaupun SNR rata-ratanya sama."""
    camp_dir = ROOT / "data" / "kondisi" / "e2_campuran"
    e2 = json.loads((camp_dir / "ringkasan.json").read_text(encoding="utf-8"))
    # noise_campuran_snrX.wav = noise yang dicampur SETELAH skala anti-clipping; dibagi skalanya
    # supaya levelnya sebanding dengan ucapan asli (ucapan di campuran juga ikut dikecilkan).
    noises = {k["snr_target_db"]: read_wav(camp_dir / f"noise_campuran_snr{k['snr_target_db']}.wav")
              / k["skala_anti_clipping"] for k in e2["kondisi"]}
    env_full = envelope(full)

    # tahap 1: cari posisi awal setiap giliran
    found = []
    for g in NASKAH["urutan_rapat"]:
        kode = NASKAH["pembicara"][NASKAH["peran"][g]]["kode"]
        turn = load_audio(ROOT / "data" / "test_data" / f"{kode}_{g}.m4a")
        env_t = envelope(turn)
        m = len(env_full) + len(env_t)
        c = np.fft.irfft(np.fft.rfft(env_full, m) * np.conj(np.fft.rfft(env_t, m)), m)[: len(env_full)]
        start = int(np.argmax(c))
        seg_e = env_full[start: start + len(env_t)]
        r = float(np.corrcoef(seg_e, env_t[: len(seg_e)])[0, 1])
        found.append((g, start * 160, len(turn), r))

    # tahap 2: rentang giliran berakhir paling lambat saat giliran berikutnya mulai
    # (file giliran lokal bisa punya ekor hening lebih panjang dari jeda di panggilan,
    # jadi tanpa batas ini rentangnya ikut memuat suara pembicara berikutnya)
    rows = []
    for i, (g, a, n_turn, r) in enumerate(found):
        nxt = found[i + 1][1] if i + 1 < len(found) else len(full)
        b = min(a + n_turn, nxt, len(full))
        sel = mask[a:b]
        p_sp = float(np.mean(full[a:b][sel] ** 2))
        row = {"giliran": g, "pembicara": NASKAH["pembicara"][NASKAH["peran"][g]]["nama"],
               "mulai_s": round(a / SR, 1), "selesai_s": round(b / SR, 1), "korelasi_r": round(r, 2),
               "level_ucapan_dbfs": round(10 * np.log10(p_sp), 1)}
        for snr, noise in noises.items():
            p_n = float(np.mean(noise[a:b] ** 2))
            row[f"snr_lokal_{snr}db"] = round(10 * np.log10(p_sp / p_n), 1)
        rows.append(row)
    return rows


# --- grafik --------------------------------------------------------------------------------
def fig_wer_kondisi(summ: dict):
    labels = [lab for _, lab in KONDISI]
    parts = [("Substitusi", "S"), ("Deletion", "D"), ("Insertion", "I")]
    fig, ax = plt.subplots(figsize=(7.2, 3.8))
    bottom = np.zeros(len(KONDISI))
    for (name, k), col in zip(parts, WARNA):
        vals = np.array([summ[f][k] / summ[f]["N"] * 100 for f, _ in KONDISI])
        ax.bar(labels, vals, 0.55, bottom=bottom, color=col, label=name, edgecolor="white", linewidth=1.5)
        bottom += vals
    for i, f in enumerate(f for f, _ in KONDISI):
        ax.text(i, bottom[i] + 0.4, pct(summ[f]["wer_korpus"], 1), ha="center", va="bottom",
                color=TEKS, fontweight="bold")
    ax.set_ylabel("WER (%)")
    ax.set_ylim(0, max(bottom) * 1.15)
    ax.grid(axis="x", visible=False)
    ax.set_title("WER per kondisi, dipecah menjadi S / D / I (N = 475 kata)", loc="left")
    ax.legend(ncol=3, loc="upper left")
    fig.savefig(FIG / "wer_per_kondisi.png")
    plt.close(fig)


def fig_wer_pembicara(spk: dict):
    labels = [lab for _, lab in KONDISI]
    x = np.arange(len(labels))
    fig, ax = plt.subplots(figsize=(7.2, 3.8))
    names = [p["pembicara"] for p in spk[KONDISI[0][0]]]
    for i, (name, col) in enumerate(zip(names, WARNA)):
        y = [spk[f][i]["wer"] * 100 for f, _ in KONDISI]
        ax.plot(x, y, color=col, linewidth=2, marker="o", markersize=7,
                markeredgecolor="white", markeredgewidth=1.5, label=name)
        ax.text(x[-1] + 0.12, y[-1], f"{name} {koma(y[-1], 1)}%", va="center", color=TEKS)
    ax.set_xticks(x, labels)
    ax.set_xlim(-0.3, len(labels) - 0.3 + 0.9)
    ax.set_ylim(0, None)
    ax.set_ylabel("WER (%)")
    ax.grid(axis="x", visible=False)
    ax.set_title("WER per pembicara di setiap kondisi", loc="left")
    ax.legend(loc="upper left")
    fig.savefig(FIG / "wer_per_pembicara.png")
    plt.close(fig)


def fig_latency(words: dict):
    labels = [lab for _, lab in KONDISI]
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.8), sharey=True)
    for ax, col, title in [(axes[0], "latency_awal_s", "Kata pertama kali tampil (partial)"),
                           (axes[1], "latency_final_s", "Kata menjadi final")]:
        data = [[float(w[col]) for w in words[f]] for f, _ in KONDISI]
        bp = ax.boxplot(data, widths=0.5, patch_artist=True, showfliers=True,
                        medianprops={"color": TEKS, "linewidth": 2},
                        flierprops={"marker": "o", "markersize": 3, "markerfacecolor": WARNA[0],
                                    "markeredgecolor": "none", "alpha": 0.4})
        for b in bp["boxes"]:
            b.set(facecolor="#d6e6f9", edgecolor=WARNA[0])
        for i, d in enumerate(data, 1):
            ax.text(i + 0.3, statistics.median(d), koma(statistics.median(d)), va="center",
                    fontsize=8, color=TEKS)
        ax.set_xticks(range(1, len(labels) + 1), labels, rotation=20)
        ax.set_title(title, loc="left")
        ax.grid(axis="x", visible=False)
    axes[0].set_ylabel("Latency per kata (detik)")
    fig.suptitle("Sebaran latency per kata (garis tebal = median)", x=0.06, y=1.04, ha="left",
                 fontweight="bold", color=TEKS)
    fig.savefig(FIG / "latency_per_kondisi.png")
    plt.close(fig)


def fig_latency_waktu(words_e1: list[dict]):
    t = np.array([float(w["akhir_s"]) for w in words_e1])
    lat = np.array([float(w["latency_final_s"]) for w in words_e1])
    order = np.argsort(t)
    t, lat = t[order], lat[order]
    # median bergulir 30 kata: memperlihatkan apakah latency naik sepanjang aliran panjang
    k = 30
    roll = [np.median(lat[max(0, i - k // 2): i + k // 2 + 1]) for i in range(len(lat))]
    fig, ax = plt.subplots(figsize=(9, 3.4))
    ax.scatter(t, lat, s=10, color=WARNA[0], alpha=0.35, edgecolors="none", label="Satu kata")
    ax.plot(t, roll, color=TEKS, linewidth=2, label="Median bergulir 30 kata")
    ax.set_xlabel("Posisi di rekaman Discord (detik)")
    ax.set_ylabel("Latency final (detik)")
    ax.set_ylim(0, None)
    ax.set_title("E1: latency final per kata sepanjang aliran 275 detik", loc="left")
    ax.legend(loc="upper right")
    fig.savefig(FIG / "latency_sepanjang_e1.png")
    plt.close(fig)


def fig_kategori(cat_counts: dict):
    pilih = KONDISI
    cats = URUTAN_KATEGORI[::-1]  # dari bawah ke atas supaya urutan tabel = urutan baca dari atas
    y = np.arange(len(cats))
    h = 0.26
    fig, ax = plt.subplots(figsize=(8, 4.6))
    for j, ((f, lab), col) in enumerate(zip(pilih, WARNA)):
        vals = [cat_counts[f].get(c, 0) for c in cats]
        ax.barh(y + (1 - j) * h, vals, h, color=col, label=lab, edgecolor="white", linewidth=1)
    ax.set_yticks(y, cats)
    ax.set_xlabel("Jumlah kata salah (S + D + I)")
    ax.grid(axis="y", visible=False)
    ax.set_title("Jenis kesalahan per kondisi", loc="left")
    ax.legend(loc="upper center", bbox_to_anchor=(0.4, -0.13), ncol=3)  # di bawah grafik, tidak menimpa batang
    fig.savefig(FIG / "kategori_kesalahan.png")
    plt.close(fig)


def fig_snr_lokal(levels: list[dict], turns: dict):
    """WER tiap giliran terhadap SNR lokalnya (3 tingkat noise), warna = pembicara."""
    fig, ax = plt.subplots(figsize=(7.2, 3.8))
    names = list(dict.fromkeys(r["pembicara"] for r in levels))
    for name, col in zip(names, WARNA):
        xs, ys = [], []
        for snr in (20, 10, 5):
            tw = {t["giliran"]: t for t in turns[f"e2_campuran_snr{snr}"]}
            for r in levels:
                if r["pembicara"] == name:
                    xs.append(r[f"snr_lokal_{snr}db"])
                    ys.append(tw[r["giliran"]]["wer"] * 100)
        ax.scatter(xs, ys, s=50, color=col, edgecolors="white", linewidths=1.5, label=name, zorder=3)
    ax.set_xlabel("SNR lokal giliran (dB)  ->  makin kanan makin bersih")
    ax.set_ylabel("WER giliran (%)")
    ax.set_ylim(0, None)
    ax.set_title("Sensitivitas: WER per giliran terhadap SNR lokalnya", loc="left")
    ax.legend(loc="upper right")
    fig.savefig(FIG / "wer_vs_snr_lokal.png")
    plt.close(fig)


def fig_sensitivitas(summ: dict, spk: dict):
    """WER keseluruhan dan per pembicara dari tanpa noise sampai SNR 5 dB."""
    x = np.arange(len(SENSITIVITAS))
    fig, ax = plt.subplots(figsize=(7.2, 3.8))
    ax.axvspan(1.6, 2.4, color="#f2f2f2", zorder=0)
    ax.text(2, 1, "kondisi utama", ha="center", color=TEKS2, fontsize=8)
    total = [summ[f]["wer_korpus"] * 100 for f, _ in SENSITIVITAS]
    ax.plot(x, total, color=TEKS, linewidth=2, linestyle="--", marker="s", markersize=6, label="Semua")
    ax.text(x[-1] + 0.12, total[-1], f"Semua {koma(total[-1], 1)}%", va="center", color=TEKS)
    names = [p["pembicara"] for p in spk[SENSITIVITAS[0][0]]]
    for i, (name, col) in enumerate(zip(names, WARNA)):
        y = [spk[f][i]["wer"] * 100 for f, _ in SENSITIVITAS]
        ax.plot(x, y, color=col, linewidth=2, marker="o", markersize=7,
                markeredgecolor="white", markeredgewidth=1.5, label=name)
        dy = -1.2 if name == "Akira" else 0  # geser sedikit supaya label Akira tidak menimpa "Semua"
        ax.text(x[-1] + 0.12, y[-1] + dy, f"{name} {koma(y[-1], 1)}%", va="center", color=TEKS)
    ax.set_xticks(x, [lab for _, lab in SENSITIVITAS])
    ax.set_xlim(-0.3, len(x) - 0.3 + 0.9)
    ax.set_ylim(0, None)
    ax.set_ylabel("WER (%)")
    ax.grid(axis="x", visible=False)
    ax.set_title("Sensitivitas: WER saat noise campuran makin keras", loc="left")
    ax.legend(loc="upper left")
    fig.savefig(FIG / "sensitivitas_snr.png")
    plt.close(fig)


# --- teks di luar ucapan asli (indikator halusinasi / suara orang lain) ----------------------
def ucapan_frasa_halusinasi(folder: str, phrases: set, prefixes: set) -> list[str]:
    """Baris transkrip (ucapan final) yang memuat frasa halusinasi khas dari halusinasi.txt."""
    from app.asr_engine import normalize_phrase

    return [u["teks"] for u in read_csv(RESULTS / folder / "transkrip.csv")
            # dicocokkan per kata utuh (spasi di kedua sisi), supaya "you" tidak cocok dengan "young"
            if (t := normalize_phrase(u["teks"])) and (any(f" {ph} " in f" {t} " for ph in phrases)
                                                       or any(t.startswith(p) for p in prefixes))]


def teks_di_luar_ucapan(folder: str, mask: np.ndarray, phrases: set, prefixes: set) -> dict:
    """Hitung kata final yang muncul di bagian yang pada rekaman Discord ASLI tidak ada orang bicara.
    Kata seperti ini pasti bukan ucapan peserta rapat: isinya bisa halusinasi Whisper atau ucapan
    percakapan di latar yang ikut tertangkap. Ucapan (baris transkrip) yang isinya frasa
    halusinasi khas juga dihitung terpisah."""
    from app.asr_engine import normalize_phrase

    margin = int(MARGIN_UCAPAN_S * SR)
    # lebarkan masker: kata yang ujungnya mepet ucapan asli tidak dihitung "di luar"
    idx = np.flatnonzero(mask)
    wide = np.zeros(len(mask), bool)
    if len(idx):
        # jendela bicara digabung, lalu tiap rentang dilebarkan margin
        cuts = np.flatnonzero(np.diff(idx) > 1)
        for a, b in zip(np.r_[idx[0], idx[cuts + 1]], np.r_[idx[cuts], idx[-1]]):
            wide[max(0, a - margin): b + margin + 1] = True
    words = read_csv(RESULTS / folder / "kata.csv")
    luar = [w for w in words
            if not wide[int(float(w["mulai_s"]) * SR): max(int(float(w["akhir_s"]) * SR), int(float(w["mulai_s"]) * SR) + 1)].any()]
    halu = ucapan_frasa_halusinasi(folder, phrases, prefixes)
    dur_min = len(mask) / SR / 60
    return {"kata_final": len(words), "kata_di_luar_ucapan": len(luar),
            "kata_di_luar_per_menit": round(len(luar) / dur_min, 2),
            "contoh_di_luar": " / ".join(w["kata"].strip() for w in luar[:25]),
            "ucapan_frasa_halusinasi": len(halu), "contoh_frasa_halusinasi": " / ".join(halu[:6])}


# --- utama ----------------------------------------------------------------------------------
def main():
    FIG.mkdir(parents=True, exist_ok=True)
    summ = {f: json.loads((RESULTS / f / "ringkasan.json").read_text(encoding="utf-8")) for f in SEMUA}
    words = {f: read_csv(RESULTS / f / "kata.csv") for f in SEMUA}
    turns = {f: per_giliran(RESULTS / f) for f in SEMUA}
    spk = {f: per_pembicara(turns[f]) for f in SEMUA}

    # kesalahan + kategori
    errs, cat_counts = [], {}
    base_refs = set()
    for f in SEMUA:
        lab = LABEL[f]
        cat_counts[f] = {}
        for r in read_csv(RESULTS / f / "kesalahan.csv"):
            n = int(r["S"]) + int(r["D"]) + int(r["I"])
            c = kategori(r["tipe"], r["referensi"], r["output"])
            cat_counts[f][c] = cat_counts[f].get(c, 0) + n
            if f == "baseline_giliran":
                base_refs.add(r["referensi"])
            errs.append({"kondisi": lab, "item": r["kalimat"], "referensi": r["referensi"],
                         "output": r["output"], "tipe": r["tipe"], "kategori": c, "jumlah_kata_salah": n,
                         "juga_salah_di_baseline": "" if f == "baseline_giliran"
                         else ("ya" if r["referensi"] in base_refs else "tidak")})
    write_csv(OUT / "kesalahan_berkategori.csv", errs)

    full, mask = full_discord_mask()
    levels = level_per_giliran(full, mask)
    write_csv(OUT / "level_per_giliran.csv", levels)

    fig_wer_kondisi(summ)
    fig_wer_pembicara(spk)
    fig_latency(words)
    fig_latency_waktu(words["e1_discord"])
    fig_kategori(cat_counts)
    fig_snr_lokal(levels, turns)
    fig_sensitivitas(summ, spk)

    # ---------------- markdown ----------------
    labs = [lab for _, lab in KONDISI]
    md = ["# Bahan Analisis Hasil Evaluasi LiveNotes", "",
          "Dibuat otomatis oleh `eval/build_analysis.py` dari file di `results/`. Jangan diedit manual; "
          "jalankan ulang skripnya kalau hasil berubah.", "",
          "Semua kondisi: faster-whisper large-v3-turbo, `language=\"id\"`, CUDA float16, mode streaming "
          "real-time (`eval/run_eval.py`), laptop RTX 4050 di charger. WER dihitung pada output mentah "
          "(sebelum filter) setelah normalisasi `eval/wer_utils.py`.", ""]

    # 1. data uji
    md += ["## 1. Data uji", ""]
    base_rows = read_csv(RESULTS / "baseline_giliran" / "per_kalimat.csv")
    rows = []
    for r in base_rows:
        g = r["kalimat"].split("_")[1]
        rows.append([r["kalimat"], NASKAH["pembicara"][NASKAH["peran"][g]]["nama"], g,
                     len(NASKAH["blok"][g]), r["N"], koma(float(r["durasi_audio_s"]), 1)])
    e1_row = read_csv(RESULTS / "e1_discord" / "per_kalimat.csv")[0]
    rows.append(["full_discord", "semua", "g1-g6", len(NASKAH["kalimat"]), e1_row["N"],
                 koma(float(e1_row["durasi_audio_s"]), 1)])
    md += md_table(["File", "Pembicara", "Giliran", "Kalimat", "Kata referensi (N)", "Durasi (s)"], rows)

    # 2. WER per kondisi
    md += ["", "## 2. WER per kondisi", "", "![WER per kondisi](grafik/wer_per_kondisi.png)", ""]
    rows = []
    for f, lab in KONDISI:
        s = summ[f]
        d = s["wer_korpus"] - summ["baseline_giliran"]["wer_korpus"]
        rows.append([lab, pct(s["wer_korpus"]), s["S"], s["D"], s["I"], s["N"],
                     pct(s["wer_korpus_tanpa_filler"]),
                     "-" if f == "baseline_giliran" else ("+" if d >= 0 else "") + koma(d * 100) + " poin"])
    md += md_table(["Kondisi", "WER", "S", "D", "I", "N", "WER tanpa filler", "Selisih vs baseline"], rows)

    # WER bila beda ejaan tidak dihitung
    ej = {f: cat_counts[f].get("Beda ejaan/penulisan", 0) for f, _ in KONDISI}
    md += ["", "Porsi kesalahan yang hanya **beda ejaan/penulisan** (makna sama, mis. \"TemanBulu\" -> "
           "\"teman bulu\", \"nggak\" -> \"gak\"). Kolom terakhir adalah WER jika kesalahan jenis ini "
           "tidak dihitung, sebagai gambaran berapa banyak error yang sebenarnya bukan salah dengar.", ""]
    rows = []
    for f, lab in KONDISI:
        s = summ[f]
        tot = s["S"] + s["D"] + s["I"]
        rows.append([lab, tot, ej[f], pct(ej[f] / tot, 1), pct((tot - ej[f]) / s["N"])])
    md += md_table(["Kondisi", "Kata salah (S+D+I)", "Beda ejaan", "Porsi", "WER tanpa beda ejaan"], rows)

    # 3. per pembicara & giliran
    md += ["", "## 3. WER per pembicara dan per giliran", "",
           "![WER per pembicara](grafik/wer_per_pembicara.png)", ""]
    rows = []
    for i, p in enumerate(spk["baseline_giliran"]):
        rows.append([f"{p['pembicara']} ({p['giliran']})", p["N"]]
                    + [pct(spk[f][i]["wer"]) for f, _ in KONDISI])
    md += md_table(["Pembicara", "N"] + labs, rows)
    md += ["", "Per giliran (E1/E2: kesalahan dibagi ke giliran lewat penyejajaran, lihat `eval/per_giliran.py`):", ""]
    rows = []
    for i, t in enumerate(turns["baseline_giliran"]):
        rows.append([t["giliran"], t["pembicara"], t["N"]] + [pct(turns[f][i]["wer"], 1) for f, _ in KONDISI])
    md += md_table(["Giliran", "Pembicara", "N"] + labs, rows)

    # 4. level & SNR lokal
    md += ["", "## 4. Level suara dan SNR lokal per giliran (rekaman Discord)", "",
           "Posisi giliran di `full_discord.mp3` dicari dengan korelasi silang pola energi terhadap file "
           "gilirannya (r = kemiripan; 1 = identik). Level ucapan hanya dari bagian yang terdeteksi bicara "
           "(Silero VAD). SNR lokal = level ucapan giliran itu dibanding noise yang dicampur pada rentang "
           "waktu yang sama (kondisi utama E2, SNR rata-rata 10 dB).", ""]
    rows = [[r["giliran"], r["pembicara"], f"{koma(r['mulai_s'], 1)}-{koma(r['selesai_s'], 1)}",
             koma(r["korelasi_r"]), koma(r["level_ucapan_dbfs"], 1), koma(r["snr_lokal_10db"], 1),
             pct(turns["e2_campuran_snr10"][i]["wer"], 1)] for i, r in enumerate(levels)]
    md += md_table(["Giliran", "Pembicara", "Rentang (s)", "r", "Level ucapan (dBFS)",
                    "SNR lokal E2 (dB)", "WER giliran E2"], rows)

    # 5. latency
    md += ["", "## 5. Latency dan kecepatan", "", "![Latency per kondisi](grafik/latency_per_kondisi.png)", ""]
    rows = []
    for f, lab in KONDISI:
        rt = summ[f]["realtime"]
        rows.append([lab, rt["jumlah_kata_final"], koma(rt["latency_awal"]["median"]),
                     koma(rt["latency_awal"]["p90"]), koma(rt["latency_final"]["median"]),
                     koma(rt["latency_final"]["p90"]), koma(rt["latency_final"]["max"]),
                     koma(rt["latency_tampil_pertama_ucapan"]["median"]),
                     koma(rt["komputasi_per_putaran"]["median"], 3), koma(rt["rtf"], 3)])
    md += md_table(["Kondisi", "Kata final", "Partial median (s)", "Partial p90 (s)", "Final median (s)",
                    "Final p90 (s)", "Final maks (s)", "Teks pertama per ucapan median (s)",
                    "Komputasi per putaran median (s)", "RTF"], rows)
    md += ["", "Partial = waktu sejak ujung audio kata sampai kata itu pertama kali tampil (abu-abu). "
           "Final = sampai kata itu tetap (hitam). Teks pertama per ucapan = sejak VAD mendeteksi orang mulai "
           "bicara sampai teks pertama muncul. RTF = total waktu komputasi / durasi audio (< 1 berarti lebih "
           "cepat dari real-time).", "", "![Latency sepanjang E1](grafik/latency_sepanjang_e1.png)", ""]
    lat = np.array([float(w["latency_final_s"]) for w in sorted(words["e1_discord"], key=lambda w: float(w["akhir_s"]))])
    thirds = np.array_split(lat, 3)
    md += md_table(["Bagian aliran E1", "Kata", "Latency final median (s)"],
                   [[nm, len(p), koma(float(np.median(p)))] for nm, p in
                    zip(["Sepertiga awal", "Sepertiga tengah", "Sepertiga akhir"], thirds)])

    # 6. kategori kesalahan
    md += ["", "## 6. Error analysis: jenis kesalahan", "",
           "Jumlah KATA salah (S + D + I) per kategori. Aturan kategori ada di docstring "
           "`eval/build_analysis.py`.", "", "![Kategori kesalahan](grafik/kategori_kesalahan.png)", ""]
    rows = [[c] + [cat_counts[f].get(c, 0) for f, _ in KONDISI] for c in URUTAN_KATEGORI]
    rows.append(["**Total**"] + [summ[f]["S"] + summ[f]["D"] + summ[f]["I"] for f, _ in KONDISI])
    md += md_table(["Kategori"] + labs, rows)

    # 7. contoh tabel Reference / System Output / Error Type
    md += ["", "## 7. Contoh kesalahan (Reference / System Output / Error Type)", "",
           "Contoh nyata dari hasil (teks sudah dinormalisasi). Daftar lengkap: "
           "`results/analisis/kesalahan_berkategori.csv`.", ""]
    rows, seen = [], set()
    for c in URUTAN_KATEGORI:
        k = 0
        for e in errs:
            key = (e["referensi"], e["output"])
            if e["kategori"] != c or key in seen or e["kondisi"] not in labs:
                continue
            seen.add(key)
            rows.append([c, e["kondisi"], e["referensi"] or "-", e["output"] or "-", e["tipe"]])
            k += 1
            if k == 4:
                break
    md += md_table(["Kategori", "Kondisi", "Reference", "System Output", "Error Type"], rows)

    # 8. kesalahan baru di E1/E2
    md += ["", "## 8. Kesalahan yang tidak ada di baseline", "",
           "Kesalahan di E1/E2 yang teks referensinya TIDAK salah di baseline (indikasi efek Discord/noise). "
           "Dihitung dalam jumlah kata salah.", ""]
    rows = []
    for f, lab in KONDISI[1:]:
        sub = [e for e in errs if e["kondisi"] == lab]
        baru = [e for e in sub if e["juga_salah_di_baseline"] == "tidak"]
        tot = sum(e["jumlah_kata_salah"] for e in sub)
        nb = sum(e["jumlah_kata_salah"] for e in baru)
        contoh = "; ".join(f"{e['referensi']} -> {e['output'] or '(hilang)'}"
                           for e in baru if e["referensi"])[:160]
        rows.append([lab, tot, nb, pct(nb / tot, 0), contoh + " ..."])
    md += md_table(["Kondisi", "Kata salah", "Baru (tidak salah di baseline)", "Porsi", "Contoh"], rows)

    # 9. filter
    fe = json.loads((RESULTS / "filter_eval" / "ringkasan.json").read_text(encoding="utf-8"))
    md += ["", "## 9. Evaluasi filter kata kasar dan filler", "",
           "8 kasus berlabel di `naskah.json` (3 umpatan harus disensor, 5 literal/penguat tidak boleh). "
           "Karena jumlahnya kecil, ini evaluasi kualitatif.", ""]
    rows = [[k, f"{m['benar']}/{m['jumlah_kasus']}", m["TP"], m["FP"], m["FN"], m["TN"],
             koma(m["precision"], 3) if isinstance(m["precision"], float) else m["precision"],
             koma(m["recall"], 3) if isinstance(m["recall"], float) else m["recall"]]
            for k, m in fe["kata_kasar"].items() if k == "referensi" or k in dict(KONDISI)]
    for r in rows:
        r[0] = "Teks referensi" if r[0] == "referensi" else LABEL[r[0]]
    md += md_table(["Teks yang difilter", "Benar", "TP", "FP", "FN", "TN", "Precision", "Recall"], rows)
    md += [""]
    kasus = read_csv(RESULTS / "filter_eval" / "kasus_kata_kasar.csv")
    order = ["referensi"] + [f for f, _ in KONDISI]
    tab = {}
    for r in kasus:
        tab.setdefault((r["kalimat"], r["kata"], r["label"]), {})[r["kondisi"]] = r
    rows = []
    for (k, kata, label), per in sorted(tab.items()):
        cells = []
        for o in order:
            r = per.get(o)
            if r is None:
                cells.append("-")
                continue
            ok = "benar" if r["hasil"] in ("TP", "TN") else "**SALAH**"
            note = "" if o == "referensi" or r["jenis_sejajar"] == "sama" else f" (ASR: {r['kata_asr']})"
            cells.append(f"{'disensor' if r['disensor'] == 'True' else 'tidak'} - {ok}{note}")
        rows.append([k, kata, label] + cells)
    md += md_table(["Kalimat", "Kata", "Label", "Referensi"] + labs, rows)
    md += [""]
    md += md_table(["Kondisi", "Filler di referensi", "Filler di output ASR", "Dibuang filter", "Sisa"],
                   [[LABEL[f["kondisi"]], f["filler_di_referensi"], f["filler_di_output_asr"], f["dibuang_filter"],
                     f["sisa_setelah_filter"]] for f in fe["filler"] if f["kondisi"] in dict(KONDISI)])

    # 10. sensitivitas tingkat noise
    md += ["", "## 10. Analisis sensitivitas tingkat noise (pelengkap E2)", "",
           "Kondisi utama E2 memakai SNR total 10 dB. Sebagai pelengkap, rekaman Discord yang sama juga dicampur "
           "noise campuran yang sama pada SNR total 20 dB (lebih pelan) dan 5 dB (lebih keras). Cukup dibahas singkat.",
           "", "![Sensitivitas SNR](grafik/sensitivitas_snr.png)", ""]
    rows = []
    for f, lab in SENSITIVITAS:
        s_, sp = summ[f], spk[f]
        m = fe["kata_kasar"][f]
        rows.append([lab, pct(s_["wer_korpus"]), f"{s_['S']}/{s_['D']}/{s_['I']}"]
                    + [pct(p["wer"], 1) for p in sp]
                    + [koma(s_["realtime"]["latency_final"]["median"]), koma(s_["realtime"]["rtf"], 3),
                       f"{m['benar']}/{m['jumlah_kasus']}"])
    names = [p["pembicara"] for p in spk[SENSITIVITAS[0][0]]]
    md += md_table(["Kondisi", "WER", "S/D/I"] + [f"WER {n}" for n in names]
                   + ["Latency final median (s)", "RTF", "Filter kata kasar benar"], rows)
    md += ["", "SNR lokal per giliran pada ketiga tingkat (SNR rata-rata file sama, tetapi tiap pembicara "
           "punya level suara berbeda):", "", "![WER vs SNR lokal](grafik/wer_vs_snr_lokal.png)", ""]
    md += md_table(["Giliran", "Pembicara", "SNR lokal @20 dB", "@10 dB", "@5 dB"],
                   [[r["giliran"], r["pembicara"], koma(r["snr_lokal_20db"], 1), koma(r["snr_lokal_10db"], 1),
                     koma(r["snr_lokal_5db"], 1)] for r in levels])

    # 11. jenis noise pada SNR yang sama
    md += ["", "## 11. Pengaruh jenis noise (SNR total sama, 10 dB)", "",
           "Audio Discord sama persis; yang berbeda hanya isi noise-nya. Ketikan saja = versi awal E2; "
           "campuran = ketikan + suasana ramai + percakapan pelan (E2 utama).", ""]
    rows = []
    for f, lab in JENIS_NOISE:
        s_ = summ[f]
        rows.append([lab, pct(s_["wer_korpus"]), s_["S"], s_["D"], s_["I"]] + [pct(p["wer"], 1) for p in spk[f]]
                    + [koma(s_["realtime"]["latency_final"]["median"])])
    names = [p["pembicara"] for p in spk[JENIS_NOISE[0][0]]]
    md += md_table(["Kondisi", "WER", "S", "D", "I"] + [f"WER {n}" for n in names]
                   + ["Latency final median (s)"], rows)

    # 12. anti-halusinasi: teks di luar ucapan asli + ablation
    from app.asr_engine import load_hallucinations
    phrases, prefixes = load_hallucinations()
    luar = {f: teks_di_luar_ucapan(f, mask, phrases, prefixes) for f in SEMUA if f != "baseline_giliran"}
    write_csv(OUT / "teks_di_luar_ucapan.csv", [{"kondisi": LABEL[f], "folder": f, **v} for f, v in luar.items()])
    md += ["", "## 12. Teks di luar ucapan asli dan ablation anti-halusinasi", "",
           "Kata di luar ucapan = kata final yang waktunya tidak menyentuh bagian bicara rekaman Discord ASLI "
           f"(Silero VAD pada file tanpa noise, dilebarkan {koma(MARGIN_UCAPAN_S, 1)} s). Kata ini pasti bukan "
           "ucapan peserta rapat: bisa halusinasi Whisper atau ucapan percakapan latar yang ikut tertangkap. "
           "Frasa halusinasi = baris transkrip yang memuat frasa di `data/wordlists/halusinasi.txt`. "
           "Daftar lengkap: `results/analisis/teks_di_luar_ucapan.csv`.", ""]
    rows = []
    for f, lab in [("e1_discord", "E1 Discord")] + SENSITIVITAS[1:] + [("e2_discord_snr10", "Ketikan saja 10 dB")]:
        v = luar[f]
        rows.append([lab, v["kata_final"], v["kata_di_luar_ucapan"], koma(v["kata_di_luar_per_menit"]),
                     v["ucapan_frasa_halusinasi"]])
    md += md_table(["Kondisi", "Kata final", "Kata di luar ucapan", "Per menit", "Ucapan berisi frasa halusinasi"], rows)
    md += ["", "Ablation: E2 utama (campuran 10 dB) dijalankan dua kali, keempat lapis anti-halusinasi "
           "dimatikan (`run_eval.py --tanpa-anti-halusinasi`, perilaku kode sebelum perbaikan) dan dinyalakan.", ""]
    rows = []
    for f, lab in ABLATION:
        s_, v = summ[f], luar[f]
        d = s_.get("dibuang_anti_halusinasi", {})
        rows.append([lab, pct(s_["wer_korpus"]), s_["S"], s_["D"], s_["I"], v["kata_di_luar_ucapan"],
                     koma(v["kata_di_luar_per_menit"]), v["ucapan_frasa_halusinasi"],
                     d.get("ucapan_terlalu_pendek", 0), d.get("segmen_tanpa_ucapan", 0),
                     d.get("segmen_frasa_halusinasi", 0), d.get("segmen_berulang", 0),
                     koma(s_["realtime"]["latency_final"]["median"])])
    md += md_table(["Run", "WER", "S", "D", "I", "Kata di luar ucapan", "Per menit", "Frasa halusinasi",
                    "Dibuang: ucapan < 0,3 s", "Dibuang: no_speech", "Dibuang: frasa", "Dibuang: berulang",
                    "Latency final median (s)"], rows)
    md += ["", "Contoh kata di luar ucapan:", ""]
    md += md_table(["Run", "Contoh (maks. 25 kata pertama)", "Contoh frasa halusinasi"],
                   [[lab, luar[f]["contoh_di_luar"] or "-", luar[f]["contoh_frasa_halusinasi"] or "-"]
                    for f, lab in ABLATION])

    # Ablation pada audio bersih: baseline dengan lapis anti-halusinasi mati vs aktif
    if all((RESULTS / f / "ringkasan.json").is_file() for f, _ in ABLATION_BASELINE):
        md += ["", "Ablation pada audio bersih: baseline (6 file giliran) dijalankan dengan keempat lapis "
               "anti-halusinasi dimatikan dan dinyalakan. Frasa halusinasi = ucapan final yang memuat frasa "
               "di `halusinasi.txt`.", ""]
        rows = []
        for f, lab in ABLATION_BASELINE:
            s_ = json.loads((RESULTS / f / "ringkasan.json").read_text(encoding="utf-8"))
            d = s_.get("dibuang_anti_halusinasi", {})
            sp = {p["pembicara"]: p for p in per_pembicara(per_giliran(RESULTS / f))}
            halu = ucapan_frasa_halusinasi(f, phrases, prefixes)
            rows.append([lab, pct(s_["wer_korpus"]), s_["S"], s_["D"], s_["I"],
                         pct(sp["Warren"]["wer"]) if "Warren" in sp else "-", len(halu),
                         " / ".join(halu[:6]) or "-", d.get("ucapan_terlalu_pendek", 0),
                         d.get("segmen_tanpa_ucapan", 0), d.get("segmen_frasa_halusinasi", 0),
                         koma(s_["realtime"]["latency_final"]["median"])])
        md += md_table(["Run", "WER", "S", "D", "I", "WER Warren", "Ucapan berisi frasa halusinasi", "Contoh",
                        "Dibuang: ucapan < 0,3 s", "Dibuang: no_speech", "Dibuang: frasa",
                        "Latency final median (s)"], rows)
    else:
        md += ["", "Ablation pada audio bersih (baseline tanpa anti-halusinasi): BELUM DIJALANKAN."]

    (OUT / "analisis_hasil.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"Selesai -> {OUT}")


if __name__ == "__main__":
    main()
