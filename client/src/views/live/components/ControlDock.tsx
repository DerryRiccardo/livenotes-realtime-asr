import { FileDown, FileText, Loader2, Mic, Square } from 'lucide-react';

import { Button, Segmented } from '@/components';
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
}

/** Dock kontrol mengambang di bawah layar: rekam/stop, status, durasi, latency, tampilan, ekspor. */
export default function ControlDock(props: ControlDockProps) {
  const { status, elapsed, lastLatency, medianLatency, view, onViewChange } = props;
  const listening = status === 'listening';
  const busy = status === 'loading' || status === 'stopping';

  return (
    <div className="fixed inset-x-0 bottom-6 z-30 flex justify-center px-4">
      <div className="flex max-w-full items-center gap-2 overflow-x-auto rounded-2xl border border-line/80 bg-surface/95 p-2 shadow-dock backdrop-blur">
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

        <div className="flex items-center gap-2.5 px-2 whitespace-nowrap">
          <LiveBars active={listening} />
          <div className="leading-tight">
            <p className={cn('text-[13px] font-medium', listening && 'text-rec')}>{STATUS_TEXT[status]}</p>
            <p className="font-mono text-[11px] text-muted">{formatClock(elapsed)}</p>
          </div>
        </div>

        <div className="hidden items-center sm:flex">
          <Divider />
          <Metric label="Latency" value={formatSeconds(lastLatency)} />
          <Metric label="Median" value={formatSeconds(medianLatency)} />
        </div>
        <Divider />

        <Segmented value={view} options={VIEW_OPTIONS} onChange={onViewChange} />

        <Divider />
        <Button
          size="icon"
          variant="ghost"
          disabled={!props.canExport}
          onClick={() => props.onExport('md')}
          title="Ekspor Markdown (.md)"
          aria-label="Ekspor Markdown"
        >
          <FileDown className="size-[18px]" />
        </Button>
        <Button
          size="icon"
          variant="ghost"
          disabled={!props.canExport}
          onClick={() => props.onExport('txt')}
          title="Ekspor teks (.txt)"
          aria-label="Ekspor teks"
        >
          <FileText className="size-[18px]" />
        </Button>
      </div>
    </div>
  );
}

function Divider() {
  return <span className="mx-1 h-7 w-px shrink-0 bg-line" />;
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="min-w-[64px] px-2 leading-tight">
      <p className="text-[11px] text-muted">{label}</p>
      <p className="font-mono text-[13px] font-medium tabular-nums">{value}</p>
    </div>
  );
}
