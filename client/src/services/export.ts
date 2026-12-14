import type { ViewMode } from '@/types';

import { api } from './api';

export type ExportFormat = 'md' | 'txt';

/**
 * Ekspor: minta file ke server, lalu simpan lewat link unduhan sementara.
 * Diambil lewat axios (bukan membuka URL langsung) supaya kalau server menolak, mis.
 * server sudah di-restart sehingga transkripnya tidak ada lagi, pesan error tampil
 * sebagai notifikasi, bukan halaman JSON.
 */
export const exportService = {
  async download(format: ExportFormat, versi: ViewMode) {
    const res = await api.get<Blob>('/export', { params: { format, versi }, responseType: 'blob' });
    const disposition = String(res.headers['content-disposition'] ?? '');
    const name = /filename="([^"]+)"/.exec(disposition)?.[1] ?? `livenotes_${versi}.${format}`;
    const url = URL.createObjectURL(res.data);
    const a = document.createElement('a');
    a.href = url;
    a.download = name;
    a.click();
    URL.revokeObjectURL(url);
  },
};
