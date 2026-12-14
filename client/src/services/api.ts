import axios, { AxiosError } from 'axios';

import type { IApiError } from '@/types';

/** Satu instance axios untuk semua request ke server FastAPI lokal. */
export const api = axios.create({ baseURL: '/api' });

/** Ambil pesan error yang bisa dibaca manusia dari respons server. */
export function getErrorMessage(error: unknown): string {
  if (error instanceof AxiosError) {
    const body = error.response?.data as IApiError | undefined;
    if (body?.message) return body.message;
    if (!error.response) return 'Server tidak bisa dihubungi. Apakah server LiveNotes berjalan?';
  }
  return error instanceof Error ? error.message : 'Terjadi kesalahan';
}
