import { AudioLines } from 'lucide-react';
import type { ReactNode } from 'react';

import { Select, Switch } from '@/components';
import { formatDateTime } from '@/lib/formatters';
import type { DevicesData, StatusData } from '@/types';

import { SPEAKER_STYLE } from '../LivePage.constants';

interface SourceState {
  mic: number | null;
  setMic: (v: number | null) => void;
  loopback: number | null;
  setLoopback: (v: number | null) => void;
  useLoopback: boolean;
  setUseLoopback: (v: boolean) => void;
}

interface SessionHeaderProps {
  status: StatusData | null;
  startedAt: string | null;
  isIdle: boolean;
  devices: DevicesData | undefined;
  source: SourceState;
}

const toValue = (v: string) => (v === '' ? null : Number(v));

/** Judul catatan + sumber audio. Saat idle, sumber bisa dipilih; saat merekam, hanya ditampilkan. */
export default function SessionHeader({ status, startedAt, isIdle, devices, source }: SessionHeaderProps) {
  const active = status?.sumber ?? [];
  const activeName = (label: string) => active.find((s) => s.label === label)?.nama;
  const showActive = !isIdle && active.length > 0;

  return (
    <section className="mx-auto max-w-3xl">
      <span className="inline-flex items-center gap-1.5 rounded-full border border-line bg-surface/80 px-3 py-1 text-[11px] font-medium tracking-[0.08em] text-muted uppercase shadow-sm">
        <AudioLines className="size-3.5" />
        Transkripsi real-time · berjalan lokal
      </span>
      <h1 className="mt-5 font-serif text-[40px] leading-[1.1] font-semibold tracking-tight sm:text-5xl">
        Catatan Diskusi
      </h1>
      <p className="mt-3 text-[15px] text-muted">
        {startedAt ? `Dimulai ${formatDateTime(startedAt)}` : 'Bicara saja, catatannya ditulis otomatis.'}
      </p>

      <dl className="mt-8 grid gap-3 text-sm">
        <MetaRow speaker="Saya">
          {showActive ? (
            <span className="text-ink">{activeName('Saya')}</span>
          ) : (
            <Select
              aria-label="Mikrofon"
              value={source.mic ?? ''}
              disabled={!isIdle}
              onChange={(e) => source.setMic(toValue(e.target.value))}
            >
              <option value="">Mikrofon default Windows</option>
              {devices?.mikrofon.map((d) => (
                <option key={d.index} value={d.index}>
                  {d.nama}
                </option>
              ))}
            </Select>
          )}
        </MetaRow>

        <MetaRow speaker="Peserta lain">
          {showActive ? (
            <span className="text-ink">{activeName('Peserta lain') ?? 'Tidak direkam (mikrofon saja)'}</span>
          ) : (
            <div className="flex min-w-0 flex-wrap items-center gap-3">
              <Switch
                label="Rekam audio panggilan"
                checked={source.useLoopback}
                disabled={!isIdle}
                onChange={source.setUseLoopback}
              />
              {source.useLoopback ? (
                <Select
                  aria-label="Perangkat output"
                  value={source.loopback ?? ''}
                  disabled={!isIdle}
                  onChange={(e) => source.setLoopback(toValue(e.target.value))}
                >
                  <option value="">Output default Windows</option>
                  {devices?.loopback.map((d) => (
                    <option key={d.index} value={d.index}>
                      {d.nama}
                    </option>
                  ))}
                </Select>
              ) : (
                <span className="text-muted">Mati, hanya mikrofon</span>
              )}
            </div>
          )}
        </MetaRow>
      </dl>
    </section>
  );
}

function MetaRow({ speaker, children }: { speaker: 'Saya' | 'Peserta lain'; children: ReactNode }) {
  const style = SPEAKER_STYLE[speaker];
  return (
    <div className="grid grid-cols-1 items-center gap-2 sm:grid-cols-[210px_1fr] sm:gap-4">
      <dt className="flex items-center gap-2 font-medium whitespace-nowrap">
        <span className={`size-3 rounded-full ${style.dot}`} />
        {speaker}
        <span className="text-xs font-normal text-faint">{style.source}</span>
      </dt>
      <dd className="min-w-0">{children}</dd>
    </div>
  );
}
