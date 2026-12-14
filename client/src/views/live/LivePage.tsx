import { ControlDock, SessionHeader, SummaryPanel, TranscriptTimeline } from './components';
import { STATUS_TEXT } from './LivePage.constants';
import { useLivePage } from './useLivePage';

/** Halaman utama: header catatan, ringkasan (setelah selesai), timeline transkrip, dock kontrol. */
export default function LivePage() {
  const page = useLivePage();
  const { live } = page;

  return (
    <>
      <SessionHeader status={live.status} startedAt={page.startedAt} isIdle={page.isIdle} audio={page.audio} />

      {live.status?.status === 'error' && (
        <p className="mx-auto mt-8 max-w-3xl rounded-xl border border-rec/30 bg-rec/5 px-4 py-3 text-sm text-rec">
          {live.status.message}
        </p>
      )}
      {live.error && (
        <p className="mx-auto mt-8 max-w-3xl rounded-xl border border-warn/40 bg-warn/10 px-4 py-3 text-sm">
          {live.error}
        </p>
      )}

      {live.summary && <SummaryPanel summary={live.summary} />}

      <TranscriptTimeline
        utterances={live.utterances}
        view={page.view}
        isListening={page.isListening}
        onStart={page.toggleRecording}
        canStart={page.canToggle}
        startHint={live.disconnected ? 'Server terputus' : STATUS_TEXT[page.status]}
      />

      <ControlDock
        status={page.status}
        elapsed={page.elapsed}
        lastLatency={live.lastLatency}
        medianLatency={live.medianLatency}
        view={page.view}
        onViewChange={page.setView}
        onToggle={page.toggleRecording}
        canToggle={page.canToggle}
        canExport={page.canExport}
        onExport={page.download}
        canClear={page.canClear}
        onClear={page.clear}
      />
    </>
  );
}
