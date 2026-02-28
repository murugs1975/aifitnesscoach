import { apiClient } from './api-client';

export interface WorkoutPlanData {
  id: string;
  user_id: string;
  name: string;
  description: string | null;
  difficulty_level: string;
  duration_weeks: number;
  workouts_per_week: number;
  focus_areas: string[];
  equipment_required: string[];
  workouts: Record<string, unknown>[] | Record<string, unknown> | null;
  target_date: string | null;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface NutritionPlanData {
  id: string;
  user_id: string;
  daily_calories: number | null;
  protein_grams: number | null;
  carb_grams: number | null;
  fat_grams: number | null;
  meal_suggestions: Record<string, unknown> | null;
  target_date: string | null;
  status: string;
  created_at: string;
  updated_at: string | null;
}

export interface RecoveryPlanData {
  id: string;
  user_id: string;
  name: string;
  description: string | null;
  focus_areas: string[];
  recommendations: Record<string, unknown> | null;
  target_date: string | null;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface PlanApiResponse<T> {
  success: boolean;
  data: T;
}

export interface UpdatePlanRequest {
  status?: string;
  target_date?: string;
  name?: string;
  description?: string;
  [key: string]: unknown;
}

export const coachingService = {
  // Workout plan
  async getWorkoutPlan(userId: string): Promise<PlanApiResponse<WorkoutPlanData>> {
    return apiClient.get(`/coaching/${userId}/plan`);
  },

  async updateWorkoutPlan(userId: string, data: UpdatePlanRequest): Promise<PlanApiResponse<WorkoutPlanData>> {
    return apiClient.put(`/coaching/${userId}/plan`, data);
  },

  async deleteWorkoutPlan(userId: string): Promise<{ success: boolean; message: string }> {
    return apiClient.delete(`/coaching/${userId}/plan`);
  },

  // Nutrition plan
  async getNutritionPlan(userId: string): Promise<PlanApiResponse<NutritionPlanData>> {
    return apiClient.get(`/coaching/${userId}/nutrition`);
  },

  async updateNutritionPlan(userId: string, data: UpdatePlanRequest): Promise<PlanApiResponse<NutritionPlanData>> {
    return apiClient.put(`/coaching/${userId}/nutrition`, data);
  },

  async deleteNutritionPlan(userId: string): Promise<{ success: boolean; message: string }> {
    return apiClient.delete(`/coaching/${userId}/nutrition`);
  },

  // Recovery plan
  async getRecoveryPlan(userId: string): Promise<PlanApiResponse<RecoveryPlanData>> {
    return apiClient.get(`/coaching/${userId}/recovery`);
  },

  async updateRecoveryPlan(userId: string, data: UpdatePlanRequest): Promise<PlanApiResponse<RecoveryPlanData>> {
    return apiClient.put(`/coaching/${userId}/recovery`, data);
  },

  async deleteRecoveryPlan(userId: string): Promise<{ success: boolean; message: string }> {
    return apiClient.delete(`/coaching/${userId}/recovery`);
  },
};
