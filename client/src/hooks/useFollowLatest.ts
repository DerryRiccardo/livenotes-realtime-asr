import { useCallback, useEffect, useRef, useState } from 'react';

/**
 * Layar ikut bergerak mengikuti teks terbaru, seperti teleprompter.
 *
 * - Mode "ikuti" (default): setiap ada update, halaman di-scroll supaya ujung transkrip
 *   berada sedikit di bawah tengah layar (FOLLOW_AT), jadi 2-3 baris terakhir selalu
 *   terlihat dan tidak tertutup dock di bawah.
 * - Begitu halaman bergerak ke ATAS, mode ikuti berhenti, supaya pengguna bisa membaca
 *   bagian lama tanpa ditarik balik.
 * - Mode ikuti aktif lagi kalau pengguna menggulir ke bawah sampai ujung transkrip terlihat,
 *   atau menekan tombol "Ikuti teks terbaru".
 *
 * Cara membedakan scroll otomatis dan scroll pengguna: scroll otomatis kita HANYA pernah
 * bergerak ke bawah. Jadi setiap gerakan ke atas pasti dari pengguna, apa pun caranya
 * (roda mouse, scrollbar, keyboard, sentuhan).
 */
const FOLLOW_AT = 0.6; // ujung teks diletakkan di 60% tinggi layar
const NEAR_END = 40; // px; toleransi "ujung transkrip sudah terlihat"

export function useFollowLatest(items: unknown[]) {
  const endRef = useRef<HTMLDivElement>(null);
  const [following, setFollowing] = useState(true);

  const scrollToEnd = useCallback((smooth: boolean) => {
    const end = endRef.current;
    if (!end) return;
    const target = end.getBoundingClientRect().top + window.scrollY - window.innerHeight * FOLLOW_AT;
    // hanya ke bawah (lihat penjelasan di atas)
    if (target > window.scrollY) window.scrollTo({ top: target, behavior: smooth ? 'smooth' : 'auto' });
  }, []);

  useEffect(() => {
    let lastY = window.scrollY;
    const onScroll = () => {
      const y = window.scrollY;
      const end = endRef.current;
      if (y < lastY - 2) {
        setFollowing(false); // bergerak ke atas = pengguna
      } else if (y > lastY && end && end.getBoundingClientRect().top <= window.innerHeight * FOLLOW_AT + NEAR_END) {
        setFollowing(true); // pengguna kembali ke ujung transkrip
      }
      lastY = y;
    };
    window.addEventListener('scroll', onScroll, { passive: true });
    return () => window.removeEventListener('scroll', onScroll);
  }, []);

  // Sesi baru (transkrip dikosongkan) -> mulai lagi dalam mode ikuti
  const empty = items.length === 0;
  useEffect(() => {
    if (empty) setFollowing(true);
  }, [empty]);

  // Ada teks baru dan sedang mengikuti -> geser halus ke ujung
  useEffect(() => {
    if (following) scrollToEnd(true);
  }, [items, following, scrollToEnd]);

  const resume = () => {
    setFollowing(true);
    scrollToEnd(true);
  };

  return { endRef, following, resume };
}
