import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { profileService } from '@/services/profile-service';
import type {
  UpdateProfileRequest,
  FitnessTargets,
  UpdatePreferencesRequest,
} from '@/types/profile';

export function useMyProfile(userId: string | null) {
  return useQuery({
    queryKey: ['profile', userId],
    queryFn: () => profileService.getProfile(userId!),
    enabled: !!userId,
    staleTime: 2 * 60 * 1000,
  });
}

export function useUpdateMyProfile() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ userId, data }: { userId: string; data: UpdateProfileRequest }) =>
      profileService.updateProfile(userId, data),
    onSuccess: (_, { userId }) => {
      queryClient.invalidateQueries({ queryKey: ['profile', userId] });
    },
  });
}

export function useMyGoals(userId: string | null) {
  return useQuery({
    queryKey: ['goals', userId],
    queryFn: () => profileService.getGoals(userId!),
    enabled: !!userId,
    staleTime: 2 * 60 * 1000,
  });
}

export function useUpdateMyGoals() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ userId, data }: { userId: string; data: FitnessTargets }) =>
      profileService.updateGoals(userId, data),
    onSuccess: (_, { userId }) => {
      queryClient.invalidateQueries({ queryKey: ['goals', userId] });
    },
  });
}

export function useMyPreferences(userId: string | null) {
  return useQuery({
    queryKey: ['preferences', userId],
    queryFn: () => profileService.getPreferences(userId!),
    enabled: !!userId,
    staleTime: 2 * 60 * 1000,
  });
}

export function useUpdateMyPreferences() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ userId, data }: { userId: string; data: UpdatePreferencesRequest }) =>
      profileService.updatePreferences(userId, data),
    onSuccess: (_, { userId }) => {
      queryClient.invalidateQueries({ queryKey: ['preferences', userId] });
    },
  });
}
