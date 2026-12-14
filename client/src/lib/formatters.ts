/** 75.4 -> "01:15" (menit:detik), untuk timestamp transkrip dan durasi sesi. */
export function formatClock(seconds: number): string {
  const s = Math.max(0, Math.floor(seconds));
  return `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`;
}

/** 1.234 -> "1.23 s"; null -> "–" */
export function formatSeconds(value: number | null | undefined, digits = 2): string {
  return value == null ? '–' : `${value.toFixed(digits)} s`;
}

/** "2026-12-14T09:12:03" -> "14 Des 2026, 09.12" */
export function formatDateTime(iso: string): string {
  return new Intl.DateTimeFormat('id-ID', { dateStyle: 'medium', timeStyle: 'short' }).format(
    new Date(iso)
  );
}
