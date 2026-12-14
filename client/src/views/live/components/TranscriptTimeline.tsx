import { ArrowDown, Mic } from 'lucide-react';

import { useFollowLatest } from '@/hooks';

import type { Utterance, ViewMode } from '@/types';

import UtteranceRow from './UtteranceRow';

interface TranscriptTimelineProps {
  utterances: Utterance[];
  view: ViewMode;
  isListening: boolean;
}

export default function TranscriptTimeline({ utterances, view, isListening }: TranscriptTimelineProps) {
  // Layar mengikuti teks terbaru; berhenti kalau pengguna scroll ke atas sendiri
  const { endRef, following, resume } = useFollowLatest(utterances);

  if (utterances.length === 0) {
    return (
      <div className="mx-auto mt-14 flex max-w-3xl flex-col items-center rounded-2xl border border-dashed border-line py-16 text-center">
        <div className="flex size-11 items-center justify-center rounded-full bg-surface shadow-sm">
          <Mic className="size-5 text-muted" />
        </div>
        <p className="mt-4 text-sm font-medium">
          {isListening ? 'Mendengarkan... mulailah bicara' : 'Belum ada transkrip'}
        </p>
        <p className="mt-1 max-w-sm text-[13px] text-muted">
          {isListening
            ? 'Teks abu-abu muncul saat kamu bicara, lalu menjadi hitam setelah final.'
            : 'Tekan tombol rekam di bawah untuk mulai.'}
        </p>
      </div>
    );
  }

  return (
    <section className="mx-auto mt-12 max-w-3xl">
      <ol>
        {utterances.map((u) => (
          <UtteranceRow key={u.key} utterance={u} view={view} />
        ))}
      </ol>
      <div ref={endRef} />
      {/* Ruang kosong di bawah supaya baris terbaru bisa digeser sampai ke tengah layar,
          tidak menempel di dasar halaman di belakang dock */}
      <div className="h-[30vh]" aria-hidden />

      {!following && (
        <div className="fixed inset-x-0 bottom-28 z-30 flex justify-center px-4">
          <button
            type="button"
            onClick={resume}
            className="inline-flex cursor-pointer items-center gap-1.5 rounded-full border border-line bg-surface/95 px-3.5 py-1.5 text-[13px] font-medium shadow-dock backdrop-blur transition-colors hover:bg-subtle"
          >
            <ArrowDown className="size-3.5" />
            {isListening ? 'Ikuti teks terbaru' : 'Ke akhir transkrip'}
          </button>
        </div>
      )}
    </section>
  );
}
