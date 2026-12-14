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
 *
 * Transkrip juga disimpan di localStorage browser, supaya tidak hilang saat halaman
 * di-refresh. Transkrip lama baru dihapus saat sesi BARU dimulai atau tombol Bersihkan
 * ditekan. (File lengkapnya tetap tersimpan di results/live/ oleh server.)
 */

interface LiveState {
  status: StatusData | null;
  sessionStart: string | null; // waktu mulai sesi yang transkripnya sedang tampil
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
  | { type: 'level_stop' }
  | { type: 'clear' };

const initialState: LiveState = {
  status: null,
  sessionStart: null,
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
      // Sesi BARU dimulai -> kosongkan transkrip dan ringkasan sesi sebelumnya.
      // Dibandingkan lewat waktu mulai sesi (bukan status sebelumnya), supaya refresh di
      // tengah rekaman tidak menghapus transkrip sesi yang sama yang dipulihkan dari localStorage.
      const d = action.data;
      if (d.status === 'listening' && d.mulai !== state.sessionStart) {
        return { ...initialState, status: d, sessionStart: d.mulai };
      }
      return { ...state, status: d };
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
    case 'clear':
      return { ...initialState, status: state.status, levels: state.levels };
  }
}

// --- localStorage --------------------------------------------------------------
const STORAGE_KEY = 'livenotes:transkrip';
type Saved = Pick<LiveState, 'sessionStart' | 'utterances' | 'summary' | 'lastLatency' | 'medianLatency'>;

function loadSaved(): LiveState {
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) ?? 'null') as Saved | null;
    return saved ? { ...initialState, ...saved } : initialState;
  } catch {
    return initialState; // storage diblokir / isinya rusak -> mulai kosong
  }
}

function save(state: LiveState) {
  try {
    if (Object.keys(state.utterances).length === 0 && !state.summary) {
      localStorage.removeItem(STORAGE_KEY);
      return;
    }
    const { sessionStart, utterances, summary, lastLatency, medianLatency } = state;
    const data: Saved = { sessionStart, utterances, summary, lastLatency, medianLatency };
    localStorage.setItem(STORAGE_KEY, JSON.stringify(data));
  } catch {
    // penuh / diblokir: transkrip tetap tampil, hanya tidak bertahan setelah refresh
  }
}

export function useLiveSocket() {
  const [state, dispatch] = useReducer(reducer, undefined, loadSaved);
  const [connected, setConnected] = useState(false);
  // true hanya setelah koneksi benar-benar gagal/putus (bukan saat halaman baru dibuka
  // dan masih menyambung), supaya peringatan "Server terputus" tidak berkedip
  const [disconnected, setDisconnected] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);
  const pendingAcks = useRef<number[]>([]);

  useEffect(() => {
    let closedByUs = false;
    let retry: number | undefined;

    const connect = () => {
      const protocol = location.protocol === 'https:' ? 'wss' : 'ws';
      const ws = new WebSocket(`${protocol}://${location.host}/ws`);
      wsRef.current = ws;
      ws.onopen = () => {
        setConnected(true);
        setDisconnected(false);
      };
      ws.onmessage = (event) => {
        const msg = JSON.parse(event.data as string) as ServerMessage;
        if (msg.type === 'update') pendingAcks.current.push(msg.data.seq);
        if (msg.type === 'error') dispatch({ type: 'error', message: msg.data.message });
        else if (msg.type === 'level_stop') dispatch({ type: 'level_stop' });
        else dispatch(msg);
      };
      ws.onclose = () => {
        setConnected(false);
        setDisconnected(true);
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

  // Simpan setiap kali transkrip/ringkasan berubah (bukan level suara, yang berubah 10x/detik)
  useEffect(() => {
    save(state);
  }, [state.utterances, state.summary, state.sessionStart]); // eslint-disable-line react-hooks/exhaustive-deps

  // Urutkan berdasarkan waktu mulai bicara (dua sumber bisa datang bergantian)
  const utterances = useMemo(
    () => Object.values(state.utterances).sort((a, b) => a.mulai_s - b.mulai_s),
    [state.utterances]
  );

  const clear = () => dispatch({ type: 'clear' });

  return { ...state, utterances, connected, disconnected, clear };
}
