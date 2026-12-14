import type { DevicesData, IApiResponse } from '@/types';

import { api } from './api';

export const deviceService = {
  async list() {
    const res = await api.get<IApiResponse<DevicesData>>('/devices');
    return res.data.data;
  },
};
