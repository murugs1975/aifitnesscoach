import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { settingsService } from '@/services/settings-service';

export function useSettings(category: string) {
  return useQuery({
    queryKey: ['settings', category],
    queryFn: () => settingsService.getSettings(category),
    staleTime: 60 * 1000,
  });
}

export function useUpdateSettings() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ category, settings }: { category: string; settings: Record<string, string> }) =>
      settingsService.updateSettings(category, settings),
    onSuccess: (_, { category }) => {
      queryClient.invalidateQueries({ queryKey: ['settings', category] });
    },
  });
}

export function useTestLLMConnection() {
  return useMutation({
    mutationFn: () => settingsService.testLLMConnection(),
  });
}

export function useTestSTTConnection() {
  return useMutation({
    mutationFn: () => settingsService.testSTTConnection(),
  });
}
