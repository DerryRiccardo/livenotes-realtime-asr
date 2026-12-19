"""
Membuat kondisi E2 campuran: rekaman Discord (full_discord.mp3) + tiga noise sekaligus:
  1. ketikan keyboard (noise_voice.m4a),
  2. suasana ramai dari jauh (noise_environment.m4a),
  3. percakapan orang di dekat kita (noise_vad.m4a), dibuat pelan.

Kenapa ada skrip terpisah dari make_condition_noise.py?
- E2 lama (ketikan saja) tetap bisa dibuat ulang persis sama, jadi hasil lamanya tetap
  bisa dipakai sebagai pembanding.
- Fungsi-fungsi dasarnya (perpanjang noise, masker VAD, simpan WAV) dipakai ulang dari
  skrip lama supaya metodenya identik.

Komposisi untuk SNR total target T:
- Percakapan diberi SNR = T + 8 dB (misalnya 18 dB untuk T = 10 dB). Level ini dipilih dari
  pengukuran Silero VAD di jeda antar kalimat: pada 20 dB ke atas percakapan hampir tidak
  memicu VAD (sama dengan tanpa percakapan), pada 15 dB VAD terpicu ~24 s dari 113 s jeda.
  Pada 18 dB percakapan hanya SESEKALI tertangkap (~7,6 s), mewakili teman ngobrol agak jauh.
- Sisa daya noise dibagi sama besar ke ketikan dan suasana ramai, sehingga jumlah daya
  ketiga noise tepat sama dengan daya noise untuk SNR total T.
  (Daya noise yang tidak berkorelasi saling menjumlah.)
- Daya ucapan dihitung hanya dari jendela Silero VAD "ada orang bicara".
- Noise dicampur ke SELURUH file (termasuk jeda antar kalimat), sama seperti E2 lama.
- Setiap noise punya seed sendiri (tetap), jadi hasilnya selalu sama setiap dijalankan.

Pemakaian:
    python eval/make_condition_noise_campuran.py
"""

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "eval"))

from app.audio_utils import SR, load_audio  # noqa: E402
from make_condition_noise import (  # noqa: E402
    CROSSFADE_S, MANIFEST_E1, PEAK_MAX, SNRS_DB, SPEECH, VAD_THRESHOLD,
    extend_noise, power, save_wav, speech_mask,
)

NOISE_DIR = ROOT / "data" / "noise"
OUT_DIR = ROOT / "data" / "kondisi" / "e2_campuran"

# nama -> (file, seed). Seed ketikan sama dengan E2 lama -> potongan ketikan identik.
NOISES = {
    "ketikan": (NOISE_DIR / "noise_voice.m4a", 2026),
    "ramai": (NOISE_DIR / "noise_environment.m4a", 2027),
    "percakapan": (NOISE_DIR / "noise_vad.m4a", 2028),
}
PERCAKAPAN_DI_ATAS_TOTAL_DB = 8  # SNR percakapan = SNR total + 8 dB (18 dB untuk E2 utama 10 dB)


def db(x: float) -> float:
    return float(10 * np.log10(x))


def gain_for(p_speech: float, p_noise: float, snr_db: float) -> float:
    """Faktor pengali supaya noise berdaya p_noise punya SNR = snr_db terhadap ucapan."""
    return float(np.sqrt(p_speech / (p_noise * 10 ** (snr_db / 10))))


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    speech = load_audio(SPEECH)  # 16 kHz mono
    print(f"Ucapan {len(speech) / SR:.1f} s")

    # 1. perpanjang / potong setiap noise sampai sepanjang rekaman Discord
    long, info = {}, {}
    for name, (path, seed) in NOISES.items():
        raw = load_audio(path)
        long[name], offset = extend_noise(raw, len(speech), np.random.default_rng(seed))
        info[name] = {"file": str(path.relative_to(ROOT)), "seed": seed,
                      "durasi_asli_s": round(len(raw) / SR, 2), "offset_awal_s": round(offset / SR, 3)}
        print(f"{name:<10} asli {len(raw) / SR:6.1f} s, offset awal {offset / SR:6.2f} s")

    # 2. daya ucapan dari bagian bicara saja; daya noise dari seluruh noise panjang
    mask = speech_mask(speech)
    p_speech = power(speech[mask])
    p_noise = {name: power(x) for name, x in long.items()}
    print(f"Bagian bicara {mask.mean():.1%}; daya ucapan {db(p_speech):.1f} dBFS; "
          + ", ".join(f"{n} {db(p):.1f} dBFS" for n, p in p_noise.items()))

    item_e1 = json.loads(MANIFEST_E1.read_text(encoding="utf-8"))[0]
    kondisi = []
    for snr in SNRS_DB:
        # 3. bagi daya noise: percakapan dulu, sisanya rata ke ketikan & ramai
        target_noise_power = p_speech / 10 ** (snr / 10)          # daya noise total yang diinginkan
        snr_percakapan = snr + PERCAKAPAN_DI_ATAS_TOTAL_DB
        p_percakapan = p_speech / 10 ** (snr_percakapan / 10)
        snr_sisa = db(p_speech / ((target_noise_power - p_percakapan) / 2))  # untuk ketikan & ramai
        snr_komp = {"ketikan": snr_sisa, "ramai": snr_sisa, "percakapan": snr_percakapan}
        gains = {n: gain_for(p_speech, p_noise[n], snr_komp[n]) for n in long}

        noise_total = sum(gains[n] * long[n] for n in long)
        mix = speech + noise_total

        # 4. cegah clipping: kecilkan SELURUH campuran (SNR tidak berubah)
        peak = float(np.max(np.abs(mix)))
        scale = min(1.0, PEAK_MAX / peak)
        mix = mix * scale

        # cek ulang SNR dari komponen yang benar-benar dicampur
        ps = power(scale * speech[mask])
        terukur = {n: round(db(ps / power(scale * gains[n] * long[n])), 2) for n in long}
        snr_total = db(ps / power(scale * noise_total))

        wav = OUT_DIR / f"discord_campuran_snr{snr}.wav"
        save_wav(wav, mix)
        save_wav(OUT_DIR / f"noise_campuran_snr{snr}.wav", scale * noise_total)  # noisenya saja
        item = {**item_e1, "id": f"full_discord_campuran_snr{snr}", "audio": wav.name}
        (OUT_DIR / f"manifest_snr{snr}.json").write_text(
            json.dumps([item], ensure_ascii=False, indent=1), encoding="utf-8")

        kondisi.append({
            "snr_target_db": snr, "snr_terukur_total_db": round(snr_total, 2),
            "snr_terukur_per_noise_db": terukur,
            "gain_per_noise": {n: round(g, 4) for n, g in gains.items()},
            "skala_anti_clipping": round(scale, 4), "puncak_sebelum_skala": round(peak, 4),
            "file": wav.name,
        })
        print(f"SNR {snr:>2} dB: " + ", ".join(f"{n} {v:.2f}" for n, v in terukur.items())
              + f" | total {snr_total:.2f} dB, anti-clip {scale:.3f} -> {wav.relative_to(ROOT)}")

    ringkasan = {
        "ucapan": str(SPEECH.relative_to(ROOT)), "noise": info, "crossfade_s": CROSSFADE_S,
        "durasi_ucapan_s": round(len(speech) / SR, 2),
        "percakapan_di_atas_total_db": PERCAKAPAN_DI_ATAS_TOTAL_DB,
        "metode": ("Tiga noise (ketikan, suasana ramai, percakapan) masing-masing disambung berulang "
                   "dengan crossfade equal-power dari offset acak (seed tetap). Percakapan diberi "
                   f"SNR = target + {PERCAKAPAN_DI_ATAS_TOTAL_DB} dB (dipilih dari pengukuran VAD di "
                   "jeda supaya hanya sesekali tertangkap); sisa daya noise dibagi sama ke ketikan "
                   "dan suasana ramai sehingga SNR total = target. Daya ucapan = rata-rata kuadrat "
                   f"sampel di jendela Silero VAD dengan peluang bicara >= {VAD_THRESHOLD}; daya "
                   "noise = seluruh noise panjang. Noise dicampur ke seluruh file."),
        "proporsi_bicara": round(float(mask.mean()), 4),
        "daya_ucapan_dbfs": round(db(p_speech), 2),
        "daya_noise_dbfs": {n: round(db(p), 2) for n, p in p_noise.items()},
        "sample_rate": SR, "kondisi": kondisi,
    }
    (OUT_DIR / "ringkasan.json").write_text(json.dumps(ringkasan, indent=2, ensure_ascii=False),
                                            encoding="utf-8")
    print(f"Ringkasan -> {(OUT_DIR / 'ringkasan.json').relative_to(ROOT)}")


if __name__ == "__main__":
    main()
