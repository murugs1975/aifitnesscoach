import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { rulesService } from '@/services/rules-service';
import type { CreateRuleDto, UpdateRuleDto, RuleQueryParams, RuleTestInput } from '@/types/rule';

export function useRules(params?: RuleQueryParams) {
  return useQuery({
    queryKey: ['rules', params],
    queryFn: () => rulesService.getRules(params),
    staleTime: 2 * 60 * 1000,
  });
}

export function useRule(id: string) {
  return useQuery({
    queryKey: ['rules', id],
    queryFn: () => rulesService.getRule(id),
    enabled: !!id,
  });
}

export function useCreateRule() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (data: CreateRuleDto) => rulesService.createRule(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['rules'] });
    },
  });
}

export function useUpdateRule() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: UpdateRuleDto }) =>
      rulesService.updateRule(id, data),
    onSuccess: (_, { id }) => {
      queryClient.invalidateQueries({ queryKey: ['rules'] });
      queryClient.invalidateQueries({ queryKey: ['rules', id] });
    },
  });
}

export function useDeleteRule() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (id: string) => rulesService.deleteRule(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['rules'] });
    },
  });
}

export function useToggleRule() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (id: string) => rulesService.toggleRule(id),
    onSettled: () => {
      queryClient.invalidateQueries({ queryKey: ['rules'] });
    },
  });
}

export function useTestRule() {
  return useMutation({
    mutationFn: ({ id, testData }: { id: string; testData: RuleTestInput }) =>
      rulesService.testRule(id, testData),
  });
}

export function useRuleHistory(id: string) {
  return useQuery({
    queryKey: ['rules', id, 'history'],
    queryFn: () => rulesService.getRuleHistory(id),
    enabled: !!id,
  });
}

export function useRollbackRule() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ id, version }: { id: string; version: number }) =>
      rulesService.rollbackRule(id, version),
    onSuccess: (_, { id }) => {
      queryClient.invalidateQueries({ queryKey: ['rules'] });
      queryClient.invalidateQueries({ queryKey: ['rules', id] });
      queryClient.invalidateQueries({ queryKey: ['rules', id, 'history'] });
    },
  });
}
