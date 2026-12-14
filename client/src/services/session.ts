import type { IApiResponse, SessionSummary, StatusData } from '@/types';

import { api } from './api';

export const sessionService = {
  async getStatus() {
    const res = await api.get<IApiResponse<StatusData>>('/session/status');
    return res.data.data;
  },
  /** Perangkat audio diambil server dari config.yaml (halaman Pengaturan). */
  async start() {
    const res = await api.post<IApiResponse<StatusData>>('/session/start', {});
    return res.data.data;
  },
  async stop() {
    const res = await api.post<IApiResponse<SessionSummary>>('/session/stop');
    return res.data.data;
  },
};
