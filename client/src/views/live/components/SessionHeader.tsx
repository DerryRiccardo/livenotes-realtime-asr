import { AudioLines, Settings2 } from 'lucide-react';
import type { ReactNode } from 'react';
import { Link } from 'react-router-dom';

import { formatDateTime } from '@/lib/formatters';
import type { AppSettings, StatusData } from '@/types';

import { SPEAKER_STYLE } from '../LivePage.constants';

interface SessionHeaderProps {
  status: StatusData | null;
  startedAt: string | null;
  isIdle: boolean;
  audio: AppSettings['audio'] | undefined;
}

/** Judul catatan + sumber audio. Saat idle ditampilkan perangkat dari Pengaturan;
 *  saat merekam ditampilkan perangkat yang benar-benar dibuka server. */
export default function SessionHeader({ status, startedAt, isIdle, audio }: SessionHeaderProps) {
  const active = status?.sumber ?? [];
  const showActive = !isIdle && active.length > 0;
  const activeName = (label: string) => active.find((s) => s.label === label)?.nama;

  const mic = showActive ? activeName('Saya') : (audio?.mikrofon ?? 'Mikrofon default Windows');
  const peserta = showActive
    ? (activeName('Peserta lain') ?? 'Tidak direkam (mikrofon saja)')
    : !audio || audio.pakai_loopback
      ? (audio?.loopback ?? 'Output default Windows')
      : 'Mati, hanya mikrofon';

  return (
    <section className="mx-auto max-w-3xl">
      <span className="inline-flex items-center gap-1.5 rounded-full border border-line bg-surface/80 px-3 py-1 text-[11px] font-medium tracking-[0.08em] text-muted uppercase shadow-sm">
        <AudioLines className="size-3.5" />
        Transkripsi real-time · berjalan lokal
      </span>
      {startedAt ? (
        <>
          <h1 className="mt-5 font-serif text-[40px] leading-[1.1] font-semibold tracking-tight sm:text-5xl">
            Catatan Diskusi
          </h1>
          <p className="mt-3 text-[15px] text-muted">Dimulai {formatDateTime(startedAt)}</p>
        </>
      ) : (
        <>
          <h1 className="mt-5 max-w-2xl font-serif text-[40px] leading-[1.1] font-semibold tracking-tight sm:text-5xl">
            Kamu fokus diskusi, <span className="text-muted">LiveNotes yang mencatat.</span>
          </h1>
          <p className="mt-4 max-w-xl text-[15px] leading-relaxed text-muted">
            Suaramu dan suara teman di panggilan langsung jadi teks, lengkap dengan siapa yang bicara.
            Filler dibuang, kata kasar disensor, dan semuanya diproses di laptopmu sendiri.
          </p>
        </>
      )}

      <dl className="mt-8 grid gap-3 text-sm">
        <MetaRow speaker="Saya">{mic}</MetaRow>
        <MetaRow speaker="Peserta lain">{peserta}</MetaRow>
      </dl>
      {isIdle && (
        <Link
          to="/pengaturan"
          className="mt-3 inline-flex items-center gap-1.5 text-[13px] text-muted transition-colors hover:text-ink"
        >
          <Settings2 className="size-3.5" />
          Ganti perangkat di Pengaturan
        </Link>
      )}
    </section>
  );
}

function MetaRow({ speaker, children }: { speaker: 'Saya' | 'Peserta lain'; children: ReactNode }) {
  const style = SPEAKER_STYLE[speaker];
  return (
    <div className="grid grid-cols-1 items-center gap-1 sm:grid-cols-[210px_1fr] sm:gap-4">
      <dt className="flex items-center gap-2 font-medium whitespace-nowrap">
        <span className={`size-3 rounded-full ${style.dot}`} />
        {speaker}
        <span className="text-xs font-normal text-faint">{style.source}</span>
      </dt>
      <dd className="min-w-0 truncate text-ink">{children}</dd>
    </div>
  );
}
