import type { AppSettings, IApiResponse, LevelTestPayload, SettingsData } from '@/types';

import { api } from './api';

export const settingsService = {
  async get() {
    const res = await api.get<IApiResponse<SettingsData>>('/settings');
    return res.data.data;
  },
  async save(config: AppSettings) {
    const res = await api.put<IApiResponse<SettingsData>>('/settings', config);
    return res.data.data;
  },
  /** Level suara dikirim server lewat WebSocket (pesan "level"). */
  async startLevelTest(payload: LevelTestPayload) {
    await api.post('/settings/level-test/start', payload);
  },
  async stopLevelTest() {
    await api.post('/settings/level-test/stop');
  },
};
