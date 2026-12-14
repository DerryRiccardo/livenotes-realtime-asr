import type { SpeakerLabel } from './session';

/** Satu pesan update dari server: keadaan terbaru sebuah ucapan. */
export interface TranscriptUpdate {
  seq: number;
  sumber: SpeakerLabel;
  ucapan: number;
  mulai_s: number;
  akhir_s: number | null;
  final_mentah: string;
  final_terfilter: string;
  partial: string;
  selesai: boolean;
  latency_final: number | null;
  latency_median_sesi: number | null;
}

/** Satu baris di timeline transkrip (gabungan semua update untuk ucapan yang sama). */
export interface Utterance {
  key: string;
  sumber: SpeakerLabel;
  mulai_s: number;
  akhir_s: number | null;
  final_mentah: string;
  final_terfilter: string;
  partial: string;
  selesai: boolean;
  latencies: number[];
}

/** Tampilan teks final: terfilter (filler dibuang, kata kasar disensor) atau mentah. */
export type ViewMode = 'terfilter' | 'mentah';
