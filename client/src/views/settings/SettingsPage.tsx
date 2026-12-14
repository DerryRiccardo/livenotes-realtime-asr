import { AlertCircle, Cpu, Loader2, Lock, SlidersHorizontal } from 'lucide-react';

import { Button, Segmented, Select, Switch } from '@/components';
import type { ComputeDevice, ModelName } from '@/types';

import { VIEW_OPTIONS } from '../live/LivePage.constants';
import { LevelMeter, SettingRow, SettingsSection } from './components';
import { useSettingsPage } from './useSettingsPage';

const MODEL_INFO: Record<ModelName, string> = {
  'large-v3-turbo': 'paling akurat',
  medium: 'menengah',
  small: 'paling ringan',
};

const DEVICE_LABEL: Record<ComputeDevice, string> = { cuda: 'GPU (CUDA)', cpu: 'CPU' };

/** Halaman Pengaturan: semua yang perlu disesuaikan di laptop lain, tanpa mengubah kode. */
export default function SettingsPage() {
  const page = useSettingsPage();
  const { draft, data, devices, locked } = page;

  if (page.isLoading || !draft || !data) {
    return (
      <div className="flex items-center justify-center gap-2 py-24 text-sm text-muted">
        <Loader2 className="size-4 animate-spin" /> Memuat pengaturan...
      </div>
    );
  }

  // Perangkat tersimpan yang sedang tidak terhubung tetap ditampilkan sebagai pilihan
  const micNames = devices?.mikrofon.map((d) => d.nama) ?? [];
  const outNames = devices?.loopback.map((d) => d.nama) ?? [];

  return (
    <div className="mx-auto max-w-3xl">
      <span className="inline-flex items-center gap-1.5 rounded-full border border-line bg-surface/80 px-3 py-1 text-[11px] font-medium tracking-[0.08em] text-muted uppercase shadow-sm">
        <SlidersHorizontal className="size-3.5" />
        Disimpan di config.yaml
      </span>
      <h1 className="mt-5 font-serif text-[40px] leading-[1.1] font-semibold tracking-tight sm:text-5xl">
        Pengaturan
      </h1>
      <p className="mt-3 text-[15px] text-muted">Sesuaikan perangkat audio, model, dan filter untuk laptop ini.</p>

      {locked && (
        <p className="mt-6 flex items-center gap-2 rounded-xl border border-warn/40 bg-warn/10 px-4 py-3 text-sm">
          <Lock className="size-4 shrink-0" /> Sedang merekam. Hentikan rekaman dulu untuk mengubah pengaturan.
        </p>
      )}

      <fieldset disabled={locked} className="mt-8 grid gap-6 disabled:opacity-60">
        {/* ---------------- Sumber audio ---------------- */}
        <SettingsSection
          title="Sumber audio"
          description="Suaramu dari mikrofon, suara peserta lain dari perangkat output panggilan."
        >
          <SettingRow label="Mikrofon (Saya)" hint="Mikrofon yang menangkap suaramu.">
            <Select
              aria-label="Mikrofon"
              className="w-full sm:w-[280px]"
              value={draft.audio.mikrofon ?? ''}
              onChange={(e) => page.update('audio', { mikrofon: e.target.value || null })}
            >
              <option value="">Mikrofon default Windows</option>
              {micNames.map((n) => (
                <option key={n} value={n}>{n}</option>
              ))}
              {draft.audio.mikrofon && !micNames.includes(draft.audio.mikrofon) && (
                <option value={draft.audio.mikrofon}>{draft.audio.mikrofon} (tidak terhubung)</option>
              )}
            </Select>
          </SettingRow>

          <SettingRow label="Rekam audio panggilan (Peserta lain)" hint="Matikan untuk merekam mikrofon saja.">
            <Switch
              label="Rekam audio panggilan"
              checked={draft.audio.pakai_loopback}
              onChange={(v) => page.update('audio', { pakai_loopback: v })}
            />
          </SettingRow>

          {draft.audio.pakai_loopback && (
            <SettingRow
              label="Perangkat output"
              hint="Samakan dengan Output Device di Discord / Zoom. Pakai headphone supaya suara teman tidak masuk ke mikrofon."
            >
              <Select
                aria-label="Perangkat output"
                className="w-full sm:w-[280px]"
                value={draft.audio.loopback ?? ''}
                onChange={(e) => page.update('audio', { loopback: e.target.value || null })}
              >
                <option value="">Output default Windows</option>
                {outNames.map((n) => (
                  <option key={n} value={n}>{n}</option>
                ))}
                {draft.audio.loopback && !outNames.includes(draft.audio.loopback) && (
                  <option value={draft.audio.loopback}>{draft.audio.loopback} (tidak terhubung)</option>
                )}
              </Select>
            </SettingRow>
          )}

          <div className="grid gap-3 px-5 py-4 sm:px-6">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <p className="text-sm font-medium">Tes suara</p>
                <p className="mt-0.5 text-[13px] text-muted">
                  Bicara untuk menguji mikrofon, putar suara untuk menguji output. Berhenti sendiri setelah 60 detik.
                </p>
              </div>
              <Button size="sm" variant={page.levelRunning ? 'danger' : 'secondary'} onClick={page.toggleLevelTest}>
                {page.levelRunning ? 'Hentikan tes' : 'Mulai tes'}
              </Button>
            </div>
            <LevelMeter label="Saya" colorClass="bg-saya" db={page.levels?.Saya} />
            {draft.audio.pakai_loopback && (
              <LevelMeter label="Peserta lain" colorClass="bg-peserta" db={page.levels?.['Peserta lain']} />
            )}
          </div>
        </SettingsSection>

        {/* ---------------- Model ---------------- */}
        <SettingsSection title="Model ASR" description="faster-whisper, berjalan sepenuhnya di laptop ini.">
          {(page.status === 'loading' || page.status === 'error') && (
            <p
              className={`flex items-center gap-2 px-5 py-3 text-[13px] sm:px-6 ${page.status === 'error' ? 'bg-rec/5 text-rec' : 'bg-subtle text-muted'}`}
            >
              {page.status === 'loading' ? <Loader2 className="size-3.5 animate-spin" /> : <AlertCircle className="size-3.5" />}
              {page.statusMessage}
            </p>
          )}
          <SettingRow
            label="Model"
            hint={
              data.model_terunduh[draft.model.nama]
                ? 'Sudah tersedia di laptop ini.'
                : 'Belum diunduh. Saat disimpan, model diunduh sekali (butuh internet).'
            }
          >
            <Select
              aria-label="Model"
              className="w-full sm:w-[280px]"
              value={draft.model.nama}
              onChange={(e) => page.update('model', { nama: e.target.value as ModelName })}
            >
              {data.pilihan.model.map((m) => (
                <option key={m} value={m}>
                  {m} · {MODEL_INFO[m]}
                </option>
              ))}
            </Select>
          </SettingRow>

          <SettingRow
            label="Perangkat komputasi"
            hint={
              <span className="inline-flex items-center gap-1.5">
                <Cpu className="size-3.5" />
                {data.gpu.tersedia
                  ? `GPU terdeteksi: ${data.gpu.nama ?? 'NVIDIA'}`
                  : 'Tidak ada GPU NVIDIA, model berjalan di CPU.'}
              </span>
            }
          >
            <Select
              aria-label="Perangkat komputasi"
              className="w-full sm:w-[280px]"
              value={draft.model.perangkat}
              onChange={(e) => page.update('model', { perangkat: e.target.value as ComputeDevice })}
            >
              {data.pilihan.perangkat.map((d) => (
                <option key={d} value={d}>{DEVICE_LABEL[d]}</option>
              ))}
            </Select>
          </SettingRow>

          <SettingRow
            label="Bahasa"
            hint="Dikunci ke Indonesia. Pada uji awal, 'en' malah menerjemahkan dan 'auto' kadang salah menebak bahasa Melayu."
          >
            <span className="text-sm text-muted">Indonesia (id)</span>
          </SettingRow>
        </SettingsSection>

        {/* ---------------- Hotwords ---------------- */}
        <SettingsSection
          title="Hotwords"
          description="Istilah yang sering salah dengar (nama produk, istilah teknis). Satu istilah per baris."
        >
          <div className="px-5 py-4 sm:px-6">
            <textarea
              aria-label="Hotwords"
              rows={5}
              value={page.hotwordsText}
              onChange={(e) => page.setHotwordsText(e.target.value)}
              placeholder={'Vercel\nfrontend\ndeadline'}
              className="w-full resize-y rounded-xl border border-line bg-surface px-3 py-2 font-mono text-[13px] leading-relaxed placeholder:text-faint focus-visible:ring-2 focus-visible:ring-accent/30 focus-visible:outline-none"
            />
            <p className="mt-2 text-[12px] text-muted">{page.hotwordCount} istilah</p>
          </div>
        </SettingsSection>

        {/* ---------------- Filter ---------------- */}
        <SettingsSection
          title="Filter teks"
          description="Hanya untuk teks final. Transkrip mentah selalu ikut disimpan."
        >
          <SettingRow label="Hapus filler" hint={'Membuang "eh", "ehm", "anu", dan sejenisnya.'}>
            <Switch
              label="Hapus filler"
              checked={draft.filter.hapus_filler}
              onChange={(v) => page.update('filter', { hapus_filler: v })}
            />
          </SettingRow>
          <SettingRow label="Sensor kata kasar" hint="Kata kasar ditulis huruf pertama + bintang, sesuai konteks kalimat.">
            <Switch
              label="Sensor kata kasar"
              checked={draft.filter.sensor_kasar}
              onChange={(v) => page.update('filter', { sensor_kasar: v })}
            />
          </SettingRow>
          <SettingRow label="Tampilan awal" hint="Versi teks yang ditampilkan saat halaman sesi dibuka.">
            <Segmented
              value={draft.filter.tampilan}
              options={VIEW_OPTIONS}
              onChange={(v) => page.update('filter', { tampilan: v })}
            />
          </SettingRow>
        </SettingsSection>
      </fieldset>

      {/* Bar simpan: muncul saat ada perubahan */}
      {page.dirty && !locked && (
        <div className="fixed inset-x-0 bottom-6 z-30 flex justify-center px-4">
          <div className="flex max-w-full flex-wrap items-center gap-3 rounded-2xl border border-line/80 bg-surface/95 py-2 pr-2 pl-4 shadow-dock backdrop-blur">
            <p className="text-[13px] text-muted">
              {page.modelChanged ? 'Model akan dimuat ulang setelah disimpan.' : 'Ada perubahan yang belum disimpan.'}
            </p>
            <div className="flex gap-2">
              <Button size="sm" variant="ghost" onClick={page.reset} disabled={page.isSaving}>
                Batal
              </Button>
              <Button size="sm" variant="primary" onClick={page.save} disabled={page.isSaving}>
                {page.isSaving && <Loader2 className="size-3.5 animate-spin" />}
                Simpan
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
