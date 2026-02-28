/**
 * Shared TypeScript types for AI Fitness Coach platform
 * Used by: Mobile App, Admin Portal, Landing Page
 */

// ============================================
// User Domain
// ============================================

export type Gender = 'male' | 'female' | 'other' | 'prefer_not_to_say';
export type FitnessLevel = 'beginner' | 'intermediate' | 'advanced';
export type Units = 'metric' | 'imperial';
export type UserRole = 'user' | 'premium' | 'coach' | 'admin' | 'super_admin';

export interface UserProfile {
  id: string;
  email: string;
  displayName: string;
  photoUrl?: string;
  dateOfBirth?: string;
  gender?: Gender;
  height?: number; // cm
  weight?: number; // kg
  fitnessLevel: FitnessLevel;
  fitnessGoals: string[];
  createdAt: string;
  updatedAt: string;
  isActive: boolean;
}

export interface UserPreferences {
  userId: string;
  notifications: NotificationPreferences;
  privacy: PrivacyPreferences;
  display: DisplayPreferences;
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
  units: Units;
  timezone: string;
  language: string;
}

// ============================================
// Health Domain
// ============================================

export type MetricType =
  | 'steps'
  | 'heart_rate'
  | 'sleep'
  | 'calories'
  | 'distance'
  | 'active_minutes'
  | 'weight'
  | 'blood_pressure'
  | 'blood_glucose';

export type DeviceProvider = 'fitbit' | 'apple_health' | 'google_fit';

export interface HealthMetric {
  id: string;
  userId: string;
  metricType: MetricType;
  value: number;
  unit: string;
  timestamp: string;
  source: DeviceProvider | 'manual';
  metadata?: Record<string, unknown>;
}

export interface HealthSummary {
  userId: string;
  date: string;
  steps: number;
  caloriesBurned: number;
  activeMinutes: number;
  sleepHours: number;
  averageHeartRate?: number;
  distanceKm: number;
}

export interface ConnectedDevice {
  id: string;
  userId: string;
  provider: DeviceProvider;
  providerUserId: string;
  scopes: string[];
  lastSyncAt?: string;
  isActive: boolean;
  createdAt: string;
}

// ============================================
// Coaching Domain
// ============================================

export type WorkoutType =
  | 'strength'
  | 'cardio'
  | 'flexibility'
  | 'hiit'
  | 'yoga'
  | 'rest';

export type DifficultyLevel = 'easy' | 'moderate' | 'hard' | 'intense';

export interface WorkoutPlan {
  id: string;
  userId: string;
  name: string;
  description: string;
  startDate: string;
  endDate: string;
  workouts: PlannedWorkout[];
  createdAt: string;
  updatedAt: string;
}

export interface PlannedWorkout {
  id: string;
  dayOfWeek: number; // 0-6
  workoutType: WorkoutType;
  name: string;
  description: string;
  durationMinutes: number;
  difficulty: DifficultyLevel;
  exercises: Exercise[];
}

export interface Exercise {
  id: string;
  name: string;
  sets?: number;
  reps?: number;
  durationSeconds?: number;
  restSeconds: number;
  instructions: string;
  videoUrl?: string;
}

export interface CompletedWorkout {
  id: string;
  userId: string;
  plannedWorkoutId?: string;
  workoutType: WorkoutType;
  name: string;
  startTime: string;
  endTime: string;
  durationMinutes: number;
  caloriesBurned?: number;
  heartRateAvg?: number;
  notes?: string;
  completedAt: string;
}

export interface Goal {
  id: string;
  userId: string;
  type: 'weight' | 'steps' | 'workouts' | 'custom';
  title: string;
  description?: string;
  targetValue: number;
  currentValue: number;
  unit: string;
  deadline?: string;
  isCompleted: boolean;
  createdAt: string;
  updatedAt: string;
}

// ============================================
// Chat Domain
// ============================================

export type MessageRole = 'user' | 'assistant' | 'system';

export interface ChatMessage {
  id: string;
  conversationId: string;
  role: MessageRole;
  content: string;
  timestamp: string;
  metadata?: {
    tokens?: number;
    latencyMs?: number;
    model?: string;
  };
}

export interface Conversation {
  id: string;
  userId: string;
  title?: string;
  messages: ChatMessage[];
  createdAt: string;
  updatedAt: string;
}

export interface ChatRequest {
  message: string;
  conversationId?: string;
  context?: {
    includeHealthData?: boolean;
    includePredictions?: boolean;
    includeWorkoutPlan?: boolean;
  };
}

export interface ChatResponse {
  message: ChatMessage;
  conversationId: string;
  suggestions?: string[];
}

// ============================================
// Predictions Domain
// ============================================

export interface ReadinessScore {
  userId: string;
  date: string;
  score: number; // 1-100
  factors: {
    sleep: number;
    recovery: number;
    strain: number;
    hrv?: number;
  };
  recommendation: string;
  calculatedAt: string;
}

export interface FatiguePrediction {
  userId: string;
  currentLevel: number; // 1-10
  predictions: {
    hours24: number;
    hours48: number;
  };
  factors: string[];
  calculatedAt: string;
}

export interface InjuryRisk {
  userId: string;
  overallRisk: 'low' | 'moderate' | 'high';
  riskScore: number; // 0-100
  riskFactors: {
    factor: string;
    severity: 'low' | 'moderate' | 'high';
    recommendation: string;
  }[];
  calculatedAt: string;
}

// ============================================
// API Response Types
// ============================================

export interface ApiResponse<T> {
  data: T;
  meta?: {
    page?: number;
    pageSize?: number;
    totalCount?: number;
    totalPages?: number;
  };
}

export interface ApiError {
  error: {
    code: string;
    message: string;
    details?: Record<string, unknown>;
  };
}

export interface PaginationParams {
  page?: number;
  pageSize?: number;
  sortBy?: string;
  sortOrder?: 'asc' | 'desc';
}

// ============================================
// Knowledge/RAG Domain
// ============================================

export type DocumentStatus = 'processing' | 'indexed' | 'failed';
export type DocumentCategory = 'exercise' | 'nutrition' | 'recovery' | 'general';

export interface KnowledgeDocument {
  id: string;
  title: string;
  filename: string;
  contentType: string;
  category: DocumentCategory;
  status: DocumentStatus;
  chunkCount: number;
  fileSize: number;
  uploadedBy: string;
  createdAt: string;
  updatedAt: string;
  metadata?: Record<string, unknown>;
}

export interface DocumentChunk {
  id: string;
  documentId: string;
  content: string;
  chunkIndex: number;
  tokenCount: number;
  embedding?: number[];
}

export interface SearchQuery {
  query: string;
  topK?: number;
  category?: DocumentCategory;
  minScore?: number;
}

export interface SearchResult {
  documentId: string;
  chunkId: string;
  content: string;
  score: number;
  title: string;
  category: DocumentCategory;
}

export interface RAGContext {
  query: string;
  results: SearchResult[];
  combinedContext: string;
  sourcesUsed: string[];
  retrievalTimeMs: number;
}

// ============================================
// AI Orchestration Domain
// ============================================

export type ContextType = 'workout' | 'nutrition' | 'recovery' | 'general';
export type FeedbackRating = 'excellent' | 'good' | 'neutral' | 'poor' | 'very_poor';

export interface CoachingQuery {
  query: string;
  contextType: ContextType;
  sessionId?: string;
  includeWorkoutHistory?: boolean;
  includeNutritionData?: boolean;
}

export interface CoachingResponse {
  responseId: string;
  userId: string;
  query: string;
  response: string;
  contextType: ContextType;
  rulesApplied: string[];
  mlInsightsUsed: boolean;
  ragSources: string[];
  safetyWarnings: string[];
  confidenceScore: number;
  totalResponseTimeMs: number;
  createdAt: string;
}

export interface AIFeedback {
  responseId: string;
  rating: FeedbackRating;
  wasHelpful: boolean;
  wasAccurate?: boolean;
  wasActionable?: boolean;
  comments?: string;
}

// ============================================
// Rules Engine Domain
// ============================================

export type RuleCategory = 'health_constraints' | 'safety_rules' | 'personalization_rules' | 'nutrition_rules';
export type RuleStatus = 'draft' | 'active' | 'inactive';
export type ActionType = 'constraint' | 'warning' | 'override' | 'modify' | 'block' | 'recommend';

export interface Rule {
  id: string;
  name: string;
  description: string;
  category: RuleCategory;
  condition: RuleCondition;
  action: RuleAction;
  priority: number;
  status: RuleStatus;
  createdAt: string;
  updatedAt: string;
  createdBy: string;
  version: number;
}

export interface RuleCondition {
  field: string;
  operator: string;
  value: unknown;
  logicalOperator?: 'and' | 'or';
  conditions?: RuleCondition[];
}

export interface RuleAction {
  type: ActionType;
  target: string;
  value: unknown;
  message?: string;
  severity?: 'info' | 'warning' | 'error' | 'critical';
}
