/** Isi config.yaml (lihat server/services/config_service.py). */
export type ModelName = 'small' | 'medium' | 'large-v3-turbo';
export type ComputeDevice = 'cuda' | 'cpu';

export interface AppSettings {
  model: { nama: ModelName; perangkat: ComputeDevice; compute_type: string; bahasa: string };
  audio: { mikrofon: string | null; pakai_loopback: boolean; loopback: string | null };
  hotwords: string[];
  filter: { hapus_filler: boolean; sensor_kasar: boolean; tampilan: 'terfilter' | 'mentah' };
}

export interface SettingsData {
  config: AppSettings;
  gpu: { tersedia: boolean; nama: string | null };
  pilihan: { model: ModelName[]; perangkat: ComputeDevice[] };
  model_terunduh: Record<string, boolean>;
}

export interface LevelTestPayload {
  mikrofon: string | null;
  pakai_loopback: boolean;
  loopback: string | null;
}

/** Level suara per sumber dalam dBFS (-60 = hening, 0 = paling keras). */
export type AudioLevels = Partial<Record<'Saya' | 'Peserta lain', number>>;
