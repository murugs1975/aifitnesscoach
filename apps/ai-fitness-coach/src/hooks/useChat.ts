import { useState, useCallback, useRef } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { chatService } from '@/services/chat-service';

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

  // Use a ref for accumulated text so the onToken callback always sees the latest value
  const streamedTextRef = useRef('');

  const resetStream = useCallback(() => {
    setIsStreaming(false);
    setIsThinking(false);
    setStreamedText('');
    setStreamResponseId(null);
    streamedTextRef.current = '';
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
      streamedTextRef.current = '';

      // We use a ref to capture the done response so we can return it after the stream finishes
      let doneResponse: any = undefined;

      await chatService.sendMessageStream(userId, message, conversationId, contentType, {
        onPhasesComplete: (data) => {
          setIsThinking(false);
          setStreamResponseId(data.response_id);
        },
        onToken: (text) => {
          streamedTextRef.current += text;
          setStreamedText(streamedTextRef.current);
        },
        onDone: (response) => {
          doneResponse = response;
          setIsStreaming(false);
          setStreamedText('');
          streamedTextRef.current = '';

          // Invalidate React Query caches so the final message loads from the server
          const doneConversationId = response.conversation_id || conversationId;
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

      return doneResponse;
    },
    [queryClient],
  );

  return { streamMessage, isStreaming, isThinking, streamedText, streamResponseId, resetStream };
}
