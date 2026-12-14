import { cn } from '@/lib/utils';

const FLOOR_DB = -60; // sama dengan server/services/level_service.py

interface LevelMeterProps {
  label: string;
  colorClass: string;
  db: number | undefined; // undefined = sumber ini tidak sedang dites
}

/** Batang level suara. Lebar batang = dBFS dipetakan dari -60..0 ke 0..100%. */
export default function LevelMeter({ label, colorClass, db }: LevelMeterProps) {
  const active = db !== undefined;
  const pct = active ? Math.max(0, Math.min(1, (db - FLOOR_DB) / -FLOOR_DB)) * 100 : 0;
  return (
    <div className="grid grid-cols-[96px_1fr_56px] items-center gap-3 text-[13px]">
      <span className="font-medium whitespace-nowrap">{label}</span>
      <div className="h-2 overflow-hidden rounded-full bg-subtle">
        <div className={cn('h-full rounded-full transition-[width] duration-100', colorClass)} style={{ width: `${pct}%` }} />
      </div>
      <span className="text-right font-mono text-[11px] text-muted">{active ? `${db.toFixed(0)} dB` : '–'}</span>
    </div>
  );
}
