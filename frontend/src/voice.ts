/** Voice transport helpers. Browser speech is a labeled development adapter. */
import type { Receipt } from './api';

type SpeechResult = { isFinal: boolean; 0: { transcript: string } };
type SpeechEvent = { resultIndex: number; results: ArrayLike<SpeechResult> };
interface Recognition {
  lang: string; continuous: boolean; interimResults: boolean;
  onresult: ((event: SpeechEvent) => void) | null;
  onerror: ((event: { error: string }) => void) | null;
  onend: (() => void) | null;
  start(): void; stop(): void; abort(): void;
}
type SpeechWindow = Window & { SpeechRecognition?: new () => Recognition; webkitSpeechRecognition?: new () => Recognition };

export function browserSpeechSupported(): boolean {
  const browser = window as SpeechWindow;
  return !!(browser.SpeechRecognition || browser.webkitSpeechRecognition);
}

export function startBrowserRecognition(options: {
  language: string; onTranscript: (text: string) => void;
  onError: (message: string) => void; onEnd?: () => void;
}): { stop(): void } {
  const browser = window as SpeechWindow;
  const Constructor = browser.SpeechRecognition || browser.webkitSpeechRecognition;
  if (!Constructor) throw new Error('Browser speech recognition is unavailable. Use transcript entry or Gemini Live when configured.');
  const recognition = new Constructor();
  let canceled = false;
  recognition.lang = options.language;
  recognition.continuous = false;
  recognition.interimResults = false;
  recognition.onresult = event => {
    if (canceled) return;
    const chunks: string[] = [];
    for (let i = event.resultIndex; i < event.results.length; i++) {
      if (event.results[i].isFinal) chunks.push(event.results[i][0].transcript);
    }
    if (chunks.length) options.onTranscript(chunks.join(' '));
  };
  recognition.onerror = event => { if (canceled) return; options.onError(event.error === 'not-allowed'
    ? 'Microphone permission was denied. Allow microphone access or use transcript entry.'
    : `Browser speech could not finish (${event.error}). Please try again or type the counts.`); };
  recognition.onend = () => options.onEnd?.();
  recognition.start();
  return { stop: () => { canceled = true; recognition.onresult = null; recognition.onerror = null; recognition.abort(); } };
}

export function speakReadback(text: string, options: {
  onComplete: () => void; onError: (message: string) => void; language?: string;
}): { stop(): void } {
  let canceled = false;
  if (!('speechSynthesis' in window)) {
    queueMicrotask(() => { if (!canceled) options.onError('Speech output is unavailable. Review the readback visually.'); });
    return { stop() { canceled = true; } };
  }
  window.speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = options.language || 'en-IN';
  utterance.rate = 0.95;
  utterance.onend = () => { if (!canceled) options.onComplete(); };
  utterance.onerror = event => {
    if (!canceled && event.error !== 'canceled' && event.error !== 'interrupted') options.onError('Audio readback could not finish. Review the displayed quantities before confirming.');
  };
  window.speechSynthesis.speak(utterance);
  return { stop() { canceled = true; utterance.onend = null; utterance.onerror = null; window.speechSynthesis.cancel(); } };
}

function toBase64(bytes: Uint8Array): string {
  let binary = '';
  for (let i = 0; i < bytes.length; i++) binary += String.fromCharCode(bytes[i]);
  return btoa(binary);
}
function downsamplePCM(input: Float32Array, sampleRate: number): Uint8Array {
  const ratio = sampleRate / 16000;
  const output = new Int16Array(Math.floor(input.length / ratio));
  for (let i = 0; i < output.length; i++) {
    const begin = Math.floor(i * ratio), end = Math.min(input.length, Math.floor((i + 1) * ratio));
    let sum = 0;
    for (let j = begin; j < end; j++) sum += input[j];
    const value = Math.max(-1, Math.min(1, sum / Math.max(1, end - begin)));
    output[i] = Math.round(value * (value < 0 ? 32768 : 32767));
  }
  // Browsers currently run on little-endian hardware. Explicit DataView keeps wire format portable.
  const bytes = new Uint8Array(output.length * 2);
  const view = new DataView(bytes.buffer);
  output.forEach((value, index) => view.setInt16(index * 2, value, true));
  return bytes;
}

export type VoiceMetric = { name: string; value: number; scope: string; model?: string; provider?: string };
type NativeOptions = {
  receiptId: string; token: string; onReceipt: (receipt: Receipt) => void;
  onTranscript: (text: string) => void; onStatus: (status: string) => void;
  onError: (message: string) => void; onInterrupted: () => void;
  onMetrics?: (metric: VoiceMetric) => void;
  onReadbackState?: (state: 'speaking' | 'complete' | 'interrupted') => void;
  onTurnComplete?: () => void;
};

export class GeminiVoiceSession {
  private socket?: WebSocket;
  private stream?: MediaStream;
  private context?: AudioContext;
  private processor?: ScriptProcessorNode;
  private source?: MediaStreamAudioSourceNode;
  private silent?: GainNode;
  private playback: AudioBufferSourceNode[] = [];
  private nextPlaybackAt = 0;
  private stopped = false;
  private latestRevision = 0;
  private providerIdle = false;
  private requestedReadback: number | null = null;
  private readback: { token: string; revision: number; audioEnded: boolean } | null = null;
  constructor(private options: NativeOptions) {}

  async start(): Promise<void> {
    this.stopped = false;
    try {
      this.stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, channelCount: 1 } });
      if (this.stopped) { this.stream.getTracks().forEach(track => track.stop()); this.stream = undefined; return; }
      this.context = new AudioContext();
      await this.context.resume();
    } catch (error) {
      this.cleanupAudio();
      throw error;
    }
    const wsURL = new URL(`/api/voice/live/${encodeURIComponent(this.options.receiptId)}`, window.location.href);
    wsURL.protocol = wsURL.protocol === 'https:' ? 'wss:' : 'ws:';
    this.socket = new WebSocket(wsURL);
    this.options.onStatus('Connecting to Gemini Live…');
    this.socket.onopen = () => this.socket?.send(JSON.stringify({ type: 'auth', token: this.options.token }));
    this.socket.onerror = () => { this.options.onError('Native voice connection failed. Local transcript mode remains available.'); this.cleanupAudio(); };
    this.socket.onclose = () => { if (!this.stopped) this.options.onStatus('Gemini Live disconnected'); this.cleanupAudio(); };
    this.socket.onmessage = event => {
      if (this.stopped) return;
      let message: { type: string; [key: string]: unknown };
      try { message = JSON.parse(event.data); } catch { this.options.onError('Received an invalid voice message.'); return; }
      if (message.type === 'status') {
        this.options.onStatus(String(message.message));
        if (message.message === 'Gemini Live connected') this.startCapture();
      } else if (message.type === 'error') this.options.onError(String(message.message));
      else if (message.type === 'warning') this.options.onStatus(String(message.message));
      else if (message.type === 'transcript') { if (message.speaker === 'operator') this.providerIdle = false; this.options.onTranscript(`${message.speaker === 'assistant' ? 'DockSuno' : 'You'}: ${message.text}`); }
      else if (message.type === 'receipt') {
        const receipt = message.receipt as Receipt;
        if (receipt.id === this.options.receiptId && receipt.revision >= this.latestRevision) {
          if (this.readback && (receipt.revision !== this.readback.revision || receipt.readback?.token !== this.readback.token)) this.cancelReadback();
          this.latestRevision = receipt.revision;
          this.options.onReceipt(receipt);
        }
      } else if (message.type === 'metrics') {
        const metric = message as unknown as VoiceMetric;
        this.options.onMetrics?.(metric);
        if (metric.name === 'connection_to_first_audio_ms') this.options.onStatus(`Gemini Live connected · first audio ${Math.round(metric.value)} ms from connection`);
      }
      else if (message.type === 'interrupted') { this.providerIdle = false; this.cancelReadback(); this.cancelPlayback(); this.options.onInterrupted(); }
      else if (message.type === 'readback_start') {
        const receipt = message.receipt as Receipt;
        this.cancelPlayback();
        if (receipt.readback) this.readback = { token: receipt.readback.token, revision: receipt.revision, audioEnded: false };
        this.options.onReadbackState?.('speaking');
      } else if (message.type === 'readback_audio_end') {
        const pending = this.readback;
        if (pending && pending.token === message.token && pending.revision === message.revision) {
          pending.audioEnded = true;
          this.acknowledgeReadbackPlayback();
        }
      } else if (message.type === 'readback_complete') { this.readback = null; this.options.onReadbackState?.('complete'); }
      else if (message.type === 'readback_unverified') { this.cancelReadback(); this.options.onStatus(String(message.message)); }
      else if (message.type === 'turn_complete') {
        this.providerIdle = true;
        this.options.onTurnComplete?.();
        if (this.requestedReadback !== null) this.sendReadbackRequest();
      } else if (message.type === 'audio') { this.providerIdle = false; this.playAudio(String(message.data), Number(message.sample_rate || 24000)); }
    };
  }
  private startCapture(): void {
    if (!this.context || !this.stream || this.processor || this.stopped) return;
    this.source = this.context.createMediaStreamSource(this.stream);
    // A small zero-gain sink keeps processing alive without playing microphone audio.
    // ScriptProcessor is broadly supported for this prototype; an AudioWorklet is the production migration.
    this.processor = this.context.createScriptProcessor(4096, 1, 1);
    this.silent = this.context.createGain(); this.silent.gain.value = 0;
    this.processor.onaudioprocess = event => {
      if (this.socket?.readyState !== WebSocket.OPEN || !this.context) return;
      const bytes = downsamplePCM(event.inputBuffer.getChannelData(0), this.context.sampleRate);
      this.socket.send(JSON.stringify({ type: 'audio', data: toBase64(bytes) }));
    };
    this.source.connect(this.processor); this.processor.connect(this.silent); this.silent.connect(this.context.destination);
  }
  private playAudio(base64: string, sampleRate: number): void {
    if (!this.context || this.stopped) return;
    const raw = atob(base64), bytes = new Uint8Array(raw.length);
    for (let i = 0; i < raw.length; i++) bytes[i] = raw.charCodeAt(i);
    const view = new DataView(bytes.buffer);
    const audio = this.context.createBuffer(1, Math.floor(bytes.length / 2), sampleRate);
    const samples = audio.getChannelData(0);
    for (let i = 0; i < samples.length; i++) samples[i] = view.getInt16(i * 2, true) / 32768;
    const source = this.context.createBufferSource(); source.buffer = audio; source.connect(this.context.destination);
    const startAt = Math.max(this.context.currentTime, this.nextPlaybackAt);
    this.nextPlaybackAt = startAt + audio.duration;
    this.playback.push(source);
    source.onended = () => { this.playback = this.playback.filter(item => item !== source); source.disconnect(); this.acknowledgeReadbackPlayback(); };
    source.start(startAt);
  }
  requestReadback(expectedRevision: number): void {
    if (this.stopped || !Number.isInteger(expectedRevision)) return;
    this.requestedReadback = expectedRevision;
    if (this.providerIdle) this.sendReadbackRequest();
    else this.options.onStatus('Readback queued until the current Gemini response finishes');
  }
  private sendReadbackRequest(): void {
    if (!this.socket || this.socket.readyState !== WebSocket.OPEN || this.requestedReadback === null) return;
    const revision = this.requestedReadback;
    this.requestedReadback = null;
    this.providerIdle = false;
    this.cancelReadback(); this.cancelPlayback();
    this.socket.send(JSON.stringify({ type: 'readback', expected_revision: revision }));
  }
  private acknowledgeReadbackPlayback(): void {
    if (!this.readback?.audioEnded || this.playback.length || this.stopped || !this.socket || this.socket.readyState !== WebSocket.OPEN) return;
    this.socket.send(JSON.stringify({ type: 'readback_played', expected_revision: this.readback.revision, token: this.readback.token }));
    // Prevent repeated acknowledgements; the server emits readback_complete only after its revision/token check.
    this.readback.audioEnded = false;
  }
  private cancelReadback(): void {
    this.requestedReadback = null;
    if (this.readback) this.options.onReadbackState?.('interrupted');
    this.readback = null;
  }
  private cancelPlayback(): void {
    this.playback.forEach(source => { try { source.stop(); } catch { /* already ended */ } });
    this.playback = []; this.nextPlaybackAt = 0;
  }
  private cleanupAudio(): void {
    this.cancelReadback(); this.cancelPlayback();
    if (this.processor) { this.processor.onaudioprocess = null; this.processor.disconnect(); this.processor = undefined; }
    this.source?.disconnect(); this.silent?.disconnect();
    this.stream?.getTracks().forEach(track => track.stop()); this.stream = undefined;
    if (this.context && this.context.state !== 'closed') void this.context.close().catch(() => {});
    this.context = undefined;
  }
  sendText(text: string): void {
    if (this.socket && this.socket.readyState === WebSocket.OPEN) this.socket.send(JSON.stringify({ type: 'text', text }));
  }
  stop(): void {
    this.stopped = true;
    if (this.socket && this.socket.readyState === WebSocket.OPEN) this.socket.send(JSON.stringify({ type: 'end' }));
    this.socket?.close(); this.cleanupAudio(); this.options.onStatus('Native voice stopped');
  }
}
