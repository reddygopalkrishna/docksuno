// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from 'vitest';
import { GeminiVoiceSession, speakReadback, startBrowserRecognition } from './voice';

const callbacks = () => ({ receiptId: 'r1', token: 'operator-demo', onReceipt: vi.fn(), onTranscript: vi.fn(), onStatus: vi.fn(), onError: vi.fn(), onInterrupted: vi.fn(), onMetrics: vi.fn() });
afterEach(() => { vi.unstubAllGlobals(); vi.restoreAllMocks(); });

describe('browser voice cancellation', () => {
  it('discards delayed recognition after stopping instead of editing a later receipt', () => {
    let instance: any;
    class Recognition { onresult: any; onerror: any; onend: any; start() {} abort = vi.fn(); constructor() { instance = this; } }
    vi.stubGlobal('SpeechRecognition', Recognition);
    const onTranscript = vi.fn();
    const session = startBrowserRecognition({ language: 'en-IN', onTranscript, onError: vi.fn() });
    const delayed = instance.onresult;
    session.stop();
    delayed({ resultIndex: 0, results: [{ isFinal: true, 0: { transcript: 'Tea 98 received 2 damaged' } }] });
    expect(onTranscript).not.toHaveBeenCalled();
    expect(instance.abort).toHaveBeenCalledOnce();
  });

  it('never completes a canceled spoken readback', () => {
    let utterance: any;
    class Utterance { onend: any; onerror: any; constructor(public text: string) { utterance = this; } }
    vi.stubGlobal('SpeechSynthesisUtterance', Utterance);
    vi.stubGlobal('speechSynthesis', { cancel: vi.fn(), speak: vi.fn() });
    const onComplete = vi.fn();
    const player = speakReadback('96 saleable, two quarantined.', { onComplete, onError: vi.fn() });
    const delayed = utterance.onend;
    player.stop(); delayed();
    expect(onComplete).not.toHaveBeenCalled();
  });
});

describe('native voice resource lifecycle', () => {
  it('releases a microphone granted after the user already stopped', async () => {
    let resolveMedia!: (stream: any) => void;
    const stop = vi.fn();
    Object.defineProperty(navigator, 'mediaDevices', { configurable: true, value: { getUserMedia: () => new Promise(resolve => { resolveMedia = resolve; }) } });
    const socket = vi.fn(); vi.stubGlobal('WebSocket', socket);
    const voice = new GeminiVoiceSession(callbacks());
    const pending = voice.start(); voice.stop();
    resolveMedia({ getTracks: () => [{ stop }] });
    await pending;
    expect(stop).toHaveBeenCalledOnce();
    expect(socket).not.toHaveBeenCalled();
  });

  it('shows real metrics, ignores older receipt events, and cleans up on stop', async () => {
    const stopTrack = vi.fn(), closeAudio = vi.fn().mockResolvedValue(undefined);
    Object.defineProperty(navigator, 'mediaDevices', { configurable: true, value: { getUserMedia: async () => ({ getTracks: () => [{ stop: stopTrack }] }) } });
    class Audio { state = 'running'; resume = vi.fn().mockResolvedValue(undefined); close = closeAudio; }
    let socket: any;
    class Socket { static OPEN = 1; readyState = 1; onopen: any; onerror: any; onclose: any; onmessage: any; send = vi.fn(); close = vi.fn(); constructor() { socket = this; } }
    vi.stubGlobal('AudioContext', Audio); vi.stubGlobal('WebSocket', Socket);
    const opts = callbacks(), voice = new GeminiVoiceSession(opts);
    await voice.start();
    socket.onmessage({ data: JSON.stringify({ type: 'metrics', name: 'connection_to_first_audio_ms', value: 321.2, scope: 'session_greeting' }) });
    socket.onmessage({ data: JSON.stringify({ type: 'receipt', receipt: { id: 'r1', revision: 3 } }) });
    socket.onmessage({ data: JSON.stringify({ type: 'receipt', receipt: { id: 'r1', revision: 2 } }) });
    expect(opts.onMetrics).toHaveBeenCalledOnce();
    expect(opts.onStatus).toHaveBeenCalledWith('Gemini Live connected · first audio 321 ms from connection');
    expect(opts.onReceipt).toHaveBeenCalledTimes(1);
    voice.stop();
    expect(stopTrack).toHaveBeenCalledOnce(); expect(closeAudio).toHaveBeenCalledOnce(); expect(socket.close).toHaveBeenCalledOnce();
  });
});

it('acknowledges native readback only after the last scheduled audio source ends', async () => {
  const stopTrack = vi.fn();
  Object.defineProperty(navigator, 'mediaDevices', { configurable: true, value: { getUserMedia: async () => ({ getTracks: () => [{ stop: stopTrack }] }) } });
  const sources: any[] = [];
  class Audio {
    state = 'running'; currentTime = 0; destination = {};
    resume = vi.fn().mockResolvedValue(undefined); close = vi.fn().mockResolvedValue(undefined);
    createBuffer(_channels: number, length: number, rate: number) { return { duration: length / rate, getChannelData: () => new Float32Array(length) }; }
    createBufferSource() { const source = { buffer: null, connect: vi.fn(), disconnect: vi.fn(), start: vi.fn(), stop: vi.fn(), onended: null }; sources.push(source); return source; }
  }
  let socket: any;
  class Socket { static OPEN = 1; readyState = 1; onopen: any; onerror: any; onclose: any; onmessage: any; send = vi.fn(); close = vi.fn(); constructor() { socket = this; } }
  vi.stubGlobal('AudioContext', Audio); vi.stubGlobal('WebSocket', Socket);
  const opts = { ...callbacks(), onReadbackState: vi.fn() }, voice = new GeminiVoiceSession(opts);
  await voice.start();
  const receive = (message: unknown) => socket.onmessage({ data: JSON.stringify(message) });
  voice.requestReadback(3);
  expect(socket.send).not.toHaveBeenCalled(); // Queued until the initial provider turn completes.
  receive({ type: 'turn_complete' });
  expect(JSON.parse(socket.send.mock.calls[0][0])).toEqual({ type: 'readback', expected_revision: 3 });
  receive({ type: 'readback_start', receipt: { id: 'r1', revision: 3, readback: { token: 'native3' } } });
  receive({ type: 'audio', data: 'AAA=', sample_rate: 24000 });
  receive({ type: 'readback_audio_end', token: 'native3', revision: 3 });
  expect(socket.send).toHaveBeenCalledTimes(1);
  sources[0].onended();
  expect(JSON.parse(socket.send.mock.calls[1][0])).toEqual({ type: 'readback_played', expected_revision: 3, token: 'native3' });
  expect(opts.onReadbackState).not.toHaveBeenCalledWith('complete');
  receive({ type: 'readback_complete', revision: 3 });
  expect(opts.onReadbackState).toHaveBeenCalledWith('complete');
  voice.stop();
});
