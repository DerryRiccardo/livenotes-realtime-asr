"""
Membuat kondisi E2: rekaman Discord (full_discord.mp3) + noise ketikan keyboard pada SNR tertentu.

Langkah (semua reproducible karena seed tetap):
1. Noise ~61 detik DIPERPANJANG sampai sepanjang rekaman Discord (~275 detik):
   potongan noise disambung berulang dengan crossfade 0,5 detik di setiap sambungan,
   dimulai dari offset acak (seed tetap). Hasilnya disimpan supaya bisa didengar.
2. Level ucapan dihitung HANYA dari bagian yang ada orang bicara (jendela yang menurut
   Silero VAD berpeluang bicara >= 0,5). Kalau seluruh file dipakai, jeda hening ikut
   dirata-rata sehingga level ucapan terlihat lebih kecil dan SNR sebenarnya jadi lebih buruk
   dari yang tertulis. Level noise dihitung dari seluruh noise panjang.
3. Noise diskalakan supaya SNR = 20 / 10 / 5 dB, dicampur, lalu dijaga agar tidak clipping
   (kalau puncak > 0,99, SELURUH campuran dikecilkan; ucapan dan noise dikecilkan bersama
   sehingga SNR tidak berubah).
4. Hasil: WAV 16 kHz mono + manifest per SNR + ringkasan.json (seed, metode, SNR, skala).

Rumus SNR (dB) = 10 * log10(daya_ucapan / daya_noise), daya = rata-rata kuadrat sampel.
Jadi faktor pengali noise = sqrt(daya_ucapan / (daya_noise * 10^(SNR/10))).

Pemakaian:
    python eval/make_condition_noise.py
    python eval/run_eval.py --manifest data/kondisi/e2_discord/manifest_snr20.json --name e2_discord_snr20
"""

import json
import sys
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.audio_utils import SR, load_audio  # noqa: E402
from app.vad import WINDOW, StreamingVAD  # noqa: E402

SPEECH = ROOT / "data" / "test_data" / "full_discord.mp3"
MANIFEST_E1 = ROOT / "data" / "test_data" / "manifest_discord.json"
NOISE = ROOT / "data" / "noise" / "noise_voice.m4a"
OUT_DIR = ROOT / "data" / "kondisi" / "e2_discord"

SEED = 2026          # seed tetap -> offset noise selalu sama setiap kali skrip dijalankan
CROSSFADE_S = 0.5    # panjang crossfade di setiap sambungan noise
SNRS_DB = [20, 10, 5]
VAD_THRESHOLD = 0.5  # sama dengan ambang "mulai bicara" di pipeline streaming
PEAK_MAX = 0.99      # batas puncak supaya tidak clipping


def power(x: np.ndarray) -> float:
    """Daya rata-rata = rata-rata kuadrat sampel."""
    return float(np.mean(x.astype(np.float64) ** 2))


def extend_noise(noise: np.ndarray, target_len: int, rng: np.random.Generator) -> tuple[np.ndarray, int]:
    """Sambung noise berulang sampai target_len sampel, dengan crossfade di setiap sambungan.

    Crossfade memakai kurva equal-power (sin/cos): untuk dua noise yang tidak berkorelasi,
    jumlah dayanya tetap konstan selama crossfade, jadi tidak ada bagian yang tiba-tiba lebih
    pelan/keras dan tidak ada bunyi "klik" di sambungan.
    """
    xf = int(CROSSFADE_S * SR)
    t = np.linspace(0, np.pi / 2, xf, dtype=np.float32)
    fade_in, fade_out = np.sin(t), np.cos(t)

    # offset awal acak; dibatasi supaya potongan pertama tetap lebih panjang dari crossfade
    offset = int(rng.integers(0, len(noise) - 2 * xf))
    out = noise[offset:].copy()
    while len(out) < target_len:
        nxt = noise.copy()  # potongan berikutnya: noise utuh dari awal
        out[-xf:] = out[-xf:] * fade_out + nxt[:xf] * fade_in
        out = np.concatenate([out, nxt[xf:]])
    return out[:target_len], offset


def speech_mask(x: np.ndarray) -> np.ndarray:
    """True untuk setiap sampel yang berada di jendela VAD 'ada orang bicara'."""
    n = len(x) // WINDOW * WINDOW
    probs = StreamingVAD()(x[:n])
    mask = np.repeat(probs >= VAD_THRESHOLD, WINDOW)
    return np.concatenate([mask, np.zeros(len(x) - n, dtype=bool)])


def save_wav(path: Path, x: np.ndarray):
    """Simpan float32 [-1, 1] sebagai WAV 16-bit mono 16 kHz (modul wave bawaan Python)."""
    pcm = np.clip(np.round(x * 32767), -32768, 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)

    speech = load_audio(SPEECH)  # 16 kHz mono
    noise = load_audio(NOISE)
    print(f"Ucapan {len(speech) / SR:.1f} s, noise asli {len(noise) / SR:.1f} s")

    # 1. perpanjang noise
    noise_long, offset = extend_noise(noise, len(speech), rng)
    noise_path = ROOT / "data" / "noise" / f"noise_panjang_{round(len(speech) / SR)}s.wav"
    save_wav(noise_path, noise_long)
    print(f"Noise panjang -> {noise_path.relative_to(ROOT)} (offset awal {offset / SR:.2f} s)")

    # 2. level ucapan hanya dari bagian bicara
    mask = speech_mask(speech)
    p_speech = power(speech[mask])
    p_noise = power(noise_long)
    print(f"Bagian bicara: {mask.mean():.1%} dari rekaman; "
          f"daya ucapan {10 * np.log10(p_speech):.1f} dBFS, daya noise {10 * np.log10(p_noise):.1f} dBFS")

    item_e1 = json.loads(MANIFEST_E1.read_text(encoding="utf-8"))[0]
    kondisi = []
    for snr in SNRS_DB:
        # 3. skala noise untuk SNR target, campur, cegah clipping
        gain = np.sqrt(p_speech / (p_noise * 10 ** (snr / 10)))
        mix = speech + gain * noise_long
        peak = float(np.max(np.abs(mix)))
        scale = min(1.0, PEAK_MAX / peak)
        mix = mix * scale
        # cek ulang SNR dari komponen yang benar-benar dicampur (harus sama dengan target)
        snr_cek = 10 * np.log10(power(scale * speech[mask]) / power(scale * gain * noise_long))

        wav = OUT_DIR / f"discord_snr{snr}.wav"
        save_wav(wav, mix)
        # manifest: referensi sama persis dengan E1, hanya audionya yang berbeda
        item = {**item_e1, "id": f"full_discord_snr{snr}", "audio": wav.name}
        (OUT_DIR / f"manifest_snr{snr}.json").write_text(
            json.dumps([item], ensure_ascii=False, indent=1), encoding="utf-8")
        kondisi.append({"snr_target_db": snr, "snr_terukur_db": round(float(snr_cek), 2),
                        "gain_noise": round(float(gain), 4), "skala_anti_clipping": round(scale, 4),
                        "puncak_sebelum_skala": round(peak, 4), "file": wav.name})
        print(f"SNR {snr:>2} dB: gain noise {gain:.3f}, skala anti-clipping {scale:.3f}, "
              f"SNR terukur {snr_cek:.2f} dB -> {wav.relative_to(ROOT)}")

    ringkasan = {
        "ucapan": str(SPEECH.relative_to(ROOT)), "noise": str(NOISE.relative_to(ROOT)),
        "noise_panjang": str(noise_path.relative_to(ROOT)),
        "seed": SEED, "offset_awal_noise_s": round(offset / SR, 3), "crossfade_s": CROSSFADE_S,
        "durasi_ucapan_s": round(len(speech) / SR, 2), "durasi_noise_asli_s": round(len(noise) / SR, 2),
        "metode": ("Noise disambung berulang dengan crossfade equal-power, mulai dari offset acak "
                   "(seed tetap). Daya ucapan = rata-rata kuadrat sampel di jendela Silero VAD "
                   f"dengan peluang bicara >= {VAD_THRESHOLD}; daya noise = seluruh noise panjang. "
                   "SNR adalah rata-rata seluruh file; noise ketikan bergelombang, jadi di bagian "
                   "ketikan ramai gangguannya lebih berat."),
        "proporsi_bicara": round(float(mask.mean()), 4),
        "daya_ucapan_dbfs": round(10 * np.log10(p_speech), 2),
        "daya_noise_dbfs": round(10 * np.log10(p_noise), 2),
        "sample_rate": SR, "kondisi": kondisi,
    }
    (OUT_DIR / "ringkasan.json").write_text(json.dumps(ringkasan, indent=2, ensure_ascii=False),
                                            encoding="utf-8")
    print(f"Ringkasan -> {(OUT_DIR / 'ringkasan.json').relative_to(ROOT)}")


if __name__ == "__main__":
    main()
