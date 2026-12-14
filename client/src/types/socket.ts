import type { SessionSummary, StatusData } from './session';
import type { AudioLevels } from './settings';
import type { TranscriptUpdate } from './transcript';

/** Pesan dari server lewat WebSocket /ws. */
export type ServerMessage =
  | { type: 'status'; data: StatusData }
  | { type: 'update'; data: TranscriptUpdate }
  | { type: 'summary'; data: SessionSummary }
  | { type: 'error'; data: { message: string } }
  | { type: 'level'; data: AudioLevels }
  | { type: 'level_stop'; data: Record<string, never> };
