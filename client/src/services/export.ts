import type { ViewMode } from '@/types';

export type ExportFormat = 'md' | 'txt';

/** Ekspor berupa unduhan file biasa, jadi cukup arahkan browser ke URL-nya. */
export const exportService = {
  download(format: ExportFormat, versi: ViewMode) {
    window.location.href = `/api/export?format=${format}&versi=${versi}`;
  },
};
