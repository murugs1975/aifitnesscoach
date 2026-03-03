import axios from 'axios';
import { auth } from '@/config/firebase';
import { getApiBaseUrl } from './api-config';

const API_BASE_URL = getApiBaseUrl();

async function getAuthHeaders(): Promise<Record<string, string>> {
  try {
    const token = await auth.currentUser?.getIdToken();
    const headers: Record<string, string> = {};
    if (token) {
      headers['Authorization'] = `Bearer ${token}`;
    }
    return headers;
  } catch {
    return {};
  }
}

export interface TranscribeResult {
  request_id: string;
  transcript: string;
  confidence: number;
  language_code: string;
  duration_seconds?: number;
  audio_id?: string;
}

export interface SynthesizeResult {
  blob: Blob;
  audioId: string;
}

export const voiceService = {
  async transcribe(audioBlob: Blob, languageCode: string = 'en-US', userId?: string): Promise<TranscribeResult> {
    const formData = new FormData();
    formData.append('audio', audioBlob, 'recording.webm');
    formData.append('language_code', languageCode);
    formData.append('enable_automatic_punctuation', 'true');
    if (userId) {
      formData.append('user_id', userId);
    }

    const headers = await getAuthHeaders();
    const response = await axios.post(`${API_BASE_URL}/voice/transcribe`, formData, {
      headers: {
        ...headers,
        'Content-Type': 'multipart/form-data',
      },
      timeout: 30000,
    });
    return response.data;
  },

  async synthesize(text: string, userId?: string): Promise<SynthesizeResult> {
    const headers = await getAuthHeaders();
    const url = userId
      ? `${API_BASE_URL}/voice/synthesize?user_id=${encodeURIComponent(userId)}`
      : `${API_BASE_URL}/voice/synthesize`;
    const response = await axios.post(
      url,
      { text },
      {
        headers: {
          ...headers,
          'Content-Type': 'application/json',
        },
        responseType: 'blob',
        timeout: 30000,
      },
    );
    const audioId = response.headers?.['x-audio-id'] || '';
    return { blob: response.data, audioId };
  },

  /** Build URL for audio playback from GCS storage. */
  getAudioUrl(audioId: string, userId: string, audioType: 'input' | 'output' = 'input'): string {
    return `${API_BASE_URL}/voice/audio/${audioId}?user_id=${encodeURIComponent(userId)}&audio_type=${audioType}`;
  },
};
