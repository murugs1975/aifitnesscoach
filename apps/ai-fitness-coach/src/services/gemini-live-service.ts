/**
 * Gemini Live API WebSocket Service
 *
 * Manages the WebSocket connection between the browser and our backend
 * proxy (voice-service /voice/gemini-live), which in turn talks to
 * Google's Gemini Multimodal Live API.
 *
 * Audio format:
 *   - Capture: PCM 16-bit, 16 kHz, mono → sent as binary frames
 *   - Playback: PCM 16-bit, 24 kHz, mono ← received as binary frames
 */

import { auth } from '@/config/firebase';

// Use WebSocket-compatible base — strip /api suffix and switch protocol
function getWsBaseUrl(): string {
  const httpBase = import.meta.env.VITE_API_BASE_URL || '/api';

  // Absolute URL
  if (httpBase.startsWith('http')) {
    return httpBase.replace(/^http/, 'ws').replace(/\/api\/?$/, '');
  }

  // Relative — build from window.location
  const proto = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
  return `${proto}//${window.location.host}`;
}

export type GeminiLiveEvent =
  | { type: 'status'; status: string; session_id?: string; message?: string }
  | { type: 'transcript'; text: string; source: 'input' | 'output' }
  | { type: 'tool_call'; functions: string[] }
  | { type: 'interrupted' }
  | { type: 'turn_complete' }
  | { type: 'error'; code?: string; message: string };

export interface GeminiLiveCallbacks {
  onEvent: (event: GeminiLiveEvent) => void;
  onAudio: (pcmData: ArrayBuffer) => void;
  onClose: () => void;
}

export class GeminiLiveConnection {
  private ws: WebSocket | null = null;
  private callbacks: GeminiLiveCallbacks;
  private audioContext: AudioContext | null = null;
  private mediaStream: MediaStream | null = null;
  private playbackCtx: AudioContext | null = null;
  private playbackQueue: ArrayBuffer[] = [];
  private isPlaying = false;

  constructor(callbacks: GeminiLiveCallbacks) {
    this.callbacks = callbacks;
  }

  /** Open WebSocket and start audio capture. */
  async connect(userId: string): Promise<void> {
    const token = await auth.currentUser?.getIdToken();
    if (!token) throw new Error('Not authenticated');

    const wsBase = getWsBaseUrl();
    const url = `${wsBase}/api/v1/voice/gemini-live?token=${encodeURIComponent(token)}&user_id=${encodeURIComponent(userId)}`;

    return new Promise<void>((resolve, reject) => {
      const ws = new WebSocket(url);
      ws.binaryType = 'arraybuffer';
      this.ws = ws;

      ws.onopen = () => {
        resolve();
      };

      ws.onmessage = (event) => {
        if (event.data instanceof ArrayBuffer) {
          // Binary: PCM audio from Gemini
          this.callbacks.onAudio(event.data);
          this.enqueuePlayback(event.data);
        } else {
          // JSON text event
          try {
            const data = JSON.parse(event.data) as GeminiLiveEvent;
            this.callbacks.onEvent(data);

            // If interrupted, flush playback queue
            if (data.type === 'interrupted') {
              this.flushPlayback();
            }
          } catch {
            console.warn('[GeminiLive] Non-JSON message:', event.data);
          }
        }
      };

      ws.onerror = (err) => {
        console.error('[GeminiLive] WebSocket error:', err);
        reject(new Error('WebSocket connection failed'));
      };

      ws.onclose = () => {
        this.callbacks.onClose();
        this.cleanup();
      };
    });
  }

  /** Start capturing microphone audio and streaming to Gemini. */
  async startAudioCapture(): Promise<void> {
    // Request mic access
    this.mediaStream = await navigator.mediaDevices.getUserMedia({
      audio: {
        sampleRate: 16000,
        channelCount: 1,
        echoCancellation: true,
        noiseSuppression: true,
      },
    });

    // Create AudioContext at 16 kHz for capture
    this.audioContext = new AudioContext({ sampleRate: 16000 });
    const source = this.audioContext.createMediaStreamSource(this.mediaStream);

    // Use ScriptProcessor for PCM extraction (AudioWorklet not needed for simplicity)
    const processor = this.audioContext.createScriptProcessor(4096, 1, 1);
    processor.onaudioprocess = (event) => {
      if (!this.ws || this.ws.readyState !== WebSocket.OPEN) return;
      const inputData = event.inputBuffer.getChannelData(0);
      // Convert Float32 [-1,1] to Int16 PCM
      const pcm = new Int16Array(inputData.length);
      for (let i = 0; i < inputData.length; i++) {
        const sample = inputData[i] ?? 0;
        const s = Math.max(-1, Math.min(1, sample));
        pcm[i] = s < 0 ? s * 0x8000 : s * 0x7fff;
      }
      this.ws.send(pcm.buffer);
    };

    source.connect(processor);
    processor.connect(this.audioContext.destination);
  }

  /** Send a text message to Gemini (non-audio). */
  sendText(text: string): void {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify({ type: 'text', text }));
    }
  }

  /** Stop session. */
  disconnect(): void {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      try {
        this.ws.send(JSON.stringify({ type: 'control', action: 'stop' }));
      } catch { /* ignore */ }
      this.ws.close();
    }
    this.cleanup();
  }

  get isConnected(): boolean {
    return this.ws !== null && this.ws.readyState === WebSocket.OPEN;
  }

  // ── Audio Playback ──────────────────────────────────────────────────

  private enqueuePlayback(pcmBuffer: ArrayBuffer): void {
    this.playbackQueue.push(pcmBuffer);
    if (!this.isPlaying) {
      this.processPlaybackQueue();
    }
  }

  private async processPlaybackQueue(): Promise<void> {
    if (this.playbackQueue.length === 0) {
      this.isPlaying = false;
      return;
    }

    this.isPlaying = true;

    // Initialise playback context at 24 kHz (Gemini output rate)
    if (!this.playbackCtx || this.playbackCtx.state === 'closed') {
      this.playbackCtx = new AudioContext({ sampleRate: 24000 });
    }
    if (this.playbackCtx.state === 'suspended') {
      await this.playbackCtx.resume();
    }

    // Combine all queued chunks into one buffer
    const chunks = this.playbackQueue.splice(0);
    const totalSamples = chunks.reduce((n, c) => n + c.byteLength / 2, 0);
    const combined = new Float32Array(totalSamples);
    let offset = 0;
    for (const chunk of chunks) {
      const int16 = new Int16Array(chunk);
      for (let i = 0; i < int16.length; i++) {
        combined[offset++] = (int16[i] ?? 0) / 0x7fff;
      }
    }

    const audioBuffer = this.playbackCtx.createBuffer(1, combined.length, 24000);
    audioBuffer.getChannelData(0).set(combined);

    const source = this.playbackCtx.createBufferSource();
    source.buffer = audioBuffer;
    source.connect(this.playbackCtx.destination);
    source.onended = () => {
      this.processPlaybackQueue();
    };
    source.start();
  }

  private flushPlayback(): void {
    this.playbackQueue = [];
    this.isPlaying = false;
    // Stop any playing source by closing context
    if (this.playbackCtx && this.playbackCtx.state !== 'closed') {
      this.playbackCtx.close().catch(() => {});
      this.playbackCtx = null;
    }
  }

  private cleanup(): void {
    // Stop mic
    if (this.mediaStream) {
      this.mediaStream.getTracks().forEach((t) => t.stop());
      this.mediaStream = null;
    }
    if (this.audioContext && this.audioContext.state !== 'closed') {
      this.audioContext.close().catch(() => {});
      this.audioContext = null;
    }
    // Stop playback
    this.flushPlayback();
    this.ws = null;
  }
}
