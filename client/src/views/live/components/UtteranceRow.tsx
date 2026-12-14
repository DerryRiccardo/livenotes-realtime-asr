import { memo } from 'react';

import { formatClock } from '@/lib/formatters';
import { cn } from '@/lib/utils';
import type { Utterance, ViewMode } from '@/types';

import { SPEAKER_STYLE } from '../LivePage.constants';

interface UtteranceRowProps {
  utterance: Utterance;
  view: ViewMode;
}

/**
 * Satu ucapan di timeline: pembicara di kiri, garis vertikal, lalu waktu mulai, teks, dan
 * waktu selesai + latency. Teks hitam = final; abu-abu miring = partial (masih bisa berubah).
 * memo: baris yang tidak berubah tidak digambar ulang saat ucapan lain diperbarui.
 */
function UtteranceRow({ utterance: u, view }: UtteranceRowProps) {
  const final = view === 'terfilter' ? u.final_terfilter : u.final_mentah;
  if (u.selesai && !final) return null; // isinya hanya filler yang dibuang filter

  const style = SPEAKER_STYLE[u.sumber];
  const avgLatency = u.latencies.length
    ? u.latencies.reduce((a, b) => a + b, 0) / u.latencies.length
    : null;

  return (
    <li className="grid grid-cols-[150px_1fr] gap-4 sm:grid-cols-[170px_1fr]">
      <div className="flex items-start gap-2 pt-6 text-sm font-medium">
        <span className={cn('mt-0.5 size-4 shrink-0 rounded-full', style.dot)} />
        <span className={style.text}>{u.sumber}</span>
      </div>
      <div className="border-l border-line py-3 pl-5">
        <p className="font-mono text-[11px] text-faint">{formatClock(u.mulai_s)}</p>
        <p className="mt-1.5 text-[15px] leading-relaxed">
          <span className="text-ink">{final}</span>
          {u.partial && (
            <span className="text-faint italic transition-colors">
              {final ? ' ' : ''}
              {u.partial}
            </span>
          )}
          {!u.selesai && <span className="ml-1 inline-block h-4 w-px animate-pulse-dot bg-faint align-middle" />}
        </p>
        <p className="mt-1.5 font-mono text-[11px] text-faint">
          {u.selesai && u.akhir_s != null ? formatClock(u.akhir_s) : ' '}
          {u.selesai && avgLatency != null && (
            <span className="ml-3">latency {avgLatency.toFixed(2)} s</span>
          )}
        </p>
      </div>
    </li>
  );
}

export default memo(UtteranceRow);
