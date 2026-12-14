import type { SpeakerLabel, ViewMode } from '@/types';

/** Warna per pembicara: titik avatar (gradien) dan warna teks label. */
export const SPEAKER_STYLE: Record<SpeakerLabel, { dot: string; text: string; source: string }> = {
  Saya: {
    dot: 'bg-[radial-gradient(circle_at_30%_30%,#9db8ff,#2f6bff)]',
    text: 'text-saya',
    source: 'Mikrofon',
  },
  'Peserta lain': {
    dot: 'bg-[radial-gradient(circle_at_30%_30%,#d6b4f0,#8e4ec6)]',
    text: 'text-peserta',
    source: 'Audio panggilan',
  },
};

export const VIEW_OPTIONS = [
  { value: 'terfilter', label: 'Terfilter' },
  { value: 'mentah', label: 'Mentah' },
] as const satisfies readonly { value: ViewMode; label: string }[];

export const STATUS_TEXT = {
  loading: 'Memuat model',
  idle: 'Siap merekam',
  listening: 'Mendengarkan',
  stopping: 'Menyelesaikan',
  error: 'Error',
} as const;
