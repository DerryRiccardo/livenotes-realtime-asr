import { FolderOpen } from 'lucide-react';

import { formatClock, formatSeconds } from '@/lib/formatters';
import type { SessionSummary } from '@/types';

/** Ringkasan pengukuran setelah sesi selesai (angka dari server, juga tersimpan di ringkasan.json). */
export default function SummaryPanel({ summary }: { summary: SessionSummary }) {
  const lf = summary.latency_final;
  const items = [
    { label: 'Durasi', value: formatClock(summary.durasi_audio_s) },
    { label: 'Kata final', value: String(summary.jumlah_kata_final) },
    { label: 'Latency median', value: formatSeconds(lf.median ?? null) },
    { label: 'Latency p90', value: formatSeconds(lf.p90 ?? null) },
    { label: 'RTF', value: summary.rtf?.toFixed(3) ?? '–' },
    {
      label: 'Jeda layar',
      value: summary.jeda_ui_ack.median_ms != null ? `${summary.jeda_ui_ack.median_ms} ms` : '–',
    },
  ];

  return (
    <section className="mx-auto mt-10 max-w-3xl rounded-2xl border border-line bg-surface p-5 shadow-card">
      <div className="flex items-baseline justify-between gap-4">
        <h2 className="font-serif text-lg font-semibold">Ringkasan sesi</h2>
        <span className="text-xs text-muted">median per kata</span>
      </div>
      <dl className="mt-4 grid grid-cols-3 gap-x-4 gap-y-4 sm:grid-cols-6">
        {items.map((it) => (
          <div key={it.label}>
            <dt className="text-[11px] text-muted">{it.label}</dt>
            <dd className="mt-0.5 font-mono text-[15px] font-medium tabular-nums">{it.value}</dd>
          </div>
        ))}
      </dl>
      <p className="mt-4 flex items-center gap-1.5 truncate border-t border-line pt-3 font-mono text-[11px] text-faint" title={summary.folder}>
        <FolderOpen className="size-3.5 shrink-0" />
        {summary.folder}
      </p>
    </section>
  );
}
