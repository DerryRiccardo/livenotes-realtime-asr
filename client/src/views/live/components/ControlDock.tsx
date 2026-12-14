import { Eraser, FileDown, FileText, Loader2, Mic, Square } from 'lucide-react';

import { Button, Segmented, Tooltip } from '@/components';
import { formatClock, formatSeconds } from '@/lib/formatters';
import { cn } from '@/lib/utils';
import type { ExportFormat } from '@/services';
import type { SessionStatus, ViewMode } from '@/types';

import { STATUS_TEXT, VIEW_OPTIONS } from '../LivePage.constants';
import LiveBars from './LiveBars';

interface ControlDockProps {
  status: SessionStatus;
  elapsed: number;
  lastLatency: number | null;
  medianLatency: number | null;
  view: ViewMode;
  onViewChange: (v: ViewMode) => void;
  onToggle: () => void;
  canToggle: boolean;
  canExport: boolean;
  onExport: (format: ExportFormat) => void;
  canClear: boolean;
  onClear: () => void;
}

/** Dock kontrol mengambang di bawah layar: rekam/stop, status, durasi, latency, tampilan, ekspor. */
export default function ControlDock(props: ControlDockProps) {
  const { status, elapsed, lastLatency, medianLatency, view, onViewChange } = props;
  const listening = status === 'listening';
  const busy = status === 'loading' || status === 'stopping';

  return (
    <div className="fixed inset-x-0 bottom-6 z-30 flex justify-center px-4">
      <div className="flex max-w-full items-center gap-3 overflow-x-auto rounded-2xl border border-line/80 bg-surface/95 py-2.5 pr-3 pl-2.5 shadow-dock backdrop-blur sm:gap-4 sm:overflow-visible sm:pr-4">
        <Button
          size="round"
          variant={listening ? 'danger' : 'primary'}
          onClick={props.onToggle}
          disabled={!props.canToggle}
          aria-label={listening ? 'Hentikan rekaman' : 'Mulai rekam'}
          title={listening ? 'Stop' : 'Mulai'}
        >
          {busy ? (
            <Loader2 className="size-5 animate-spin" />
          ) : listening ? (
            <Square className="size-4 fill-current" />
          ) : (
            <Mic className="size-5" />
          )}
        </Button>

        <div className="flex min-w-[150px] items-center gap-3 px-1 whitespace-nowrap">
          <LiveBars active={listening} />
          <div className="leading-tight">
            <p className={cn('text-[13px] font-medium', listening && 'text-rec')}>{STATUS_TEXT[status]}</p>
            <p className="font-mono text-[11px] text-muted">{formatClock(elapsed)}</p>
          </div>
        </div>

        <div className="hidden items-center gap-3 sm:flex sm:gap-4">
          <Divider />
          <Metric label="Latency" value={formatSeconds(lastLatency)} />
          <Metric label="Median" value={formatSeconds(medianLatency)} />
        </div>
        <Divider />

        <Segmented value={view} options={VIEW_OPTIONS} onChange={onViewChange} />

        <Divider />
        <div className="flex items-center gap-1">
          <Tooltip label={exportHint('Markdown (.md)', 'rapi dibuka di Notion / Obsidian', props.canExport)}>
            <Button
              size="icon"
              variant="ghost"
              disabled={!props.canExport}
              onClick={() => props.onExport('md')}
              aria-label="Ekspor Markdown"
            >
              <FileDown className="size-[18px]" />
            </Button>
          </Tooltip>
          <Tooltip label={exportHint('teks biasa (.txt)', 'bisa dibuka di aplikasi apa saja', props.canExport)}>
            <Button
              size="icon"
              variant="ghost"
              disabled={!props.canExport}
              onClick={() => props.onExport('txt')}
              aria-label="Ekspor teks"
            >
              <FileText className="size-[18px]" />
            </Button>
          </Tooltip>
          <Tooltip
            label={
              <>
                Bersihkan layar dan kembali ke tampilan awal
                <span className="block text-white/60">File sesi di results/live tetap tersimpan</span>
              </>
            }
          >
            <Button size="icon" variant="ghost" disabled={!props.canClear} onClick={props.onClear} aria-label="Bersihkan transkrip">
              <Eraser className="size-[18px]" />
            </Button>
          </Tooltip>
        </div>
      </div>
    </div>
  );
}

function Divider() {
  return <span className="h-7 w-px shrink-0 bg-line" />;
}

/** Isi tooltip tombol ekspor: format, kegunaan, dan kapan tombolnya aktif. */
function exportHint(format: string, note: string, enabled: boolean) {
  return (
    <>
      Unduh catatan sebagai {format} ke folder Downloads
      <span className="block text-white/60">{enabled ? note : 'Aktif setelah rekaman dihentikan'}</span>
    </>
  );
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="min-w-[72px] px-1 leading-tight">
      <p className="text-[11px] text-muted">{label}</p>
      <p className="font-mono text-[13px] font-medium tabular-nums">{value}</p>
    </div>
  );
}
