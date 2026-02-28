import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { knowledgeService } from '@/services/knowledge-service';
import type { UploadDocumentParams } from '@/services/knowledge-service';

export function useKnowledge(params?: { category?: string; search?: string }) {
  return useQuery({
    queryKey: ['knowledge', params],
    queryFn: () => knowledgeService.getDocuments(params),
    staleTime: 2 * 60 * 1000,
  });
}

export function useDocument(id: string | null) {
  return useQuery({
    queryKey: ['knowledge-document', id],
    queryFn: () => knowledgeService.getDocument(id!),
    enabled: !!id,
    refetchInterval: (query) => {
      // Poll every 2s while the document is still processing
      const status = query.state.data?.status;
      if (status === 'processing') return 2000;
      return false;
    },
  });
}

export function useDocumentChunks(id: string | null) {
  return useQuery({
    queryKey: ['knowledge-chunks', id],
    queryFn: () => knowledgeService.getDocumentChunks(id!),
    enabled: !!id,
    staleTime: 5 * 60 * 1000,
  });
}

export function useUploadDocument() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (params: UploadDocumentParams) => knowledgeService.uploadDocument(params),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['knowledge'] });
    },
  });
}

export function useDeleteDocument() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (id: string) => knowledgeService.deleteDocument(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['knowledge'] });
    },
  });
}
