import { ArrowDown, Loader2, Mic } from 'lucide-react';

import { Button } from '@/components';

import { useFollowLatest } from '@/hooks';

import type { Utterance, ViewMode } from '@/types';

import UtteranceRow from './UtteranceRow';

interface TranscriptTimelineProps {
  utterances: Utterance[];
  view: ViewMode;
  isListening: boolean;
  onStart: () => void; // tombol rekam di layar kosong (sama dengan tombol di dock)
  canStart: boolean;
  startHint: string; // teks saat tombol belum bisa dipakai, mis. "Memuat model"
}

export default function TranscriptTimeline({ utterances, view, isListening, onStart, canStart, startHint }: TranscriptTimelineProps) {
  // Layar mengikuti teks terbaru; berhenti kalau pengguna scroll ke atas sendiri
  const { endRef, following, resume } = useFollowLatest(utterances);

  if (utterances.length === 0) {
    return (
      <div className="mx-auto mt-14 flex max-w-3xl flex-col items-center rounded-2xl border border-dashed border-line bg-surface/40 py-14 text-center">
        {isListening ? (
          <>
            <span className="relative flex size-14 items-center justify-center">
              <span className="absolute inset-0 animate-ping rounded-full bg-rec/20" />
              <span className="relative flex size-14 items-center justify-center rounded-full bg-rec text-white">
                <Mic className="size-6" />
              </span>
            </span>
            <p className="mt-5 text-sm font-medium">Mendengarkan... mulailah bicara</p>
            <p className="mt-1 max-w-sm text-[13px] text-muted">
              Teks abu-abu muncul saat kamu bicara, lalu menjadi hitam setelah final.
            </p>
          </>
        ) : (
          <>
            <Button
              size="round"
              variant="primary"
              className="size-16"
              onClick={onStart}
              disabled={!canStart}
              aria-label="Mulai rekam"
            >
              {canStart ? <Mic className="size-6" /> : <Loader2 className="size-6 animate-spin" />}
            </Button>
            <p className="mt-5 text-sm font-medium">{canStart ? 'Mulai rekam' : startHint}</p>
            <p className="mt-1 max-w-sm text-[13px] text-muted">
              {canStart
                ? 'Klik tombol di atas, lalu bicara seperti biasa. Teks muncul dalam hitungan detik.'
                : 'Tunggu sebentar, tombol aktif setelah model siap.'}
            </p>
          </>
        )}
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
