export type Gender = 'male' | 'female' | 'other' | 'prefer_not_to_say';
export type FitnessLevel = 'beginner' | 'intermediate' | 'advanced';

export interface UserProfile {
  id: string;
  email: string;
  displayName: string;
  photoUrl?: string;
  dateOfBirth?: string;
  gender?: Gender;
  height?: number;
  weight?: number;
  fitnessLevel: FitnessLevel;
  fitnessGoals: string[];
  medicalConditions: string[];
  injuries: string[];
  allergies: string[];
  dietaryRestrictions: string[];
  createdAt: string;
  updatedAt: string;
  isActive: boolean;
  registrationStatus: string;
  subscriptionTier: string;
  role: string;
  deviceType?: string;
  deviceId?: string;
}

export interface UpdateProfileRequest {
  displayName?: string;
  photoUrl?: string;
  dateOfBirth?: string;
  gender?: Gender;
  height?: number;
  weight?: number;
  fitnessLevel?: FitnessLevel;
  fitnessGoals?: string[];
  medicalConditions?: string[];
  injuries?: string[];
  allergies?: string[];
  dietaryRestrictions?: string[];
}

export interface FitnessTargets {
  targetWeight?: number;
  weeklyWorkouts?: number;
  dailyCalories?: number;
  dailySteps?: number;
}

export interface FitnessTargetsResponse {
  userId: string;
  fitnessTargets: FitnessTargets;
  updatedAt: string;
}

export interface NotificationPreferences {
  pushEnabled: boolean;
  emailEnabled: boolean;
  workoutReminders: boolean;
  mealReminders: boolean;
  weeklyReport: boolean;
}

export interface PrivacyPreferences {
  shareProgress: boolean;
  allowAnalytics: boolean;
}

export interface DisplayPreferences {
  units: 'metric' | 'imperial';
  timezone: string;
  language: string;
}

export interface UserPreferences {
  userId: string;
  notifications: NotificationPreferences;
  privacy: PrivacyPreferences;
  display: DisplayPreferences;
  updatedAt: string;
}

export interface UpdatePreferencesRequest {
  notifications?: Partial<NotificationPreferences>;
  privacy?: Partial<PrivacyPreferences>;
  display?: Partial<DisplayPreferences>;
}
