import { Mic } from 'lucide-react';
import { useEffect, useRef } from 'react';

import type { Utterance, ViewMode } from '@/types';

import UtteranceRow from './UtteranceRow';

interface TranscriptTimelineProps {
  utterances: Utterance[];
  view: ViewMode;
  isListening: boolean;
}

export default function TranscriptTimeline({ utterances, view, isListening }: TranscriptTimelineProps) {
  const endRef = useRef<HTMLDivElement>(null);

  // Ikuti teks terbaru, tapi hanya kalau pengguna sedang berada di dekat bagian bawah
  // (kalau sedang membaca bagian atas, jangan ditarik paksa ke bawah).
  useEffect(() => {
    const nearBottom = window.innerHeight + window.scrollY >= document.body.scrollHeight - 240;
    if (nearBottom) endRef.current?.scrollIntoView({ block: 'end' });
  }, [utterances]);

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
            : 'Pilih sumber audio di atas, lalu tekan tombol rekam di bawah.'}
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
    </section>
  );
}
