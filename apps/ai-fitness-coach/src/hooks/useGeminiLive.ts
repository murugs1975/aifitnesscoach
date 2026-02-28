/**
 * React hook for managing a Gemini Live voice session.
 *
 * Handles connection lifecycle, audio capture/playback, auto-reconnect
 * on unexpected disconnects, and exposes transcript + status state for the UI.
 */

import { useState, useRef, useCallback, useEffect } from 'react';
import {
  GeminiLiveConnection,
  type GeminiLiveEvent,
} from '@/services/gemini-live-service';

export type GeminiLiveStatus =
  | 'disconnected'
  | 'connecting'
  | 'initializing'
  | 'connected'
  | 'error';

export interface TranscriptEntry {
  id: string;
  source: 'user' | 'assistant';
  text: string;
  timestamp: number;
}

const MAX_RECONNECT_ATTEMPTS = 5;
const RECONNECT_DELAY_MS = 1500;

export function useGeminiLive() {
  const [status, setStatus] = useState<GeminiLiveStatus>('disconnected');
  const [error, setError] = useState<string | null>(null);
  const [transcripts, setTranscripts] = useState<TranscriptEntry[]>([]);
  const [isAssistantSpeaking, setIsAssistantSpeaking] = useState(false);
  const [isReconnecting, setIsReconnecting] = useState(false);

  const connectionRef = useRef<GeminiLiveConnection | null>(null);
  const transcriptIdRef = useRef(0);

  // Accumulator refs for partial transcripts
  const currentInputRef = useRef('');
  const currentOutputRef = useRef('');

  // Auto-reconnect state
  const userIdRef = useRef<string>('');
  const intentionalDisconnectRef = useRef(false);
  const reconnectCountRef = useRef(0);
  const reconnectTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const addTranscript = useCallback((source: 'user' | 'assistant', text: string) => {
    if (!text.trim()) return;
    const id = `gl-${++transcriptIdRef.current}`;
    setTranscripts((prev) => [...prev, { id, source, text, timestamp: Date.now() }]);
  }, []);

  const handleEvent = useCallback(
    (event: GeminiLiveEvent) => {
      switch (event.type) {
        case 'status':
          if (event.status === 'initializing') setStatus('initializing');
          else if (event.status === 'connected') {
            setStatus('connected');
            setIsReconnecting(false);
            // Reset reconnect counter on successful connection
            reconnectCountRef.current = 0;
          }
          break;

        case 'transcript':
          if (event.source === 'input') {
            currentInputRef.current += event.text;
          } else {
            currentOutputRef.current += event.text;
          }
          break;

        case 'turn_complete':
          // Flush accumulated transcripts
          if (currentInputRef.current.trim()) {
            addTranscript('user', currentInputRef.current.trim());
            currentInputRef.current = '';
          }
          if (currentOutputRef.current.trim()) {
            addTranscript('assistant', currentOutputRef.current.trim());
            currentOutputRef.current = '';
          }
          setIsAssistantSpeaking(false);
          break;

        case 'interrupted':
          setIsAssistantSpeaking(false);
          // Flush any partial output
          if (currentOutputRef.current.trim()) {
            addTranscript('assistant', currentOutputRef.current.trim() + ' [interrupted]');
            currentOutputRef.current = '';
          }
          break;

        case 'tool_call':
          // Visual feedback that Gemini is looking up data
          addTranscript('assistant', `Looking up: ${event.functions.join(', ')}...`);
          break;

        case 'error':
          setError(event.message);
          if (event.code === 'DISABLED' || event.code === 'NO_API_KEY') {
            setStatus('error');
          }
          break;
      }
    },
    [addTranscript],
  );

  const handleAudio = useCallback(() => {
    // Audio is played by GeminiLiveConnection internally
    setIsAssistantSpeaking(true);
  }, []);

  /** Internal connect — does NOT clear transcripts (used for reconnect). */
  const connectInternal = useCallback(
    async (userId: string) => {
      if (connectionRef.current) {
        connectionRef.current.disconnect();
      }

      setStatus('connecting');
      setError(null);
      currentInputRef.current = '';
      currentOutputRef.current = '';

      const conn = new GeminiLiveConnection({
        onEvent: handleEvent,
        onAudio: handleAudio,
        onClose: () => {
          // This will be handled by handleClose below
          connectionRef.current = null;

          // Auto-reconnect if not intentional
          if (
            !intentionalDisconnectRef.current &&
            userIdRef.current &&
            reconnectCountRef.current < MAX_RECONNECT_ATTEMPTS
          ) {
            reconnectCountRef.current += 1;
            setIsReconnecting(true);
            setStatus('connecting');

            reconnectTimerRef.current = setTimeout(() => {
              connectInternal(userIdRef.current);
            }, RECONNECT_DELAY_MS);
          } else {
            setStatus('disconnected');
            setIsReconnecting(false);
          }
        },
      });
      connectionRef.current = conn;

      try {
        await conn.connect(userId);
        await conn.startAudioCapture();
        // Status will transition to 'connected' via the onEvent handler
      } catch (err) {
        const msg = err instanceof Error ? err.message : String(err);
        setError(msg);
        setStatus('error');
        conn.disconnect();
        connectionRef.current = null;
      }
    },
    [handleEvent, handleAudio],
  );

  /** Start a new Gemini Live voice session (clears transcripts). */
  const connect = useCallback(
    async (userId: string) => {
      intentionalDisconnectRef.current = false;
      reconnectCountRef.current = 0;
      userIdRef.current = userId;
      setTranscripts([]);
      await connectInternal(userId);
    },
    [connectInternal],
  );

  /** End the Gemini Live session. */
  const disconnect = useCallback(() => {
    intentionalDisconnectRef.current = true;
    userIdRef.current = '';
    if (reconnectTimerRef.current) {
      clearTimeout(reconnectTimerRef.current);
      reconnectTimerRef.current = null;
    }
    connectionRef.current?.disconnect();
    connectionRef.current = null;
    setStatus('disconnected');
    setIsReconnecting(false);
  }, []);

  /** Send a text message while in a live session. */
  const sendText = useCallback((text: string) => {
    connectionRef.current?.sendText(text);
    addTranscript('user', text);
  }, [addTranscript]);

  /**
   * Extract savable turn pairs from transcripts.
   * Filters out tool_call "Looking up:" entries and pairs user/assistant messages.
   */
  const getSavableTurns = useCallback((): { user_text: string; assistant_text: string }[] => {
    const filtered = transcripts.filter(
      (t) => !t.text.startsWith('Looking up:')
    );

    const turns: { user_text: string; assistant_text: string }[] = [];
    let i = 0;
    while (i < filtered.length) {
      const userEntry = filtered[i];
      if (userEntry && userEntry.source === 'user') {
        // Find the next assistant entry
        const assistantEntry = filtered[i + 1];
        if (assistantEntry && assistantEntry.source === 'assistant') {
          turns.push({
            user_text: userEntry.text,
            assistant_text: assistantEntry.text,
          });
          i += 2;
        } else {
          // User entry without paired assistant — skip
          i += 1;
        }
      } else {
        // Skip unpaired assistant entries
        i += 1;
      }
    }
    return turns;
  }, [transcripts]);

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      intentionalDisconnectRef.current = true;
      if (reconnectTimerRef.current) {
        clearTimeout(reconnectTimerRef.current);
      }
      connectionRef.current?.disconnect();
    };
  }, []);

  return {
    status,
    error,
    transcripts,
    isAssistantSpeaking,
    isReconnecting,
    connect,
    disconnect,
    sendText,
    getSavableTurns,
  };
}
