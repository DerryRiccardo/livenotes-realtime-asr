import { Outlet } from 'react-router-dom';
import { Toaster } from 'sonner';

import { Navbar } from '@/components';
import { useLiveSession } from '@/contexts';

export default function AppLayout() {
  const { status, disconnected } = useLiveSession();
  return (
    <div className="relative min-h-dvh">
      <div className="halftone pointer-events-none absolute inset-x-0 top-0 h-[420px]" aria-hidden />
      <Navbar model={status?.model ?? null} disconnected={disconnected} />
      <main className="relative mx-auto max-w-5xl px-6 pt-12 pb-40">
        <Outlet />
      </main>
      <Toaster position="top-center" richColors />
    </div>
  );
}
