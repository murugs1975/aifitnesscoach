import { useState, useCallback, useRef } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { chatService } from '@/services/chat-service';
import type { ChatStreamActivity } from '@/types/chat';

export function useConversationHistory(userId: string | null) {
  return useQuery({
    queryKey: ['chat', 'history', userId],
    queryFn: () => chatService.getHistory(userId!, 50),
    enabled: !!userId,
    staleTime: 30 * 1000,
  });
}

export function useConversationMessages(userId: string | null, conversationId: string | null) {
  return useQuery({
    queryKey: ['chat', 'messages', userId, conversationId],
    queryFn: () => chatService.getConversationMessages(userId!, conversationId!, 200),
    enabled: !!userId && !!conversationId,
    staleTime: 10 * 1000,
  });
}

export function useRecommendations(userId: string | null, conversationId?: string) {
  return useQuery({
    queryKey: ['chat', 'recommendations', userId, conversationId],
    queryFn: () => chatService.getRecommendations(userId!, conversationId),
    enabled: !!userId,
    staleTime: 30 * 1000,
  });
}

export function useSuggestions(userId: string | null) {
  return useQuery({
    queryKey: ['chat', 'suggestions', userId],
    queryFn: () => chatService.getSuggestions(userId!),
    enabled: !!userId,
    staleTime: 60 * 1000,
  });
}

export function useSendMessage() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({
      userId,
      message,
      conversationId,
      contentType,
      inputAudioId,
    }: {
      userId: string;
      message: string;
      conversationId?: string;
      contentType?: string;
      inputAudioId?: string;
    }) => chatService.sendMessage(userId, message, conversationId, contentType, inputAudioId),
    onSuccess: (data, { userId }) => {
      queryClient.invalidateQueries({ queryKey: ['chat', 'messages', userId, data.conversation_id] });
      queryClient.invalidateQueries({ queryKey: ['chat', 'history', userId] });
      queryClient.invalidateQueries({ queryKey: ['chat', 'recommendations', userId] });
    },
  });
}

export function useUpdateRecommendationStatus() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({
      userId,
      recommendationId,
      status,
    }: {
      userId: string;
      recommendationId: string;
      status: string;
    }) => chatService.updateRecommendationStatus(userId, recommendationId, status),
    onSuccess: (_, { userId }) => {
      queryClient.invalidateQueries({ queryKey: ['chat', 'recommendations', userId] });
    },
  });
}

export function useDeleteConversation() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ userId, conversationId }: { userId: string; conversationId: string }) =>
      chatService.deleteConversation(userId, conversationId),
    onSuccess: (_, { userId }) => {
      queryClient.invalidateQueries({ queryKey: ['chat', 'history', userId] });
    },
  });
}

export function useMessageExplanation(userId: string | null, messageId: string | null) {
  return useQuery({
    queryKey: ['chat', 'explanation', userId, messageId],
    queryFn: () => chatService.getMessageExplanation(userId!, messageId!),
    enabled: !!userId && !!messageId,
    staleTime: Infinity, // Explanations are immutable
  });
}

export function useSaveRecommendationToPlan() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({
      userId,
      recommendationId,
    }: {
      userId: string;
      recommendationId: string;
    }) => chatService.saveRecommendationToPlan(userId, recommendationId),
    onSuccess: (_, { userId }) => {
      queryClient.invalidateQueries({ queryKey: ['chat', 'recommendations', userId] });
      // Also refresh plan cards so they show the newly saved plan
      queryClient.invalidateQueries({ queryKey: ['coaching', 'workout-plan', userId] });
      queryClient.invalidateQueries({ queryKey: ['coaching', 'nutrition-plan', userId] });
      queryClient.invalidateQueries({ queryKey: ['coaching', 'recovery-plan', userId] });
    },
  });
}

export function useStreamMessage() {
  const queryClient = useQueryClient();

  const [isStreaming, setIsStreaming] = useState(false);
  const [isThinking, setIsThinking] = useState(false);
  const [streamedText, setStreamedText] = useState('');
  const [streamResponseId, setStreamResponseId] = useState<string | null>(null);
  const [streamActivities, setStreamActivities] = useState<ChatStreamActivity[]>([]);
  const [completedStreamActivities, setCompletedStreamActivities] = useState<ChatStreamActivity[]>([]);
  const [completedStreamResponseId, setCompletedStreamResponseId] = useState<string | null>(null);

  // Use a ref for accumulated text so the onToken callback always sees the latest value
  const streamedTextRef = useRef('');

  const resetStream = useCallback((opts?: { clearCompletedActivities?: boolean }) => {
    setIsStreaming(false);
    setIsThinking(false);
    setStreamedText('');
    setStreamResponseId(null);
    setStreamActivities([]);
    streamedTextRef.current = '';
    if (opts?.clearCompletedActivities) {
      setCompletedStreamActivities([]);
      setCompletedStreamResponseId(null);
    }
  }, []);

  const streamMessage = useCallback(
    async ({
      userId,
      message,
      conversationId,
      contentType = 'text',
    }: {
      userId: string;
      message: string;
      conversationId?: string;
      contentType?: string;
    }): Promise<{ conversation_id?: string; ai_context?: unknown } | undefined> => {
      setIsThinking(true);
      setIsStreaming(true);
      setStreamedText('');
      setStreamResponseId(null);
      setStreamActivities([]);
      streamedTextRef.current = '';

      // Capture stream completion data and return it after the stream closes.
      let resolvedConversationId: string | undefined = conversationId;
      let doneAiContext: unknown = undefined;

      await chatService.sendMessageStream(userId, message, conversationId, contentType, {
        onPhasesComplete: (data) => {
          setIsThinking(false);
          setStreamResponseId(data.response_id);
        },
        onActivity: (activity) => {
          setStreamActivities((prev) => {
            // Update existing activity (start→complete/error) or add new
            const existing = prev.findIndex((a) => a.name === activity.name && a.status === 'start');
            if (activity.status !== 'start' && existing >= 0) {
              const updated = [...prev];
              updated[existing] = activity;
              return updated;
            }
            return [...prev, activity];
          });
        },
        onToken: (text) => {
          streamedTextRef.current += text;
          setStreamedText(streamedTextRef.current);
        },
        onDone: (response) => {
          const payload = response?.response;
          const finalText =
            (typeof payload?.response === 'string' && payload.response) ||
            (typeof payload === 'string' && payload) ||
            '';

          const aiContext =
            payload && typeof payload === 'object'
              ? {
                  rules_applied: payload.rules_applied || [],
                  rules_evaluated: payload.rules_evaluated || [],
                  ml_insights_used: payload.ml_insights_used ? ['ml_insights'] : [],
                  rag_sources: payload.rag_sources || [],
                  confidence_score: payload.confidence_score || 0,
                }
              : undefined;

          resolvedConversationId = response?.conversation_id || conversationId;
          doneAiContext = aiContext;

          const responseId =
            (typeof payload?.response_id === 'string' && payload.response_id) ||
            (typeof response?.response_id === 'string' && response.response_id) ||
            null;
          if (responseId) {
            setStreamResponseId(responseId);
          }

          // Keep the final text visible until server messages are refreshed.
          if (finalText) {
            streamedTextRef.current = finalText;
            setStreamedText(finalText);
          }

          setIsStreaming(false);
          setIsThinking(false);

          // Snapshot activities for display after stream completes
          setStreamActivities((current) => {
            setCompletedStreamActivities(current);
            return [];
          });
          if (responseId) {
            setCompletedStreamResponseId(responseId);
          }

          // Invalidate React Query caches so the final message loads from the server
          const doneConversationId = response?.conversation_id || conversationId;
          if (doneConversationId) {
            queryClient.invalidateQueries({ queryKey: ['chat', 'messages', userId, doneConversationId] });
          }
          queryClient.invalidateQueries({ queryKey: ['chat', 'history', userId] });
          queryClient.invalidateQueries({ queryKey: ['chat', 'recommendations', userId] });
        },
        onError: (error) => {
          setIsStreaming(false);
          setIsThinking(false);
          console.error('Stream error:', error);
        },
      });

      // Stream endpoints may omit conversation_id for newly created threads.
      if (!resolvedConversationId) {
        try {
          const history = await chatService.getHistory(userId, 1, 0);
          const latestConversationId = history.conversations?.[0]?.id;
          if (latestConversationId) {
            resolvedConversationId = latestConversationId;
          }
        } catch (error) {
          console.error('Failed to resolve streamed conversation id:', error);
        }
      }

      if (!resolvedConversationId && !doneAiContext) {
        return undefined;
      }

      return {
        conversation_id: resolvedConversationId,
        ai_context: doneAiContext,
      };
    },
    [queryClient],
  );

  return {
    streamMessage, isStreaming, isThinking, streamedText, streamResponseId,
    streamActivities, completedStreamActivities, completedStreamResponseId,
    resetStream,
  };
}
