import { useEffect, useState } from 'react';

/** Detik sejak `since` (ISO), diperbarui dua kali per detik selama `running`. */
export function useElapsed(since: string | null, running: boolean): number {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    if (!running) return;
    const id = window.setInterval(() => setNow(Date.now()), 500);
    return () => window.clearInterval(id);
  }, [running]);
  if (!since) return 0;
  return Math.max(0, (now - new Date(since).getTime()) / 1000);
}
