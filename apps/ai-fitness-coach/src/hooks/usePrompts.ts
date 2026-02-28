import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { promptsService } from '@/services/prompts-service';
import type { CreatePromptParams, UpdatePromptParams } from '@/services/prompts-service';

export function usePrompts(params?: { category?: string; status?: string; search?: string }) {
  return useQuery({
    queryKey: ['prompts', params],
    queryFn: () => promptsService.getPrompts(params),
    staleTime: 2 * 60 * 1000,
  });
}

export function usePrompt(id: string | null) {
  return useQuery({
    queryKey: ['prompt', id],
    queryFn: () => promptsService.getPrompt(id!),
    enabled: !!id,
  });
}

export function usePromptHistory(id: string | null) {
  return useQuery({
    queryKey: ['prompt-history', id],
    queryFn: () => promptsService.getPromptHistory(id!),
    enabled: !!id,
  });
}

export function useCreatePrompt() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: CreatePromptParams) => promptsService.createPrompt(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['prompts'] });
    },
  });
}

export function useUpdatePrompt() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: UpdatePromptParams }) =>
      promptsService.updatePrompt(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['prompts'] });
      queryClient.invalidateQueries({ queryKey: ['prompt'] });
      queryClient.invalidateQueries({ queryKey: ['prompt-history'] });
    },
  });
}

export function useDeletePrompt() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => promptsService.deletePrompt(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['prompts'] });
    },
  });
}
