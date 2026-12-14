import { useQueryClient } from '@tanstack/react-query';
import { useEffect, useMemo, useState } from 'react';
import { toast } from 'sonner';

import { useLiveSession } from '@/contexts';
import { useDevices, useSaveSettings, useSettings } from '@/hooks';
import { getErrorMessage, settingsService } from '@/services';
import type { AppSettings } from '@/types';

/**
 * Logika halaman Pengaturan.
 *
 * Form bekerja pada salinan ("draft") dari config.yaml. Perubahan baru dikirim ke server
 * saat tombol Simpan ditekan, supaya model tidak dimuat ulang setiap kali dropdown diklik.
 * Hotwords disimpan sebagai teks biasa di form (satu istilah per baris), lalu dipecah
 * menjadi daftar saat disimpan.
 */
export function useSettingsPage() {
  const live = useLiveSession();
  const status = live.status?.status ?? 'loading';
  const locked = status === 'listening' || status === 'stopping';

  const queryClient = useQueryClient();
  const settings = useSettings(live.connected);
  const devices = useDevices(live.connected);
  const save = useSaveSettings();

  const [draft, setDraft] = useState<AppSettings | null>(null);
  const [hotwordsText, setHotwordsText] = useState('');

  // Isi form dari server saat data pertama kali datang / sesudah disimpan
  const saved = settings.data?.config;
  useEffect(() => {
    if (!saved) return;
    setDraft(structuredClone(saved));
    setHotwordsText(saved.hotwords.join('\n'));
  }, [saved]);

  // Model selesai dimuat/diunduh -> ambil ulang status "sudah diunduh" tiap model
  useEffect(() => {
    if (status === 'idle') void queryClient.invalidateQueries({ queryKey: ['settings'] });
  }, [status, queryClient]);

  const hotwords = useMemo(
    () => [...new Set(hotwordsText.split('\n').map((h) => h.trim()).filter(Boolean))],
    [hotwordsText]
  );
  const merged = draft ? { ...draft, hotwords } : null;
  const dirty = !!merged && !!saved && JSON.stringify(merged) !== JSON.stringify(saved);
  const modelChanged =
    !!draft && !!saved && (draft.model.nama !== saved.model.nama || draft.model.perangkat !== saved.model.perangkat);

  /** Ubah satu bagian draft, mis. update('audio', { mikrofon: 'Headset' }). */
  function update<K extends keyof AppSettings>(section: K, patch: Partial<AppSettings[K]>) {
    setDraft((d) => (d ? { ...d, [section]: { ...(d[section] as object), ...patch } } : d));
  }

  const reset = () => {
    if (!saved) return;
    setDraft(structuredClone(saved));
    setHotwordsText(saved.hotwords.join('\n'));
  };

  // --- tes suara ---------------------------------------------------------
  const levelRunning = live.levels !== null;
  const toggleLevelTest = async () => {
    if (!draft) return;
    try {
      if (levelRunning) await settingsService.stopLevelTest();
      else await settingsService.startLevelTest(draft.audio);
    } catch (error) {
      toast.error(getErrorMessage(error));
    }
  };
  // Tinggalkan halaman -> matikan tes suara (mikrofon tidak terus terbuka)
  useEffect(() => () => void settingsService.stopLevelTest().catch(() => {}), []);
  // Perangkat diganti saat tes berjalan -> tes perlu diulang dengan perangkat baru
  const audioKey = JSON.stringify(draft?.audio);
  useEffect(() => {
    if (levelRunning) void settingsService.stopLevelTest().catch(() => {});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [audioKey]);

  return {
    status,
    statusMessage: live.status?.message ?? '',
    locked,
    isLoading: settings.isLoading || !draft,
    data: settings.data,
    devices: devices.data,
    draft,
    update,
    hotwordsText,
    setHotwordsText,
    hotwordCount: hotwords.length,
    dirty,
    modelChanged,
    reset,
    save: () => merged && save.mutate(merged),
    isSaving: save.isPending,
    levels: live.levels,
    levelRunning,
    toggleLevelTest,
  };
}
