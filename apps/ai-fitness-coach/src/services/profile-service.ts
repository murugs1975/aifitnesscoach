import type {
  UserProfile,
  UpdateProfileRequest,
  FitnessTargetsResponse,
  FitnessTargets,
  UserPreferences,
  UpdatePreferencesRequest,
} from '@/types/profile';
import { apiClient } from './api-client';

export const profileService = {
  async getProfile(userId: string): Promise<UserProfile> {
    return apiClient.get(`/users/${userId}`);
  },

  async updateProfile(userId: string, data: UpdateProfileRequest): Promise<UserProfile> {
    return apiClient.put(`/users/${userId}`, data);
  },

  async getGoals(userId: string): Promise<FitnessTargetsResponse> {
    return apiClient.get(`/users/${userId}/goals`);
  },

  async updateGoals(userId: string, data: FitnessTargets): Promise<FitnessTargetsResponse> {
    return apiClient.put(`/users/${userId}/goals`, data);
  },

  async getPreferences(userId: string): Promise<UserPreferences> {
    return apiClient.get(`/users/${userId}/preferences`);
  },

  async updatePreferences(userId: string, data: UpdatePreferencesRequest): Promise<UserPreferences> {
    return apiClient.put(`/users/${userId}/preferences`, data);
  },
};
