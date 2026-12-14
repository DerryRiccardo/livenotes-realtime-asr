import { useEffect, useMemo, useReducer, useRef, useState } from 'react';

import type {
  AudioLevels,
  ServerMessage,
  SessionSummary,
  StatusData,
  TranscriptUpdate,
  Utterance,
} from '@/types';

/*
 * Koneksi WebSocket ke server + keadaan transkrip di browser.
 *
 * Server mengirim update setiap putaran Whisper. Satu ucapan menerima banyak update
 * (partial berubah, kata final bertambah), jadi update digabung per kunci
 * "<sumber>#<nomor ucapan>". Setelah update tergambar di layar, browser mengirim
 * {"ack": seq} supaya server bisa mengukur jeda sampai teks benar-benar terlihat.
 */

interface LiveState {
  status: StatusData | null;
  utterances: Record<string, Utterance>;
  lastLatency: number | null;
  medianLatency: number | null;
  summary: SessionSummary | null;
  error: string | null;
  levels: AudioLevels | null; // tes suara di halaman Pengaturan (null = tidak berjalan)
}

type Action =
  | { type: 'status'; data: StatusData }
  | { type: 'update'; data: TranscriptUpdate }
  | { type: 'summary'; data: SessionSummary }
  | { type: 'error'; message: string }
  | { type: 'level'; data: AudioLevels }
  | { type: 'level_stop' };

const initialState: LiveState = {
  status: null,
  utterances: {},
  lastLatency: null,
  medianLatency: null,
  summary: null,
  error: null,
  levels: null,
};

function reducer(state: LiveState, action: Action): LiveState {
  switch (action.type) {
    case 'status': {
      // Sesi baru dimulai -> kosongkan transkrip dan ringkasan sesi sebelumnya
      const started = action.data.status === 'listening' && state.status?.status !== 'listening';
      return started
        ? { ...initialState, status: action.data }
        : { ...state, status: action.data };
    }
    case 'update': {
      const u = action.data;
      const key = `${u.sumber}#${u.ucapan}`;
      const prev = state.utterances[key];
      const next: Utterance = {
        key,
        sumber: u.sumber,
        mulai_s: prev?.mulai_s ?? u.mulai_s,
        akhir_s: u.akhir_s,
        final_mentah: u.final_mentah,
        final_terfilter: u.final_terfilter,
        partial: u.selesai ? '' : u.partial, // ucapan selesai = semua teks sudah final
        selesai: u.selesai,
        latencies: u.latency_final != null ? [...(prev?.latencies ?? []), u.latency_final] : (prev?.latencies ?? []),
      };
      return {
        ...state,
        utterances: { ...state.utterances, [key]: next },
        lastLatency: u.latency_final ?? state.lastLatency,
        medianLatency: u.latency_median_sesi ?? state.medianLatency,
      };
    }
    case 'summary':
      return { ...state, summary: action.data };
    case 'error':
      return { ...state, error: action.message };
    case 'level':
      return { ...state, levels: action.data };
    case 'level_stop':
      return { ...state, levels: null };
  }
}

export function useLiveSocket() {
  const [state, dispatch] = useReducer(reducer, initialState);
  const [connected, setConnected] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);
  const pendingAcks = useRef<number[]>([]);

  useEffect(() => {
    let closedByUs = false;
    let retry: number | undefined;

    const connect = () => {
      const protocol = location.protocol === 'https:' ? 'wss' : 'ws';
      const ws = new WebSocket(`${protocol}://${location.host}/ws`);
      wsRef.current = ws;
      ws.onopen = () => setConnected(true);
      ws.onmessage = (event) => {
        const msg = JSON.parse(event.data as string) as ServerMessage;
        if (msg.type === 'update') pendingAcks.current.push(msg.data.seq);
        if (msg.type === 'error') dispatch({ type: 'error', message: msg.data.message });
        else if (msg.type === 'level_stop') dispatch({ type: 'level_stop' });
        else dispatch(msg);
      };
      ws.onclose = () => {
        setConnected(false);
        if (!closedByUs) retry = window.setTimeout(connect, 1500); // server mati/restart
      };
    };
    connect();
    return () => {
      closedByUs = true;
      window.clearTimeout(retry);
      wsRef.current?.close();
    };
  }, []);

  // Dijalankan setelah React menerapkan update ke DOM. requestAnimationFrame + setTimeout
  // menunggu sampai frame itu benar-benar digambar, baru ack dikirim.
  useEffect(() => {
    if (pendingAcks.current.length === 0) return;
    const seqs = pendingAcks.current.splice(0);
    // Tab tersembunyi tidak digambar sama sekali (browser menahan requestAnimationFrame),
    // jadi tidak ada "waktu tampil" yang bisa diukur. Ack dilewati supaya statistik jeda
    // layar hanya berisi update yang benar-benar terlihat pengguna.
    if (document.hidden) return;
    requestAnimationFrame(() =>
      setTimeout(() => {
        const ws = wsRef.current;
        if (ws?.readyState === WebSocket.OPEN) seqs.forEach((seq) => ws.send(JSON.stringify({ ack: seq })));
      }, 0)
    );
  }, [state.utterances]);

  // Urutkan berdasarkan waktu mulai bicara (dua sumber bisa datang bergantian)
  const utterances = useMemo(
    () => Object.values(state.utterances).sort((a, b) => a.mulai_s - b.mulai_s),
    [state.utterances]
  );

  return { ...state, utterances, connected };
}
