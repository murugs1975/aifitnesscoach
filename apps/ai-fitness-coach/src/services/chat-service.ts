import { apiClient } from './api-client';
import { auth } from '@/config/firebase';
import { getApiBaseUrl } from './api-config';
import type {
  ChatResponse,
  ConversationHistoryResponse,
  ConversationMessagesResponse,
  PipelineExplanation,
  SaveToPlanResponse,
  SuggestionsResponse,
  Recommendation,
} from '@/types/chat';

const API_BASE_URL = getApiBaseUrl();

export const chatService = {
  async sendMessage(
    userId: string,
    message: string,
    conversationId?: string,
    contentType: string = 'text',
    inputAudioId?: string,
  ): Promise<ChatResponse> {
    return apiClient.post(`/chat/${userId}/message`, {
      message,
      conversation_id: conversationId || undefined,
      content_type: contentType,
      input_audio_id: inputAudioId || undefined,
    });
  },

  async getHistory(
    userId: string,
    limit: number = 20,
    offset: number = 0,
  ): Promise<ConversationHistoryResponse> {
    return apiClient.get(`/chat/${userId}/history`, {
      params: { limit, offset },
    });
  },

  async getConversationMessages(
    userId: string,
    conversationId: string,
    limit: number = 50,
  ): Promise<ConversationMessagesResponse> {
    return apiClient.get(`/chat/${userId}/conversations/${conversationId}/messages`, {
      params: { limit },
    });
  },

  async getRecommendations(
    userId: string,
    conversationId?: string,
    status?: string,
  ): Promise<Recommendation[]> {
    return apiClient.get(`/chat/${userId}/recommendations`, {
      params: {
        conversation_id: conversationId || undefined,
        status: status || undefined,
      },
    });
  },

  async updateRecommendationStatus(
    userId: string,
    recommendationId: string,
    status: string,
  ): Promise<Recommendation> {
    return apiClient.put(`/chat/${userId}/recommendations/${recommendationId}`, { status });
  },

  async getSuggestions(
    userId: string,
    category?: string,
  ): Promise<SuggestionsResponse> {
    return apiClient.get(`/chat/${userId}/suggestions`, {
      params: { category: category || undefined },
    });
  },

  async getMessageExplanation(
    userId: string,
    messageId: string,
  ): Promise<PipelineExplanation> {
    return apiClient.get(`/chat/${userId}/messages/${messageId}/explanation`);
  },

  async saveRecommendationToPlan(
    userId: string,
    recommendationId: string,
  ): Promise<SaveToPlanResponse> {
    return apiClient.post(`/chat/${userId}/recommendations/${recommendationId}/save-to-plan`, {});
  },

  async deleteConversation(
    userId: string,
    conversationId: string,
  ): Promise<{ success: boolean; deleted_count: number }> {
    return apiClient.delete(`/chat/${userId}/history`, {
      params: { conversation_id: conversationId },
    });
  },

  async updateMessageMetadata(
    userId: string,
    messageId: string,
    metadata: Record<string, unknown>,
  ): Promise<{ success: boolean; message_id: string }> {
    return apiClient.patch(`/chat/${userId}/messages/${messageId}/metadata`, { metadata });
  },

  async saveLiveVoiceTranscripts(
    userId: string,
    turns: { user_text: string; assistant_text: string }[],
    conversationId?: string,
    sessionMetadata?: Record<string, unknown>,
  ): Promise<{ conversation_id: string; message_count: number; message_ids: string[] }> {
    return apiClient.post(`/chat/${userId}/live-voice/save`, {
      conversation_id: conversationId || undefined,
      turns,
      session_metadata: sessionMetadata || undefined,
    });
  },

  async sendMessageStream(
    userId: string,
    message: string,
    conversationId?: string,
    contentType: string = 'text',
    callbacks: {
      onPhasesComplete?: (data: { response_id: string; phases_time_ms: number }) => void;
      onToken?: (text: string) => void;
      onActivity?: (activity: any) => void;
      onDone?: (response: any) => void;
      onError?: (error: Error) => void;
    } = {},
  ): Promise<void> {
    const token = await auth.currentUser?.getIdToken();

    const response = await fetch(`${API_BASE_URL}/chat/${userId}/message/stream`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: JSON.stringify({
        message,
        conversation_id: conversationId || undefined,
        content_type: contentType,
      }),
    });

    if (!response.ok) {
      const errorBody = await response.text();
      callbacks.onError?.(new Error(`Stream request failed (${response.status}): ${errorBody}`));
      return;
    }

    const reader = response.body?.getReader();
    if (!reader) {
      callbacks.onError?.(new Error('Response body is not readable'));
      return;
    }

    const decoder = new TextDecoder();
    let buffer = '';
    let doneDispatched = false;
    let tokenEventsSinceYield = 0;

    try {
      const processEventBlock = async (block: string) => {
        const lines = block.split('\n');
        for (const line of lines) {
          if (!line.startsWith('data: ')) continue;

          const payload = line.slice(6).trim();
          if (!payload) continue;

          if (payload === '[DONE]') {
            if (!doneDispatched) {
              doneDispatched = true;
              callbacks.onDone?.({
                type: 'done',
                conversation_id: conversationId,
              });
            }
            continue;
          }

          let event: any;
          try {
            event = JSON.parse(payload);
          } catch {
            // Skip malformed JSON lines
            continue;
          }

          // Fallback format from chat-service when upstream streaming fails.
          if (!event.type && typeof event.response === 'string') {
            callbacks.onToken?.(event.response);
            if (!doneDispatched) {
              doneDispatched = true;
              callbacks.onDone?.({
                type: 'done',
                conversation_id: conversationId,
                response: event,
              });
            }
            continue;
          }

          switch (event.type) {
            case 'phases_complete':
              callbacks.onPhasesComplete?.({
                response_id: event.response_id,
                phases_time_ms: event.phases_time_ms,
              });
              break;
            case 'activity':
              callbacks.onActivity?.(event);
              break;
            case 'token':
              callbacks.onToken?.(event.text);
              // Yield occasionally so React can paint incremental token updates
              tokenEventsSinceYield += 1;
              if (tokenEventsSinceYield >= 8) {
                tokenEventsSinceYield = 0;
                await new Promise((resolve) => setTimeout(resolve, 0));
              }
              break;
            case 'done':
              if (!doneDispatched) {
                doneDispatched = true;
                callbacks.onDone?.({
                  ...event,
                  conversation_id: event.conversation_id || conversationId,
                });
              }
              break;
            case 'error':
              callbacks.onError?.(new Error(event.message || 'Stream error'));
              break;
          }
        }
      };

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });

        // SSE events are separated by double newlines
        const parts = buffer.split('\n\n');
        // Keep the last (possibly incomplete) part in the buffer
        buffer = parts.pop() || '';

        for (const part of parts) {
          await processEventBlock(part);
        }
      }

      // Process any trailing event block if the stream closed without a final separator
      const remaining = buffer.trim();
      if (remaining) {
        await processEventBlock(remaining);
      }
    } catch (err) {
      callbacks.onError?.(err instanceof Error ? err : new Error(String(err)));
    } finally {
      reader.releaseLock();
    }
  },
};
