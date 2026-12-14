export type SessionStatus = 'loading' | 'idle' | 'listening' | 'stopping' | 'error';

/** Label sumber audio = label pembicara. */
export type SpeakerLabel = 'Saya' | 'Peserta lain';

export interface SourceInfo {
  label: SpeakerLabel;
  nama: string;
}

export interface StatusData {
  status: SessionStatus;
  message: string;
  model: string;
  sumber: SourceInfo[];
  mulai: string | null;
}

export interface StartPayload {
  mic: number | null;
  loopback: number | null;
  use_loopback: boolean;
}

export interface Device {
  index: number;
  nama: string;
}

export interface DevicesData {
  mikrofon: Device[];
  loopback: Device[];
}

export interface Stats {
  n: number;
  mean?: number;
  median?: number;
  p90?: number;
  min?: number;
  max?: number;
}

/** Ringkasan sesi dari server (sama dengan results/live/<waktu>/ringkasan.json). */
export interface SessionSummary {
  durasi_audio_s: number;
  jumlah_kata_final: number;
  rtf: number | null;
  latency_final: Stats;
  latency_awal: Stats;
  latency_tampil_pertama_ucapan: Stats;
  jeda_ui_ack: { n: number; median_ms?: number; max_ms?: number };
  folder: string;
}
