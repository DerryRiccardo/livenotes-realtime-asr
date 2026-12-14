import { createContext, useContext, type ReactNode } from 'react';

import { useLiveSocket } from '@/hooks';

type LiveSession = ReturnType<typeof useLiveSocket>;

const LiveSessionContext = createContext<LiveSession | null>(null);

/** Satu koneksi WebSocket untuk seluruh aplikasi (navbar dan halaman memakai data yang sama). */
export function LiveSessionProvider({ children }: { children: ReactNode }) {
  const live = useLiveSocket();
  return <LiveSessionContext.Provider value={live}>{children}</LiveSessionContext.Provider>;
}

export function useLiveSession(): LiveSession {
  const ctx = useContext(LiveSessionContext);
  if (!ctx) throw new Error('useLiveSession harus dipakai di dalam LiveSessionProvider');
  return ctx;
}
