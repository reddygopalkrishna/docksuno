// @vitest-environment jsdom
import { afterEach, describe, expect, it, vi } from 'vitest';
import { GeminiVoiceSession, NativeTranscriptBuffer, speakReadback, startBrowserRecognition } from './voice';
import { SESSION_EXPIRED_EVENT } from './api';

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
  it('authenticates a cookie session with CSRF and stops capture when the session is rejected',async()=>{
    const stopTrack=vi.fn();
    Object.defineProperty(navigator,'mediaDevices',{configurable:true,value:{getUserMedia:async()=>({getTracks:()=>[{stop:stopTrack}]})}});
    class Audio {state='running';resume=vi.fn().mockResolvedValue(undefined);close=vi.fn().mockResolvedValue(undefined)}
    let socket:any;
    class Socket {static OPEN=1;readyState=1;onopen:any;onerror:any;onclose:any;onmessage:any;send=vi.fn();close=vi.fn();constructor(){socket=this}}
    vi.stubGlobal('AudioContext',Audio);vi.stubGlobal('WebSocket',Socket);
    const expired=vi.fn();window.addEventListener(SESSION_EXPIRED_EVENT,expired);
    const voice=new GeminiVoiceSession({...callbacks(),csrfToken:'csrf-session',locale:'en-IN'});
    await voice.start();socket.onopen();
    expect(JSON.parse(socket.send.mock.calls[0][0])).toEqual({type:'auth',csrf_token:'csrf-session',locale:'en-IN'});
    socket.onmessage({data:JSON.stringify({type:'error',code:'auth_required',message:'Sign in again'})});
    expect(expired).toHaveBeenCalledOnce();expect(stopTrack).toHaveBeenCalledOnce();expect(socket.close).toHaveBeenCalledOnce();
    window.removeEventListener(SESSION_EXPIRED_EVENT,expired);
  });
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
    const opts = callbacks(), voice = new GeminiVoiceSession({ ...opts, locale: 'kn-IN' });
    await voice.start();
    socket.onopen();
    expect(JSON.parse(socket.send.mock.calls[0][0])).toEqual({ type: 'auth', token: 'operator-demo', locale: 'kn-IN' });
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

it('retries a busy native readback on the next turn and acknowledges playback exactly once', async () => {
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
  receive({ type: 'turn_complete' });
  voice.requestReadback(3);
  expect(socket.send).toHaveBeenCalledTimes(1); // No duplicate while awaiting the server's acknowledgement.
  receive({ type: 'warning', code: 'readback_busy', message: 'Wait for the current Gemini response to finish.' });
  expect(socket.send).toHaveBeenCalledTimes(1);
  receive({ type: 'turn_complete' });
  expect(JSON.parse(socket.send.mock.calls[1][0])).toEqual({ type: 'readback', expected_revision: 3 });
  receive({ type: 'turn_complete' });
  expect(socket.send).toHaveBeenCalledTimes(2);
  receive({ type: 'readback_start', receipt: { id: 'r1', revision: 3, readback: { token: 'native3' } } });
  receive({ type: 'audio', data: 'AAA=', sample_rate: 24000 });
  receive({ type: 'readback_audio_end', token: 'native3', revision: 3 });
  expect(socket.send).toHaveBeenCalledTimes(2);
  sources[0].onended();
  expect(JSON.parse(socket.send.mock.calls[2][0])).toEqual({ type: 'readback_played', expected_revision: 3, token: 'native3' });
  receive({ type: 'readback_start', receipt: { id: 'r1', revision: 3, readback: { token: 'native3' } } });
  receive({ type: 'readback_audio_end', token: 'native3', revision: 3 });
  receive({ type: 'turn_complete' });
  sources[0].onended();
  expect(socket.send).toHaveBeenCalledTimes(3);
  expect(opts.onReadbackState).not.toHaveBeenCalledWith('complete');
  receive({ type: 'readback_complete', revision: 3 });
  expect(opts.onReadbackState).toHaveBeenCalledWith('complete');
  voice.stop();
});

describe('native readback retry boundaries', () => {
  async function setup() {
    Object.defineProperty(navigator, 'mediaDevices', { configurable: true, value: { getUserMedia: async () => ({ getTracks: () => [{ stop: vi.fn() }] }) } });
    class Audio { state = 'running'; resume = vi.fn().mockResolvedValue(undefined); close = vi.fn().mockResolvedValue(undefined); }
    let socket: any;
    class Socket { static OPEN = 1; readyState = 1; onopen: any; onerror: any; onclose: any; onmessage: any; send = vi.fn(); close = vi.fn(); constructor() { socket = this; } }
    vi.stubGlobal('AudioContext', Audio); vi.stubGlobal('WebSocket', Socket);
    const opts = { ...callbacks(), onReadbackState: vi.fn() }, voice = new GeminiVoiceSession(opts);
    await voice.start();
    return { voice, opts, socket, receive: (message: unknown) => socket.onmessage({ data: JSON.stringify(message) }) };
  }

  it('caps busy retries at three sends and requires a new explicit request', async () => {
    const { voice, opts, socket, receive } = await setup();
    voice.requestReadback(3);
    for (let attempt = 0; attempt < 3; attempt++) {
      receive({ type: 'turn_complete' });
      expect(socket.send).toHaveBeenCalledTimes(attempt + 1);
      receive({ type: 'warning', code: 'readback_busy', message: 'Busy' });
    }
    expect(opts.onStatus).toHaveBeenLastCalledWith('Gemini is still responding. Wait for it to finish, then tap Read back counts again.');
    receive({ type: 'turn_complete' });
    expect(socket.send).toHaveBeenCalledTimes(3);
    expect(opts.onReadbackState).not.toHaveBeenCalled();
    voice.requestReadback(3);
    expect(socket.send).toHaveBeenCalledTimes(4);
    voice.stop();
  });

  it.each(['interrupted', 'receipt', 'stopped'])('discards the queued retry after %s', async (event) => {
    const { voice, opts, socket, receive } = await setup();
    voice.requestReadback(3);
    receive({ type: 'turn_complete' });
    receive({ type: 'warning', code: 'readback_busy', message: 'Busy' });
    if (event === 'stopped') voice.stop();
    else if (event === 'receipt') receive({ type: 'receipt', receipt: { id: 'r1', revision: 4 } });
    else receive({ type: 'interrupted' });
    receive({ type: 'turn_complete' });
    const readbackRequests = socket.send.mock.calls.map((call: string[]) => JSON.parse(call[0])).filter((message: { type: string }) => message.type === 'readback');
    expect(readbackRequests).toHaveLength(1);
    expect(opts.onReadbackState).not.toHaveBeenCalledWith('complete');
    if (event !== 'stopped') voice.stop();
  });
});


describe('native transcript continuity', () => {
  it('accumulates deltas and replaces them with the finished full segment once', () => {
    const transcript = new NativeTranscriptBuffer();
    expect(transcript.append('operator', 'Tea ')).toBe('You: Tea');
    expect(transcript.append('operator', '98 received ')).toBe('You: Tea 98 received');
    expect(transcript.append('operator', 'five damaged')).toBe('You: Tea 98 received five damaged');
    expect(transcript.append('operator', 'Tea 98 received five damaged.', true)).toBe('You: Tea 98 received five damaged.');
    transcript.append('operator', ' Biscuits 40');
    expect(transcript.append('operator', 'Biscuits 40 received zero damaged.', true)).toBe('You: Tea 98 received five damaged. Biscuits 40 received zero damaged.');
  });

  it('keeps simultaneous speakers independent and preserves later correction turns', () => {
    const transcript = new NativeTranscriptBuffer();
    transcript.append('operator', 'టీ ');
    transcript.append('assistant', 'I heard ');
    transcript.append('operator', '98 వచ్చాయి');
    transcript.append('assistant', '98 received.');
    transcript.append('operator', 'టీ 98 వచ్చాయి, రెండు damaged.', true);
    expect(transcript.append('assistant', 'I heard 98 received.', true)).toBe('You: టీ 98 వచ్చాయి, రెండు damaged.\nDockSuno: I heard 98 received.');
    transcript.endTurn();
    expect(transcript.append('operator', 'Wait, three damaged.', true)).toBe('You: టీ 98 వచ్చాయి, రెండు damaged.\nDockSuno: I heard 98 received.\nYou: Wait, three damaged.');
    transcript.reset();
    expect(transcript.append('operator', 'New delivery.', true)).toBe('You: New delivery.');
  });

  it('delivers full accumulated conversation through the websocket callback', async () => {
    Object.defineProperty(navigator, 'mediaDevices', { configurable: true, value: { getUserMedia: async () => ({ getTracks: () => [{ stop: vi.fn() }] }) } });
    class Audio { state = 'running'; resume = vi.fn().mockResolvedValue(undefined); close = vi.fn().mockResolvedValue(undefined); }
    let socket: any;
    class Socket { static OPEN = 1; readyState = 1; onopen: any; onerror: any; onclose: any; onmessage: any; send = vi.fn(); close = vi.fn(); constructor() { socket = this; } }
    vi.stubGlobal('AudioContext', Audio); vi.stubGlobal('WebSocket', Socket);
    const opts = callbacks(), voice = new GeminiVoiceSession(opts);
    await voice.start();
    const receive = (message: unknown) => socket.onmessage({ data: JSON.stringify(message) });
    receive({ type: 'transcript', speaker: 'operator', text: 'Tea 98 ', finished: false });
    receive({ type: 'transcript', speaker: 'operator', text: 'received, 2 damaged.', finished: false });
    receive({ type: 'transcript', speaker: 'operator', text: 'Tea 98 received, 2 damaged.', finished: true });
    receive({ type: 'transcript', speaker: 'assistant', text: 'Saved ', finished: false });
    receive({ type: 'transcript', speaker: 'assistant', text: 'revision 2.', finished: false });
    receive({ type: 'transcript', speaker: 'assistant', text: 'Saved revision 2.', finished: true });
    expect(opts.onTranscript).toHaveBeenLastCalledWith('You: Tea 98 received, 2 damaged.\nDockSuno: Saved revision 2.');
    receive({ type: 'turn_complete' });
    receive({ type: 'transcript', speaker: 'operator', text: 'Correction, three damaged.', finished: true });
    expect(opts.onTranscript).toHaveBeenLastCalledWith('You: Tea 98 received, 2 damaged.\nDockSuno: Saved revision 2.\nYou: Correction, three damaged.');
    voice.stop();
  });
});

describe('microphone readiness cues', () => {
  it('does not mark browser recognition ready before its start event or after cancellation', () => {
    let instance: any;
    class Recognition { onstart: any; onresult: any; onerror: any; onend: any; start() {} abort = vi.fn(); constructor() { instance = this; } }
    vi.stubGlobal('SpeechRecognition', Recognition);
    const onReady = vi.fn();
    const session = startBrowserRecognition({ language: 'en-IN', onTranscript: vi.fn(), onError: vi.fn(), onReady });
    expect(onReady).not.toHaveBeenCalled();
    const delayed = instance.onstart;
    instance.onstart();
    expect(onReady).toHaveBeenCalledOnce();
    session.stop();delayed();
    expect(onReady).toHaveBeenCalledOnce();
  });

  it('captures for barge-in at connection but cues ready only after the greeting audio actually ends', async () => {
    Object.defineProperty(navigator, 'mediaDevices', { configurable: true, value: { getUserMedia: async () => ({ getTracks: () => [{ stop: vi.fn() }] }) } });
    const captureStarted = vi.fn(), sources: any[] = [];
    class Audio {
      state = 'running'; currentTime = 0; destination = {};
      resume = vi.fn().mockResolvedValue(undefined); close = vi.fn().mockResolvedValue(undefined);
      createMediaStreamSource() { return { connect: captureStarted, disconnect: vi.fn() }; }
      createScriptProcessor() { return { onaudioprocess: null, connect: vi.fn(), disconnect: vi.fn() }; }
      createGain() { return { gain: { value: 1 }, connect: vi.fn(), disconnect: vi.fn() }; }
      createBuffer(_channels: number, length: number, rate: number) { return { duration: length / rate, getChannelData: () => new Float32Array(length) }; }
      createBufferSource() { const source = { buffer: null, connect: vi.fn(), disconnect: vi.fn(), start: vi.fn(), stop: vi.fn(), onended: null }; sources.push(source); return source; }
    }
    let socket: any;
    class Socket { static OPEN = 1; readyState = 1; onopen: any; onerror: any; onclose: any; onmessage: any; send = vi.fn(); close = vi.fn(); constructor() { socket = this; } }
    vi.stubGlobal('AudioContext', Audio); vi.stubGlobal('WebSocket', Socket);
    const opts = callbacks(), voice = new GeminiVoiceSession(opts);
    await voice.start();
    const receive = (message: unknown) => socket.onmessage({ data: JSON.stringify(message) });
    expect(opts.onStatus).toHaveBeenCalledWith('Requesting microphone access…');
    expect(captureStarted).not.toHaveBeenCalled();
    expect(opts.onStatus).not.toHaveBeenCalledWith('Ready for your counts');
    receive({ type: 'status', message: 'Gemini Live connected' });
    expect(captureStarted).toHaveBeenCalledOnce();
    expect(opts.onStatus).toHaveBeenCalledWith('Gemini Live connected');
    expect(opts.onStatus).not.toHaveBeenCalledWith('Ready for your counts');
    receive({ type: 'audio', data: 'AAA=', sample_rate: 24000 });
    receive({ type: 'turn_complete' });
    expect(opts.onStatus).not.toHaveBeenCalledWith('Ready for your counts');
    sources[0].onended();
    expect(opts.onStatus).toHaveBeenLastCalledWith('Ready for your counts');
    receive({ type: 'turn_complete' });
    expect(opts.onStatus.mock.calls.filter(call => call[0] === 'Ready for your counts')).toHaveLength(1);
    voice.stop();
  });

  it('does not announce a connection as ready when microphone capture cannot start', async () => {
    Object.defineProperty(navigator, 'mediaDevices', { configurable: true, value: { getUserMedia: async () => ({ getTracks: () => [{ stop: vi.fn() }] }) } });
    class Audio { state = 'running'; resume = vi.fn().mockResolvedValue(undefined); close = vi.fn().mockResolvedValue(undefined); createMediaStreamSource() { throw new Error('Device lost'); } }
    let socket: any;
    class Socket { static OPEN = 1; readyState = 1; onopen: any; onerror: any; onclose: any; onmessage: any; send = vi.fn(); close = vi.fn(); constructor() { socket = this; } }
    vi.stubGlobal('AudioContext', Audio); vi.stubGlobal('WebSocket', Socket);
    const opts = callbacks(), voice = new GeminiVoiceSession(opts);
    await voice.start();
    socket.onmessage({ data: JSON.stringify({ type: 'status', message: 'Gemini Live connected' }) });
    expect(opts.onError).toHaveBeenCalledWith('The microphone could not begin streaming. Stop voice and try again, or enter the counts.');
    expect(opts.onStatus).not.toHaveBeenCalledWith('Gemini Live connected');
    expect(opts.onStatus).not.toHaveBeenCalledWith('Ready for your counts');
    voice.stop();
  });
});
