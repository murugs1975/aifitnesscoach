export interface ChatMessage {
  id: string;
  conversation_id: string;
  role: 'user' | 'assistant' | 'system';
  content: string;
  content_type: string;
  attachments: Attachment[];
  metadata?: MessageMetadata | null;
  created_at: string;
}

export interface Attachment {
  id: string;
  type: string;
  url: string;
  mime_type: string;
  metadata?: Record<string, unknown> | null;
}

export interface MessageMetadata {
  tokens_used?: number | null;
  model?: string | null;
  voice_duration_seconds?: number | null;
  response_id?: string | null;
  confidence?: number | null;
  has_explanation?: boolean | null;
  input_audio_id?: string | null;
  output_audio_id?: string | null;
}

export interface Recommendation {
  id: string;
  conversation_id: string;
  message_id: string;
  type: 'nutrition' | 'workout' | 'recovery';
  title: string;
  description: string;
  details?: Record<string, unknown> | null;
  status: 'suggested' | 'accepted' | 'in_progress' | 'completed' | 'skipped';
  status_updated_at?: string | null;
  created_at: string;
}

export interface ConversationSummary {
  id: string;
  user_id: string;
  title?: string | null;
  message_count: number;
  last_message_preview?: string | null;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface AIContextSummary {
  rules_applied: string[];
  rules_evaluated: string[];
  ml_insights_used: string[];
  rag_sources: string[];
  confidence_score: number;
}

export interface Suggestion {
  id: string;
  text: string;
  action: string;
  category: string;
  payload?: Record<string, unknown> | null;
}

export interface ChatResponse {
  message: ChatMessage;
  conversation_id: string;
  suggestions: Suggestion[];
  recommendations: Recommendation[];
  processing_time_ms: number;
  ai_context?: AIContextSummary | null;
}

export interface ConversationHistoryResponse {
  conversations: ConversationSummary[];
  total: number;
  limit: number;
  offset: number;
  has_more: boolean;
}

export interface ConversationMessagesResponse {
  messages: ChatMessage[];
  conversation_id: string;
  total: number;
}

export interface SuggestionsResponse {
  suggestions: Suggestion[];
  context?: Record<string, unknown> | null;
}

export interface TranscribeResponse {
  request_id: string;
  transcript: string;
  confidence: number;
  language_code: string;
  duration_seconds?: number;
}

// ── Pipeline Explainability Types ──────────────────────────────────

export interface PipelineExplanation {
  input_query: string;
  context_type: string;
  user_profile_used: Record<string, unknown>;
  health_data_used: {
    medical_conditions: string[];
    injuries: string[];
    allergies: string[];
    dietary_restrictions: string[];
  };
  rules_explanation: {
    constraints_evaluated: Array<Record<string, unknown>>;
    triggered_rules: Array<{
      id: string;
      name: string;
      description: string;
      severity: string;
      condition: string;
      action: string;
      message: string;
    }>;
    all_evaluated_rules: Array<{
      id: string;
      name: string;
      description: string;
      severity: string;
      context_types: string[];
      condition: unknown;
      action: string;
      message: string;
    }>;
    evaluation_reasons: Record<string, string>;
    safety_warnings: string[];
    blocked_actions: string[];
    modifications: Record<string, unknown>;
    evaluation_time_ms: number;
  };
  ml_explanation: {
    insights_summary: string;
    key_recommendations: string[];
    data_quality_score: number;
    confidence_score: number;
    // Legacy prediction fields
    workout_prediction?: {
      optimal_intensity: number;
      recommended_duration_minutes: number;
      muscle_group_priorities: string[];
      avoid_exercises: string[];
    } | null;
    risk_assessment?: {
      injury_risk: number;
      fatigue_level: number;
      recovery_status: number;
      overtraining_risk: number;
      risk_factors: string[];
    } | null;
    // All 10 ML prediction fields
    fatigue?: { fatigue_score: number; trend: string; prediction_window_hours: number } | null;
    injury_risk?: { risk_level: string; risk_score: number; acwr: number } | null;
    readiness?: { readiness_score: number; category: string; suggested_intensity: string } | null;
    recovery?: { estimated_recovery_hours: number; ready_for_training?: string | null } | null;
    anomalies?: { anomalies_detected: boolean; anomaly_count: number; overall_health_status: string } | null;
    sleep_quality?: { score: number; efficiency: number; trend: string } | null;
    goal_progress?: { forecasts_count: number; overall_on_track_pct: number } | null;
    calorie_balance?: { avg_daily_burn: number; avg_daily_intake?: number | null; avg_net_balance?: number | null; balance_class: string } | null;
    workout_adherence?: { adherence_score: number; completion_rate: number; current_streak_days: number } | null;
    weight_trend?: { current_weight_kg?: number | null; rate_per_week_kg: number; rate_class: string } | null;
    predictions_summary?: { overall_status: string; primary_recommendation: string; alerts: string[] } | null;
    // Service diagnostics
    diagnostics?: {
      ml_service_called: boolean;
      ml_service_response_time_ms: number;
      notebook_models_loaded: boolean;
      lgbm_models_loaded: { adherence: boolean; fatigue: boolean; intervention: boolean };
      model_evaluations: Array<{
        model_name: string;
        display_name: string;
        status: 'evaluated' | 'fallback' | 'skipped' | 'error';
        input_data_available: string;
        output: Record<string, unknown>;
        reason: string;
      }>;
    } | null;
  };
  rag_explanation: {
    search_results: Array<{
      id: string;
      title: string;
      content: string;
      source: string;
      relevance_score: number;
    }>;
    sources_used: string[];
    retrieval_time_ms: number;
    total_results_found: number;
    combined_context_preview: string;
  };
  llm_explanation: {
    provider: string;
    model_name: string;
    prompt_sections_included: string[];
    prompt_context_summary: string;
  };
  pipeline_stages: Array<{
    stage_name: string;
    success: boolean;
    duration_ms: number;
    error_message?: string | null;
    fallback_used: boolean;
  }>;
  confidence_score: number;
  confidence_breakdown: string;
  total_response_time_ms: number;
}

export interface ChatStreamActivity {
  id: string;
  name: string;
  label?: string;
  status: 'start' | 'complete' | 'error';
  message: string;
  output_summary?: string;
  duration_ms?: number;
  fallback_used?: boolean;
  input?: Record<string, unknown>;
  output?: Record<string, unknown>;
  error_message?: string;
}

export interface SaveToPlanResponse {
  success: boolean;
  plan_id: string;
  plan_type: string;
  recommendation_id: string;
  message: string;
}
