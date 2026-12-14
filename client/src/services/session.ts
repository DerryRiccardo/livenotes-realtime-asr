import type { IApiResponse, SessionSummary, StartPayload, StatusData } from '@/types';

import { api } from './api';

export const sessionService = {
  async getStatus() {
    const res = await api.get<IApiResponse<StatusData>>('/session/status');
    return res.data.data;
  },
  async start(payload: StartPayload) {
    const res = await api.post<IApiResponse<StatusData>>('/session/start', payload);
    return res.data.data;
  },
  async stop() {
    const res = await api.post<IApiResponse<SessionSummary>>('/session/stop');
    return res.data.data;
  },
};
