import { useState } from 'react';

import { useLiveSession } from '@/contexts';
import { useDevices, useElapsed, useSessionControls } from '@/hooks';
import { exportService, type ExportFormat } from '@/services';
import type { ViewMode } from '@/types';

/** Semua logika halaman sesi; komponen LivePage hanya merakit tampilan. */
export function useLivePage() {
  const live = useLiveSession();
  const status = live.status?.status ?? 'loading';
  const isListening = status === 'listening';
  const isIdle = status === 'idle';

  const [view, setView] = useState<ViewMode>('terfilter');
  const [mic, setMic] = useState<number | null>(null); // null = default Windows
  const [loopback, setLoopback] = useState<number | null>(null);
  const [useLoopback, setUseLoopback] = useState(true);

  const devices = useDevices(live.connected && status !== 'loading');
  const controls = useSessionControls();
  const running = useElapsed(live.status?.mulai ?? null, isListening);
  // Durasi: berjalan saat merekam; setelah selesai pakai durasi dari ringkasan server;
  // selain itu (mis. halaman baru dibuka) 0.
  const elapsed = isListening ? running : (live.summary?.durasi_audio_s ?? 0);
  // Header "Dimulai ..." hanya untuk sesi yang sedang/baru saja tampil di halaman ini
  const startedAt = isListening || live.utterances.length > 0 ? (live.status?.mulai ?? null) : null;

  const toggleRecording = () => {
    if (isListening) controls.stop.mutate();
    else controls.start.mutate({ mic, loopback, use_loopback: useLoopback });
  };

  const download = (format: ExportFormat) => exportService.download(format, view);

  const hasTranscript = live.utterances.some((u) => u.final_mentah);

  return {
    live,
    status,
    isListening,
    isIdle,
    elapsed,
    startedAt,
    view,
    setView,
    devices: devices.data,
    source: { mic, setMic, loopback, setLoopback, useLoopback, setUseLoopback },
    toggleRecording,
    canToggle: (isIdle || isListening) && !controls.isPending && live.connected,
    download,
    canExport: hasTranscript && !isListening,
  };
}
