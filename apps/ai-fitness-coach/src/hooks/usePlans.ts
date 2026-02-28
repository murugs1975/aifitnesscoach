import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { coachingService } from '@/services/coaching-service';
import type { WorkoutPlanData, NutritionPlanData, RecoveryPlanData, UpdatePlanRequest } from '@/services/coaching-service';

export function useWorkoutPlan(userId: string | null) {
  return useQuery({
    queryKey: ['coaching', 'workout-plan', userId],
    queryFn: async (): Promise<WorkoutPlanData | null> => {
      const res = await coachingService.getWorkoutPlan(userId!);
      return res.data ?? null;
    },
    enabled: !!userId,
    staleTime: 60 * 1000,
    retry: false,
  });
}

export function useNutritionPlan(userId: string | null) {
  return useQuery({
    queryKey: ['coaching', 'nutrition-plan', userId],
    queryFn: async (): Promise<NutritionPlanData | null> => {
      const res = await coachingService.getNutritionPlan(userId!);
      return res.data ?? null;
    },
    enabled: !!userId,
    staleTime: 60 * 1000,
    retry: false,
  });
}

export function useRecoveryPlan(userId: string | null) {
  return useQuery({
    queryKey: ['coaching', 'recovery-plan', userId],
    queryFn: async (): Promise<RecoveryPlanData | null> => {
      const res = await coachingService.getRecoveryPlan(userId!);
      return res.data ?? null;
    },
    enabled: !!userId,
    staleTime: 60 * 1000,
    retry: false,
  });
}

export function useUpdatePlan() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async ({
      userId,
      planType,
      data,
    }: {
      userId: string;
      planType: 'workout' | 'nutrition' | 'recovery';
      data: UpdatePlanRequest;
    }): Promise<{ success: boolean }> => {
      if (planType === 'workout') return coachingService.updateWorkoutPlan(userId, data);
      if (planType === 'nutrition') return coachingService.updateNutritionPlan(userId, data);
      return coachingService.updateRecoveryPlan(userId, data);
    },
    onSuccess: (_, { userId, planType }) => {
      queryClient.invalidateQueries({ queryKey: ['coaching', `${planType}-plan`, userId] });
    },
  });
}

export function useDeletePlan() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({
      userId,
      planType,
    }: {
      userId: string;
      planType: 'workout' | 'nutrition' | 'recovery';
    }) => {
      if (planType === 'workout') return coachingService.deleteWorkoutPlan(userId);
      if (planType === 'nutrition') return coachingService.deleteNutritionPlan(userId);
      return coachingService.deleteRecoveryPlan(userId);
    },
    onSuccess: (_, { userId, planType }) => {
      queryClient.invalidateQueries({ queryKey: ['coaching', `${planType}-plan`, userId] });
    },
  });
}
