import type { SessionSummary, StatusData } from './session';
import type { TranscriptUpdate } from './transcript';

/** Pesan dari server lewat WebSocket /ws. */
export type ServerMessage =
  | { type: 'status'; data: StatusData }
  | { type: 'update'; data: TranscriptUpdate }
  | { type: 'summary'; data: SessionSummary }
  | { type: 'error'; data: { message: string } };
