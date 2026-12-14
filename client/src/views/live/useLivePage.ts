import { useEffect, useState } from 'react';
import { toast } from 'sonner';

import { useLiveSession } from '@/contexts';
import { useElapsed, useSessionControls, useSettings } from '@/hooks';
import { exportService, getErrorMessage, type ExportFormat } from '@/services';
import type { ViewMode } from '@/types';

/** Semua logika halaman sesi; komponen LivePage hanya merakit tampilan. */
export function useLivePage() {
  const live = useLiveSession();
  const status = live.status?.status ?? 'loading';
  const isListening = status === 'listening';
  const isIdle = status === 'idle';

  // Perangkat audio & tampilan awal diambil dari config.yaml (halaman Pengaturan)
  const settings = useSettings(live.connected);
  const [view, setView] = useState<ViewMode>('terfilter');
  const defaultView = settings.data?.config.filter.tampilan;
  useEffect(() => {
    if (defaultView) setView(defaultView);
  }, [defaultView]);

  const controls = useSessionControls();
  const running = useElapsed(live.status?.mulai ?? null, isListening);
  // Durasi: berjalan saat merekam; setelah selesai pakai durasi dari ringkasan server;
  // selain itu (mis. halaman baru dibuka) 0.
  const elapsed = isListening ? running : (live.summary?.durasi_audio_s ?? 0);
  // Header "Dimulai ..." untuk sesi yang transkripnya sedang tampil (juga setelah refresh,
  // karena transkrip dipulihkan dari localStorage)
  const hasContent = live.utterances.length > 0 || live.summary !== null;
  const startedAt = isListening || hasContent ? (live.sessionStart ?? live.status?.mulai ?? null) : null;

  const toggleRecording = () => {
    if (isListening) controls.stop.mutate();
    else controls.start.mutate();
  };

  const download = (format: ExportFormat) =>
    exportService.download(format, view).catch((error) => toast.error(getErrorMessage(error)));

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
    audio: settings.data?.config.audio,
    toggleRecording,
    canToggle: (isIdle || isListening) && !controls.isPending && live.connected,
    download,
    canExport: hasTranscript && !isListening,
    // Bersihkan layar = kembali ke tampilan awal. File di results/live/ tidak ikut dihapus.
    clear: live.clear,
    canClear: hasContent && !isListening && status !== 'stopping',
  };
}
