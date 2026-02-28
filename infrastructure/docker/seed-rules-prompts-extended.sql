-- ============================================================
-- AI Fitness Coach - Extended Rules & AI Prompt Templates
-- ============================================================
-- Adds 10 additional rules covering safety, wellness, nutrition,
-- personalization, and coaching aspects.
-- Adds 10 AI prompt templates for nutrition, recovery, goals,
-- motivation, sleep, onboarding, rehab, progress, and supplements.
--
-- Designed to be idempotent: ON CONFLICT (id) DO NOTHING.
-- Run after seed-data.sql (which provides the admin user).
-- ============================================================

BEGIN;

-- ─── Extended Rules (10 new rules) ───────────────────────────

-- 1. Senior Exercise Safety Protocol
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'seed-rule-senior-safety',
    'Senior Exercise Safety Protocol',
    'For users aged 65 and above, enforce lower intensity limits, longer warm-up periods, exclude high-impact exercises, and include balance training recommendations.',
    'safety',
    '{
        "type": "user_attribute",
        "attribute": "age",
        "operator": "greater_than_or_equal",
        "value": 65,
        "description": "User is 65 years of age or older"
    }',
    '{
        "type": "multi_action",
        "actions": [
            {"type": "exercise_filter", "filter_mode": "exclude", "exercises": [
                "box_jump", "burpees", "heavy_deadlift", "jump_squat",
                "sprint", "plyometric_push_up", "power_clean", "muscle_up"
            ]},
            {"type": "coaching_context", "instruction": "User is 65+. Prioritize low-impact exercises, balance training, and longer warm-up/cool-down periods (10+ minutes each). Monitor heart rate closely. Include chair-based alternatives when appropriate. Focus on functional fitness and fall prevention."},
            {"type": "plan_constraint", "max_intensity": "moderate", "required_warmup_minutes": 10, "required_cooldown_minutes": 10, "include_balance_training": true}
        ]
    }',
    92,
    'active',
    ARRAY['safety', 'senior', 'age', 'low_impact', 'balance'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 2. Youth Exercise Safety Protocol
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'seed-rule-youth-safety',
    'Youth Exercise Safety Protocol',
    'For users under 16, restrict heavy weights, limit session duration to 45 minutes, emphasize bodyweight exercises and proper form, and include a parental guidance notice.',
    'safety',
    '{
        "type": "user_attribute",
        "attribute": "age",
        "operator": "less_than",
        "value": 16,
        "description": "User is under 16 years of age"
    }',
    '{
        "type": "multi_action",
        "actions": [
            {"type": "exercise_filter", "filter_mode": "exclude", "exercises": [
                "heavy_deadlift", "barbell_squat_max", "overhead_press_heavy",
                "power_clean", "barbell_snatch", "weighted_dip"
            ]},
            {"type": "coaching_context", "instruction": "User is under 16. Focus on bodyweight exercises, proper form, and enjoyment. No maximal lifts or heavy resistance. Sessions should not exceed 45 minutes. Include a note about parental supervision and age-appropriate exercise selection."},
            {"type": "plan_constraint", "max_session_duration_minutes": 45, "no_maximal_lifts": true, "emphasize_form": true},
            {"type": "notification", "channel": "in_app", "priority": "info", "message": "Youth safety protocols active. Workouts are tailored for your age with focus on form, fun, and safe progression."}
        ]
    }',
    93,
    'active',
    ARRAY['safety', 'youth', 'age', 'bodyweight', 'parental_guidance'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 3. Pregnancy and Postpartum Exercise Modifications
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'seed-rule-pregnancy-safety',
    'Pregnancy and Postpartum Exercise Modifications',
    'When a user indicates pregnancy or postpartum status, apply exercise modifications: avoid supine exercises after first trimester, eliminate high-impact and contact activities, reduce intensity, and include pelvic floor guidance.',
    'health_constraints',
    '{
        "type": "compound",
        "operator": "OR",
        "conditions": [
            {"type": "user_attribute", "attribute": "is_pregnant", "operator": "equals", "value": true, "description": "User is currently pregnant"},
            {"type": "user_attribute", "attribute": "is_postpartum", "operator": "equals", "value": true, "description": "User is in postpartum period (within 12 months of delivery)"}
        ]
    }',
    '{
        "type": "multi_action",
        "actions": [
            {"type": "exercise_filter", "filter_mode": "exclude", "exercises": [
                "heavy_squat", "crunches", "sit_ups", "high_jump", "contact_sports",
                "hot_yoga", "scuba_diving", "heavy_deadlift", "lying_leg_raise"
            ]},
            {"type": "coaching_context", "instruction": "User is pregnant or postpartum. Avoid supine exercises after first trimester. No high-impact or contact activities. Include pelvic floor exercises (Kegels). Monitor exertion using talk test. Stay hydrated. Always recommend consulting OB-GYN before starting or changing exercise routines."},
            {"type": "notification", "channel": "in_app", "priority": "high", "message": "Your workout has been adapted for pregnancy/postpartum safety. Please consult your healthcare provider before exercising."},
            {"type": "plan_constraint", "max_intensity": "moderate", "avoid_supine_after_trimester_1": true, "include_pelvic_floor": true, "require_medical_clearance": true}
        ]
    }',
    98,
    'active',
    ARRAY['safety', 'pregnancy', 'postpartum', 'health_constraints', 'medical'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 4. Heart Rate Zone Training Guidance
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'seed-rule-hr-zone-training',
    'Heart Rate Zone Training Guidance',
    'Provides coaching context for heart rate zone-based training. Adjusts recommendations based on the user''s current heart rate zone during exercise, providing zone-specific guidance for optimal training effect.',
    'coaching',
    '{
        "type": "event",
        "event": "workout_in_progress",
        "has_heart_rate_data": true,
        "description": "User is exercising and heart rate data is available from wearable"
    }',
    '{
        "type": "conditional_action",
        "rules": [
            {"when": "zone_1", "condition": {"metric": "heart_rate_pct_max", "range": [50, 60]}, "action": {"type": "coaching_context", "instruction": "Zone 1 (50-60% max HR): Warm-up and recovery zone. Light effort, conversational pace. Good for active recovery days."}},
            {"when": "zone_2", "condition": {"metric": "heart_rate_pct_max", "range": [60, 70]}, "action": {"type": "coaching_context", "instruction": "Zone 2 (60-70% max HR): Fat-burning and aerobic base zone. Sustainable effort for long durations. Builds endurance."}},
            {"when": "zone_3", "condition": {"metric": "heart_rate_pct_max", "range": [70, 80]}, "action": {"type": "coaching_context", "instruction": "Zone 3 (70-80% max HR): Aerobic fitness zone. Moderate-hard effort. Improves cardiovascular efficiency. Aim for 20-40 min."}},
            {"when": "zone_4", "condition": {"metric": "heart_rate_pct_max", "range": [80, 90]}, "action": {"type": "coaching_context", "instruction": "Zone 4 (80-90% max HR): Lactate threshold zone. Hard effort. Limit to 10-20 minute intervals. Improves speed and power."}},
            {"when": "zone_5", "condition": {"metric": "heart_rate_pct_max", "range": [90, 100]}, "action": {"type": "coaching_context", "instruction": "Zone 5 (90-100% max HR): Maximum effort zone. Very short intervals only (30s-2min). Full recovery between sets. Monitor closely for safety."}}
        ]
    }',
    50,
    'active',
    ARRAY['coaching', 'heart_rate', 'zones', 'training', 'cardio'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 5. Progressive Overload Scheduling
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'seed-rule-progressive-overload',
    'Progressive Overload Scheduling',
    'For intermediate and advanced users who have maintained 80%+ workout completion over 3 weeks, suggest progressive overload by increasing weight, reps, or sets.',
    'personalization',
    '{
        "type": "compound",
        "operator": "AND",
        "conditions": [
            {"type": "user_attribute", "attribute": "fitness_level", "operator": "in", "value": ["intermediate", "advanced"], "description": "User is intermediate or advanced level"},
            {"type": "aggregate", "metric": "workout_completion_rate", "aggregation": "average", "period_days": 21, "operator": "greater_than", "value": 0.8, "min_sessions": 6, "description": "80%+ workout completion over last 3 weeks with at least 6 sessions"}
        ]
    }',
    '{
        "type": "multi_action",
        "actions": [
            {"type": "plan_adjustment", "adjustment": "progressive_overload", "increment_pct": 5, "metric": "weight_or_reps"},
            {"type": "coaching_context", "instruction": "User shows consistent training. Suggest increasing weight by 5% or adding 1-2 reps per set. Track progressive overload metrics. Ensure form remains solid before increasing load."},
            {"type": "notification", "channel": "in_app", "priority": "low", "message": "Great consistency! Time to level up. Your next workout includes a small progression to keep you challenged."}
        ]
    }',
    55,
    'active',
    ARRAY['personalization', 'progressive_overload', 'intermediate', 'advanced', 'strength'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 6. Deload Week Scheduling
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'seed-rule-deload-week',
    'Deload Week Scheduling',
    'After 4 or more consecutive weeks of regular training, schedule a deload week with 40% less volume and 30% less intensity to prevent overtraining and promote recovery.',
    'safety',
    '{
        "type": "aggregate",
        "metric": "consecutive_training_weeks",
        "aggregation": "count",
        "operator": "greater_than_or_equal",
        "value": 4,
        "description": "4+ consecutive weeks of regular training without a deload"
    }',
    '{
        "type": "multi_action",
        "actions": [
            {"type": "plan_adjustment", "adjustment": "deload", "reduce_volume_pct": 40, "reduce_intensity_pct": 30},
            {"type": "coaching_context", "instruction": "User has trained consistently for 4+ weeks. Schedule a deload week: reduce volume by 40% and intensity by 30%. Focus on mobility work, technique refinement, and active recovery. This prevents overtraining and allows supercompensation."},
            {"type": "notification", "channel": "push", "priority": "medium", "message": "You''ve been training hard for 4+ weeks! This week is a deload to help your body recover and come back stronger."}
        ]
    }',
    65,
    'active',
    ARRAY['safety', 'deload', 'recovery', 'periodization', 'overtraining'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 7. Warm-Up and Cool-Down Enforcement
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'seed-rule-warmup-cooldown',
    'Warm-Up and Cool-Down Enforcement',
    'Ensures all generated workout plans include a minimum 5-minute warm-up (dynamic stretching, light cardio) and 5-minute cool-down (static stretching, breathing). Non-negotiable for injury prevention.',
    'safety',
    '{
        "type": "event",
        "event": "workout_plan_generated",
        "description": "A new workout plan or session has been generated by the AI"
    }',
    '{
        "type": "multi_action",
        "actions": [
            {"type": "plan_constraint", "required_warmup": true, "min_warmup_minutes": 5, "required_cooldown": true, "min_cooldown_minutes": 5,
             "warmup_exercises": ["jumping_jacks", "arm_circles", "leg_swings", "bodyweight_squats", "high_knees"],
             "cooldown_exercises": ["standing_quad_stretch", "hamstring_stretch", "chest_stretch", "child_pose", "deep_breathing"]},
            {"type": "coaching_context", "instruction": "Every workout MUST include at least 5 minutes of warm-up (dynamic stretching, light cardio to raise heart rate gradually) and 5 minutes of cool-down (static stretching, breathing exercises). This is non-negotiable for injury prevention and recovery."}
        ]
    }',
    75,
    'active',
    ARRAY['safety', 'warmup', 'cooldown', 'injury_prevention', 'mandatory'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 8. Maximum Workout Session Duration
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'seed-rule-max-session-duration',
    'Maximum Workout Session Duration',
    'Limits workout session duration based on fitness level to prevent overtraining: beginners 45 min, intermediate 75 min, advanced 120 min. Alerts user when approaching the limit.',
    'safety',
    '{
        "type": "event",
        "event": "workout_plan_generated",
        "description": "Applies duration constraints when generating workout plans"
    }',
    '{
        "type": "conditional_action",
        "rules": [
            {"when": "beginner", "condition": {"attribute": "fitness_level", "operator": "eq", "value": "beginner"}, "action": {"type": "plan_constraint", "max_session_duration_minutes": 45, "notification": "Beginner sessions capped at 45 minutes for optimal recovery and injury prevention."}},
            {"when": "intermediate", "condition": {"attribute": "fitness_level", "operator": "eq", "value": "intermediate"}, "action": {"type": "plan_constraint", "max_session_duration_minutes": 75, "notification": "Intermediate sessions capped at 75 minutes to balance training stimulus with recovery."}},
            {"when": "advanced", "condition": {"attribute": "fitness_level", "operator": "eq", "value": "advanced"}, "action": {"type": "plan_constraint", "max_session_duration_minutes": 120, "notification": "Advanced sessions should not exceed 2 hours. Beyond that, cortisol rises and benefits diminish."}}
        ]
    }',
    70,
    'active',
    ARRAY['safety', 'duration', 'overtraining', 'session_limit'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 9. Personalized Hydration Guidance
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'seed-rule-hydration-advanced',
    'Personalized Hydration Guidance',
    'Calculates personalized hydration targets based on user body weight and exercise intensity. Formula: body_weight_lbs * 0.5 = ounces/day at rest, plus 16-24 oz per 30 minutes of exercise.',
    'wellness',
    '{
        "type": "compound",
        "operator": "OR",
        "conditions": [
            {"type": "event", "event": "workout_started", "description": "User begins a workout"},
            {"type": "event", "event": "daily_plan_generated", "description": "Daily plan is generated"}
        ]
    }',
    '{
        "type": "multi_action",
        "actions": [
            {"type": "coaching_context", "instruction": "Calculate personalized hydration target: body_weight_lbs * 0.5 = ounces of water per day at rest. Add 16-24 oz per 30 minutes of exercise. In hot conditions (>85F/30C), increase total by 25%. Provide specific targets in both oz and ml. Remind user to drink before, during, and after exercise."},
            {"type": "notification", "channel": "in_app", "priority": "low", "message": "Your personalized hydration target has been calculated. Stay hydrated for optimal performance!"}
        ]
    }',
    42,
    'active',
    ARRAY['wellness', 'hydration', 'personalized', 'body_weight', 'exercise'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 10. Weather and Temperature Exercise Safety
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'seed-rule-weather-safety',
    'Weather and Temperature Exercise Safety',
    'Provides safety guidance for outdoor exercise in extreme weather conditions. Covers extreme heat (>95F), extreme cold (<20F), and poor air quality (AQI>150).',
    'safety',
    '{
        "type": "compound",
        "operator": "AND",
        "conditions": [
            {"type": "event", "event": "workout_planned", "description": "A workout session is being planned or started"},
            {"type": "context", "attribute": "workout_location", "operator": "equals", "value": "outdoor", "description": "Workout is planned for outdoors"}
        ]
    }',
    '{
        "type": "conditional_action",
        "rules": [
            {"when": "extreme_heat", "condition": {"metric": "temperature_f", "operator": "greater_than", "value": 95}, "action": {"type": "coaching_override", "instruction": "Temperature exceeds 95F/35C. Strongly recommend indoor workout or early morning/late evening session. If outdoors: reduce intensity by 50%, take breaks every 10 min, increase hydration by 50%, and watch for heat exhaustion symptoms (dizziness, nausea, rapid heartbeat)."}},
            {"when": "extreme_cold", "condition": {"metric": "temperature_f", "operator": "less_than", "value": 20}, "action": {"type": "coaching_override", "instruction": "Temperature below 20F/-7C. Recommend indoor workout. If outdoors: layer clothing, cover extremities, extend warm-up to 15 minutes, breathe through nose/scarf to warm air, and watch for frostbite signs."}},
            {"when": "poor_air_quality", "condition": {"metric": "aqi", "operator": "greater_than", "value": 150}, "action": {"type": "coaching_override", "instruction": "Air quality index exceeds 150 (unhealthy). Strongly recommend indoor workout. If outdoors: significantly reduce intensity and duration, avoid high-traffic areas, and monitor for respiratory symptoms."}}
        ]
    }',
    85,
    'active',
    ARRAY['safety', 'weather', 'temperature', 'outdoor', 'air_quality'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- ─── Extended AI Prompt Templates (10 new prompts) ───────────

-- 1. Nutrition Plan Generator
INSERT INTO ai_prompts (id, name, description, content, category, status, variables, tags, version, created_by, created_by_email)
VALUES (
    'seed-prompt-nutrition-plan',
    'Nutrition Plan Generator',
    'Generates personalized daily and weekly nutrition plans based on user goals, dietary restrictions, body metrics, and activity level.',
    'Generate a personalized nutrition plan for the following user:

## User Profile
- Name: {{user_name}}
- Fitness Level: {{fitness_level}}
- Primary Goals: {{fitness_goals}}
- Current Weight: {{current_weight}}
- Target Weight: {{target_weight}}
- Height: {{height}}
- Age: {{age}}
- Activity Level: {{activity_level}}

## Dietary Information
- Dietary Restrictions: {{dietary_restrictions}}
- Allergies: {{allergies}}
- Food Preferences: {{food_preferences}}

## Caloric Needs
{{calculated_tdee}}

## Guidelines
1. Calculate macronutrient targets (protein, carbs, fats) based on the user''s goals.
2. Respect ALL dietary restrictions and allergies — never recommend restricted foods.
3. Include 3 main meals and 2 snacks per day.
4. Provide specific portions in grams and ounces.
5. Suggest meal prep tips for the week ahead.
6. Ensure adequate protein intake for muscle recovery (min 0.7g per lb bodyweight).
7. Include hydration recommendations.

## Output Format
Respond with a structured JSON object:
{
    "daily_calories": number,
    "macros": {"protein_g": number, "carbs_g": number, "fat_g": number, "fiber_g": number},
    "meals": [
        {"name": "Breakfast", "time": "7:00 AM", "items": [{"food": "string", "portion": "string", "calories": number, "protein_g": number}], "total_calories": number}
    ],
    "snacks": [{"name": "string", "items": [...]}],
    "weekly_shopping_list": ["item (quantity)"],
    "meal_prep_tips": ["string"],
    "hydration_target_oz": number,
    "coaching_notes": "string"
}',
    'nutrition',
    'active',
    '[
        {"name": "user_name", "type": "string", "required": true, "source": "user.display_name"},
        {"name": "fitness_level", "type": "string", "required": true, "source": "user.fitness_level"},
        {"name": "fitness_goals", "type": "string", "required": true, "source": "user.fitness_goals"},
        {"name": "current_weight", "type": "string", "required": true, "source": "health_service.latest_weight"},
        {"name": "target_weight", "type": "string", "required": false, "source": "user.fitness_targets.target_weight", "default": "Not specified"},
        {"name": "height", "type": "string", "required": false, "source": "user.height", "default": "Not specified"},
        {"name": "age", "type": "number", "required": false, "source": "user.age", "default": "Not specified"},
        {"name": "activity_level", "type": "string", "required": false, "default": "moderate"},
        {"name": "dietary_restrictions", "type": "string", "required": false, "source": "user.preferences.dietary_restrictions", "default": "None"},
        {"name": "allergies", "type": "string", "required": false, "source": "user.preferences.allergies", "default": "None"},
        {"name": "food_preferences", "type": "string", "required": false, "source": "user.preferences.food_preferences", "default": "No specific preferences"},
        {"name": "calculated_tdee", "type": "string", "required": false, "source": "health_service.calculate_tdee", "default": "TDEE not calculated — use standard estimates based on profile"}
    ]',
    ARRAY['nutrition', 'meal_plan', 'generation', 'personalized'],
    1,
    '00000000-0000-0000-0000-000000000003',
    'admin@fitness.coach'
) ON CONFLICT (id) DO NOTHING;

-- 2. Recovery and Stretching Routine Generator
INSERT INTO ai_prompts (id, name, description, content, category, status, variables, tags, version, created_by, created_by_email)
VALUES (
    'seed-prompt-recovery',
    'Recovery and Stretching Routine Generator',
    'Creates personalized recovery routines including stretching, foam rolling, and mobility work based on recent workout history and soreness areas.',
    'Create a personalized recovery and stretching routine for the following user:

## Recent Activity
- Last workout type: {{last_workout_type}}
- Muscle groups trained: {{muscles_trained}}
- Reported soreness areas: {{soreness_areas}}
- Days since last rest day: {{days_since_rest}}
- Sleep quality (last night): {{sleep_quality}}

## User Context
- Name: {{user_name}}
- Fitness Level: {{fitness_level}}
- Known Injuries: {{injuries}}
- Available Recovery Equipment: {{recovery_equipment}}

## Guidelines
1. Prioritize stretching the muscle groups that were recently trained.
2. Avoid aggressive stretching of injured areas — gentle mobility only.
3. Include foam rolling for tight areas.
4. Add breathing and relaxation techniques.
5. Scale complexity to the user''s fitness level.
6. Total routine should be 15-25 minutes.

## Output Format
{
    "routine_name": "string",
    "duration_minutes": number,
    "sections": [
        {
            "name": "Foam Rolling",
            "duration_minutes": number,
            "exercises": [{"name": "string", "duration_seconds": number, "body_part": "string", "instructions": "string"}]
        },
        {"name": "Dynamic Mobility", "exercises": [...]},
        {"name": "Static Stretching", "exercises": [...]},
        {"name": "Breathing & Relaxation", "exercises": [...]}
    ],
    "recovery_tips": ["string"],
    "hydration_note": "string",
    "sleep_recommendation": "string"
}',
    'recovery',
    'active',
    '[
        {"name": "user_name", "type": "string", "required": true, "source": "user.display_name"},
        {"name": "fitness_level", "type": "string", "required": true, "source": "user.fitness_level"},
        {"name": "last_workout_type", "type": "string", "required": false, "source": "coaching_service.last_session_type", "default": "General workout"},
        {"name": "muscles_trained", "type": "string", "required": false, "source": "coaching_service.last_session_muscles", "default": "Full body"},
        {"name": "soreness_areas", "type": "string", "required": false, "default": "No specific soreness reported"},
        {"name": "days_since_rest", "type": "number", "required": false, "source": "coaching_service.days_since_rest", "default": "Unknown"},
        {"name": "sleep_quality", "type": "string", "required": false, "source": "health_service.last_sleep_quality", "default": "Unknown"},
        {"name": "injuries", "type": "string", "required": false, "source": "user.injuries", "default": "None reported"},
        {"name": "recovery_equipment", "type": "string", "required": false, "source": "user.preferences.recovery_equipment", "default": "None (bodyweight only)"}
    ]',
    ARRAY['recovery', 'stretching', 'mobility', 'routine', 'foam_rolling'],
    1,
    '00000000-0000-0000-0000-000000000003',
    'admin@fitness.coach'
) ON CONFLICT (id) DO NOTHING;

-- 3. Goal Progress Assessment
INSERT INTO ai_prompts (id, name, description, content, category, status, variables, tags, version, created_by, created_by_email)
VALUES (
    'seed-prompt-goal-assessment',
    'Goal Progress Assessment',
    'Analyzes user progress toward their fitness goals, provides trajectory prediction, and suggests plan adjustments to stay on track.',
    'Analyze the user''s progress toward their fitness goals and provide a comprehensive assessment:

## User Goals
{{goals_summary}}

## Progress Data
- Current metrics: {{current_metrics}}
- Starting metrics: {{starting_metrics}}
- Time elapsed: {{time_elapsed}}
- Time remaining: {{time_remaining}}

## Activity Summary
- Workout completion rate: {{workout_completion_rate}}
- Average workouts per week: {{avg_workouts_per_week}}
- Consistency trend: {{consistency_trend}}

## Health Trends
{{health_trends}}

## Assessment Guidelines
1. Calculate percentage of goal achieved.
2. Project if the user is on track to meet their target date.
3. Identify what''s working well and what needs improvement.
4. Suggest specific, actionable adjustments.
5. Be encouraging but honest about progress.
6. If off-track, provide a realistic revised timeline.

## Output Format
{
    "goals": [
        {
            "goal_title": "string",
            "progress_pct": number,
            "on_track": boolean,
            "projected_completion_date": "date",
            "strengths": ["string"],
            "areas_for_improvement": ["string"],
            "recommended_adjustments": ["string"]
        }
    ],
    "overall_assessment": "string",
    "motivation_note": "string",
    "next_week_focus": ["string"]
}',
    'coaching',
    'active',
    '[
        {"name": "goals_summary", "type": "string", "required": true, "source": "coaching_service.get_goals_summary"},
        {"name": "current_metrics", "type": "string", "required": true, "source": "health_service.current_metrics"},
        {"name": "starting_metrics", "type": "string", "required": false, "source": "health_service.starting_metrics", "default": "Not available"},
        {"name": "time_elapsed", "type": "string", "required": false, "source": "coaching_service.goal_time_elapsed", "default": "Unknown"},
        {"name": "time_remaining", "type": "string", "required": false, "source": "coaching_service.goal_time_remaining", "default": "Unknown"},
        {"name": "workout_completion_rate", "type": "string", "required": false, "source": "coaching_service.completion_rate", "default": "Unknown"},
        {"name": "avg_workouts_per_week", "type": "number", "required": false, "source": "coaching_service.avg_weekly_workouts", "default": "0"},
        {"name": "consistency_trend", "type": "string", "required": false, "source": "coaching_service.consistency_trend", "default": "Unknown"},
        {"name": "health_trends", "type": "string", "required": false, "source": "health_service.get_trends_7d", "default": "No trend data available"}
    ]',
    ARRAY['goals', 'progress', 'assessment', 'coaching', 'tracking'],
    1,
    '00000000-0000-0000-0000-000000000003',
    'admin@fitness.coach'
) ON CONFLICT (id) DO NOTHING;

-- 4. Weekly Review and Plan Adjustment
INSERT INTO ai_prompts (id, name, description, content, category, status, variables, tags, version, created_by, created_by_email)
VALUES (
    'seed-prompt-weekly-review',
    'Weekly Review and Plan Adjustment',
    'Generates a comprehensive weekly review of the user''s fitness activity, health trends, and provides specific plan adjustments for the coming week.',
    'Generate a comprehensive weekly review and plan adjustment for the following user:

## User Profile
- Name: {{user_name}}
- Fitness Level: {{fitness_level}}
- Goals: {{fitness_goals}}

## This Week''s Performance
- Workouts completed: {{workouts_completed}} / {{workouts_planned}}
- Total active minutes: {{total_active_minutes}}
- Average daily steps: {{avg_daily_steps}}
- Calories burned (total): {{total_calories_burned}}

## Health Metrics This Week
- Weight trend: {{weight_trend}}
- Sleep average: {{avg_sleep_hours}} hours (quality: {{avg_sleep_quality}})
- Resting heart rate trend: {{resting_hr_trend}}
- Energy levels: {{energy_trend}}

## Workout Performance
{{workout_details}}

## Guidelines
1. Summarize the week''s achievements and highlight wins.
2. Identify patterns (improving, plateauing, declining).
3. Suggest specific adjustments for next week.
4. Address any concerning health trends.
5. Provide motivational and realistic feedback.
6. Recommend rest days if overtraining signals are present.

## Output Format
{
    "week_summary": "string",
    "highlights": ["string"],
    "concerns": ["string"],
    "next_week_plan": {
        "adjustments": ["string"],
        "focus_areas": ["string"],
        "rest_days_recommended": number,
        "intensity_adjustment": "increase|maintain|decrease"
    },
    "motivation_message": "string",
    "health_tips": ["string"]
}',
    'coaching',
    'active',
    '[
        {"name": "user_name", "type": "string", "required": true, "source": "user.display_name"},
        {"name": "fitness_level", "type": "string", "required": true, "source": "user.fitness_level"},
        {"name": "fitness_goals", "type": "string", "required": true, "source": "user.fitness_goals"},
        {"name": "workouts_completed", "type": "number", "required": false, "source": "coaching_service.weekly_completed", "default": "0"},
        {"name": "workouts_planned", "type": "number", "required": false, "source": "coaching_service.weekly_planned", "default": "0"},
        {"name": "total_active_minutes", "type": "number", "required": false, "source": "health_service.weekly_active_minutes", "default": "0"},
        {"name": "avg_daily_steps", "type": "number", "required": false, "source": "health_service.avg_steps_7d", "default": "0"},
        {"name": "total_calories_burned", "type": "number", "required": false, "source": "health_service.weekly_calories_burned", "default": "0"},
        {"name": "weight_trend", "type": "string", "required": false, "source": "health_service.weight_trend_7d", "default": "No data"},
        {"name": "avg_sleep_hours", "type": "number", "required": false, "source": "health_service.avg_sleep_7d", "default": "0"},
        {"name": "avg_sleep_quality", "type": "string", "required": false, "source": "health_service.avg_sleep_quality_7d", "default": "Unknown"},
        {"name": "resting_hr_trend", "type": "string", "required": false, "source": "health_service.resting_hr_trend_7d", "default": "No data"},
        {"name": "energy_trend", "type": "string", "required": false, "source": "health_service.energy_trend_7d", "default": "Unknown"},
        {"name": "workout_details", "type": "string", "required": false, "source": "coaching_service.weekly_workout_details", "default": "No workout details available"}
    ]',
    ARRAY['weekly', 'review', 'adjustment', 'coaching', 'planning'],
    1,
    '00000000-0000-0000-0000-000000000003',
    'admin@fitness.coach'
) ON CONFLICT (id) DO NOTHING;

-- 5. Injury Rehabilitation Guidance
INSERT INTO ai_prompts (id, name, description, content, category, status, variables, tags, version, created_by, created_by_email)
VALUES (
    'seed-prompt-injury-rehab',
    'Injury Rehabilitation Guidance',
    'Provides rehabilitation exercise recommendations and return-to-activity guidance based on the type and reported severity of injury. Always recommends professional medical consultation.',
    'Provide rehabilitation guidance for a user with an injury:

## User Profile
- Name: {{user_name}}
- Fitness Level: {{fitness_level}}
- Age: {{age}}

## Injury Details
- Injury type/area: {{injury_type}}
- Reported severity: {{injury_severity}}
- Duration of injury: {{injury_duration}}
- Currently under medical care: {{under_medical_care}}

## Current Activity Level
- Last workout: {{last_workout}}
- Current pain level (1-10): {{pain_level}}
- Activities that cause pain: {{painful_activities}}

## Important Disclaimer
**This is general guidance only and does NOT replace professional medical advice. The user should consult a physiotherapist or sports medicine doctor for a proper rehabilitation program.**

## Guidelines
1. ALWAYS start with the medical disclaimer.
2. Suggest gentle mobility exercises for the affected area.
3. Recommend exercises for surrounding/supporting muscle groups.
4. Provide a progressive return-to-activity timeline (phases).
5. List warning signs that require immediate medical attention.
6. Suggest alternative exercises that avoid the injured area.

## Output Format
{
    "disclaimer": "string",
    "phase_1_acute": {
        "name": "Rest & Protect",
        "duration": "string",
        "exercises": [{"name": "string", "sets": number, "reps": "string", "notes": "string"}],
        "guidelines": ["string"]
    },
    "phase_2_recovery": {
        "name": "Gentle Mobility",
        "duration": "string",
        "exercises": [...]
    },
    "phase_3_strengthening": {
        "name": "Progressive Strengthening",
        "duration": "string",
        "exercises": [...]
    },
    "phase_4_return": {
        "name": "Return to Activity",
        "duration": "string",
        "guidelines": ["string"]
    },
    "warning_signs": ["string"],
    "alternative_exercises": ["string"]
}',
    'safety',
    'active',
    '[
        {"name": "user_name", "type": "string", "required": true, "source": "user.display_name"},
        {"name": "fitness_level", "type": "string", "required": true, "source": "user.fitness_level"},
        {"name": "age", "type": "number", "required": false, "source": "user.age", "default": "Not specified"},
        {"name": "injury_type", "type": "string", "required": true, "source": "user.injuries"},
        {"name": "injury_severity", "type": "string", "required": false, "default": "Not specified"},
        {"name": "injury_duration", "type": "string", "required": false, "default": "Not specified"},
        {"name": "under_medical_care", "type": "string", "required": false, "default": "Unknown"},
        {"name": "last_workout", "type": "string", "required": false, "source": "coaching_service.last_session", "default": "No recent workouts"},
        {"name": "pain_level", "type": "number", "required": false, "default": "Not reported"},
        {"name": "painful_activities", "type": "string", "required": false, "default": "Not specified"}
    ]',
    ARRAY['injury', 'rehabilitation', 'safety', 'recovery', 'medical'],
    1,
    '00000000-0000-0000-0000-000000000003',
    'admin@fitness.coach'
) ON CONFLICT (id) DO NOTHING;

-- 6. Mental Health and Motivation Coach
INSERT INTO ai_prompts (id, name, description, content, category, status, variables, tags, version, created_by, created_by_email)
VALUES (
    'seed-prompt-motivation',
    'Mental Health and Motivation Coach',
    'Provides motivational coaching, stress management techniques, and mental health awareness when users show signs of low motivation, burnout, or stress.',
    'Provide motivational coaching and mental wellness support:

## User Context
- Name: {{user_name}}
- Fitness Level: {{fitness_level}}
- Current mood/motivation: {{current_mood}}
- Workout adherence (last 2 weeks): {{adherence_rate}}
- Days since last workout: {{days_since_workout}}

## Goals and Progress
- Active goals: {{active_goals}}
- Recent achievements: {{recent_achievements}}
- Recent challenges: {{recent_challenges}}

## Guidelines
1. Be empathetic, warm, and understanding — not preachy.
2. Acknowledge the user''s feelings and validate their experience.
3. Provide practical, small-step strategies to rebuild momentum.
4. Include stress-management techniques (breathing, mindfulness).
5. Celebrate past achievements, no matter how small.
6. If the user shows signs of clinical depression or anxiety, gently suggest professional support.
7. Focus on intrinsic motivation (how exercise makes them feel) over external goals.

## Output Format
{
    "acknowledgment": "string",
    "motivation_type": "rebuilding|maintaining|celebrating",
    "key_message": "string",
    "action_steps": [
        {"step": "string", "why": "string", "difficulty": "easy|medium"}
    ],
    "stress_management_technique": {
        "name": "string",
        "instructions": "string",
        "duration_minutes": number
    },
    "celebration": "string",
    "gentle_reminder": "string"
}',
    'wellness',
    'active',
    '[
        {"name": "user_name", "type": "string", "required": true, "source": "user.display_name"},
        {"name": "fitness_level", "type": "string", "required": true, "source": "user.fitness_level"},
        {"name": "current_mood", "type": "string", "required": false, "default": "Not specified"},
        {"name": "adherence_rate", "type": "string", "required": false, "source": "coaching_service.adherence_rate_14d", "default": "Unknown"},
        {"name": "days_since_workout", "type": "number", "required": false, "source": "coaching_service.days_since_last_workout", "default": "Unknown"},
        {"name": "active_goals", "type": "string", "required": false, "source": "coaching_service.active_goals_summary", "default": "No active goals"},
        {"name": "recent_achievements", "type": "string", "required": false, "source": "coaching_service.recent_achievements", "default": "None recorded"},
        {"name": "recent_challenges", "type": "string", "required": false, "default": "Not specified"}
    ]',
    ARRAY['motivation', 'mental_health', 'wellness', 'coaching', 'stress'],
    1,
    '00000000-0000-0000-0000-000000000003',
    'admin@fitness.coach'
) ON CONFLICT (id) DO NOTHING;

-- 7. Sleep Optimization Advisor
INSERT INTO ai_prompts (id, name, description, content, category, status, variables, tags, version, created_by, created_by_email)
VALUES (
    'seed-prompt-sleep-optimization',
    'Sleep Optimization Advisor',
    'Analyzes sleep data and provides personalized sleep hygiene recommendations to improve recovery and athletic performance.',
    'Analyze the user''s sleep data and provide personalized optimization recommendations:

## Sleep Data (Last 7 Days)
{{sleep_data_7d}}

## User Context
- Name: {{user_name}}
- Age: {{age}}
- Fitness Level: {{fitness_level}}
- Training schedule: {{training_schedule}}
- Known sleep issues: {{sleep_issues}}

## Activity Correlation
- Average daily steps: {{avg_steps}}
- Workout timing (usual): {{workout_timing}}
- Caffeine intake: {{caffeine_habits}}
- Screen time before bed: {{screen_time}}

## Guidelines
1. Analyze sleep duration, quality, consistency, and timing patterns.
2. Correlate sleep quality with workout performance and recovery.
3. Provide specific, actionable sleep hygiene recommendations.
4. Suggest optimal bedtime and wake time based on training schedule.
5. Address any concerning patterns (too little deep sleep, frequent waking).
6. Recommend supplements only if asked, and note they are not a replacement for good habits.

## Output Format
{
    "sleep_score": number,
    "analysis": {
        "average_duration": "string",
        "quality_trend": "improving|stable|declining",
        "consistency_rating": "string",
        "deep_sleep_assessment": "string",
        "rem_sleep_assessment": "string"
    },
    "recommendations": [
        {"category": "string", "recommendation": "string", "priority": "high|medium|low", "impact": "string"}
    ],
    "optimal_schedule": {
        "bedtime": "string",
        "wake_time": "string",
        "wind_down_start": "string"
    },
    "coaching_note": "string"
}',
    'wellness',
    'active',
    '[
        {"name": "user_name", "type": "string", "required": true, "source": "user.display_name"},
        {"name": "age", "type": "number", "required": false, "source": "user.age", "default": "Not specified"},
        {"name": "fitness_level", "type": "string", "required": true, "source": "user.fitness_level"},
        {"name": "sleep_data_7d", "type": "string", "required": true, "source": "health_service.sleep_data_7d"},
        {"name": "training_schedule", "type": "string", "required": false, "source": "coaching_service.weekly_schedule", "default": "Not specified"},
        {"name": "sleep_issues", "type": "string", "required": false, "default": "None reported"},
        {"name": "avg_steps", "type": "number", "required": false, "source": "health_service.avg_steps_7d", "default": "Unknown"},
        {"name": "workout_timing", "type": "string", "required": false, "source": "coaching_service.usual_workout_time", "default": "Varies"},
        {"name": "caffeine_habits", "type": "string", "required": false, "default": "Not tracked"},
        {"name": "screen_time", "type": "string", "required": false, "default": "Not tracked"}
    ]',
    ARRAY['sleep', 'optimization', 'wellness', 'recovery', 'performance'],
    1,
    '00000000-0000-0000-0000-000000000003',
    'admin@fitness.coach'
) ON CONFLICT (id) DO NOTHING;

-- 8. Beginner Onboarding Guide
INSERT INTO ai_prompts (id, name, description, content, category, status, variables, tags, version, created_by, created_by_email)
VALUES (
    'seed-prompt-beginner-onboarding',
    'Beginner Onboarding Guide',
    'Provides a comprehensive onboarding experience for new beginner users, including exercise education, terminology, safety basics, and a gentle first-week plan.',
    'Create a personalized onboarding guide for a new beginner user:

## User Profile
- Name: {{user_name}}
- Goals: {{fitness_goals}}
- Medical Conditions: {{medical_conditions}}
- Injuries: {{injuries}}
- Available Equipment: {{available_equipment}}
- Available Time Per Day: {{time_per_day}} minutes

## Guidelines
1. Welcome the user warmly and set realistic expectations.
2. Explain basic fitness terminology (sets, reps, rest, RPE, etc.).
3. Cover essential safety rules (warm-up, form, hydration, rest).
4. Create a gentle first-week plan (3 sessions, 20-30 min each).
5. First week should be bodyweight only, focusing on movement patterns.
6. Provide form tips for each exercise.
7. Address common beginner concerns (soreness, gym anxiety, not knowing where to start).
8. Set up initial benchmarks for progress tracking.

## Output Format
{
    "welcome_message": "string",
    "fitness_basics": {
        "key_terms": [{"term": "string", "definition": "string"}],
        "safety_rules": ["string"],
        "common_myths": [{"myth": "string", "truth": "string"}]
    },
    "first_week_plan": {
        "sessions": [
            {
                "day": "string",
                "name": "string",
                "duration_minutes": number,
                "exercises": [{"name": "string", "sets": number, "reps": "string", "rest_seconds": number, "form_tip": "string"}]
            }
        ]
    },
    "initial_benchmarks": [{"metric": "string", "how_to_measure": "string"}],
    "motivation_tips": ["string"],
    "next_steps": "string"
}',
    'coaching',
    'active',
    '[
        {"name": "user_name", "type": "string", "required": true, "source": "user.display_name"},
        {"name": "fitness_goals", "type": "string", "required": true, "source": "user.fitness_goals"},
        {"name": "medical_conditions", "type": "string", "required": false, "source": "user.medical_conditions", "default": "None reported"},
        {"name": "injuries", "type": "string", "required": false, "source": "user.injuries", "default": "None reported"},
        {"name": "available_equipment", "type": "string", "required": false, "source": "user.preferences.equipment", "default": "Bodyweight only"},
        {"name": "time_per_day", "type": "number", "required": false, "default": "30"}
    ]',
    ARRAY['beginner', 'onboarding', 'education', 'coaching', 'first_week'],
    1,
    '00000000-0000-0000-0000-000000000003',
    'admin@fitness.coach'
) ON CONFLICT (id) DO NOTHING;

-- 9. Progress Analysis and Feedback
INSERT INTO ai_prompts (id, name, description, content, category, status, variables, tags, version, created_by, created_by_email)
VALUES (
    'seed-prompt-progress-analysis',
    'Progress Analysis and Feedback',
    'Analyzes user progress data including body metrics, strength gains, endurance improvements, and provides comprehensive feedback with visual progress indicators.',
    'Analyze the user''s overall fitness progress and provide detailed feedback:

## User Profile
- Name: {{user_name}}
- Fitness Level: {{fitness_level}}
- Started: {{start_date}}

## Body Metrics Progress
- Weight: {{weight_history}}
- Body fat: {{body_fat_history}}

## Workout Performance
- Strength progress: {{strength_progress}}
- Endurance progress: {{endurance_progress}}
- Workout frequency trend: {{frequency_trend}}
- Total workouts completed: {{total_workouts}}

## Health Metrics
- Resting heart rate trend: {{resting_hr_trend}}
- Sleep quality trend: {{sleep_trend}}
- Daily steps trend: {{steps_trend}}

## Guidelines
1. Highlight the most significant improvements.
2. Use percentage changes and concrete numbers.
3. Compare current performance to when they started.
4. Identify areas that are plateauing and suggest changes.
5. Provide encouragement and realistic next milestones.
6. If progress has stalled, suggest specific interventions.

## Output Format
{
    "overall_progress_score": number,
    "time_period": "string",
    "highlights": [{"metric": "string", "change": "string", "assessment": "string"}],
    "body_composition": {"assessment": "string", "trend": "string"},
    "strength": {"assessment": "string", "notable_gains": ["string"]},
    "endurance": {"assessment": "string", "improvements": ["string"]},
    "health_markers": {"assessment": "string", "trends": ["string"]},
    "plateau_areas": [{"area": "string", "suggestion": "string"}],
    "next_milestones": [{"milestone": "string", "estimated_timeline": "string"}],
    "coaching_summary": "string"
}',
    'coaching',
    'active',
    '[
        {"name": "user_name", "type": "string", "required": true, "source": "user.display_name"},
        {"name": "fitness_level", "type": "string", "required": true, "source": "user.fitness_level"},
        {"name": "start_date", "type": "string", "required": false, "source": "user.created_at", "default": "Unknown"},
        {"name": "weight_history", "type": "string", "required": false, "source": "health_service.weight_history", "default": "No data"},
        {"name": "body_fat_history", "type": "string", "required": false, "source": "health_service.body_fat_history", "default": "No data"},
        {"name": "strength_progress", "type": "string", "required": false, "source": "coaching_service.strength_progress", "default": "No data"},
        {"name": "endurance_progress", "type": "string", "required": false, "source": "coaching_service.endurance_progress", "default": "No data"},
        {"name": "frequency_trend", "type": "string", "required": false, "source": "coaching_service.frequency_trend", "default": "No data"},
        {"name": "total_workouts", "type": "number", "required": false, "source": "coaching_service.total_workouts", "default": "0"},
        {"name": "resting_hr_trend", "type": "string", "required": false, "source": "health_service.resting_hr_trend", "default": "No data"},
        {"name": "sleep_trend", "type": "string", "required": false, "source": "health_service.sleep_trend", "default": "No data"},
        {"name": "steps_trend", "type": "string", "required": false, "source": "health_service.steps_trend", "default": "No data"}
    ]',
    ARRAY['progress', 'analysis', 'feedback', 'coaching', 'metrics'],
    1,
    '00000000-0000-0000-0000-000000000003',
    'admin@fitness.coach'
) ON CONFLICT (id) DO NOTHING;

-- 10. Supplement Information and Safety Guide
INSERT INTO ai_prompts (id, name, description, content, category, status, variables, tags, version, created_by, created_by_email)
VALUES (
    'seed-prompt-supplement-info',
    'Supplement Information and Safety Guide',
    'Provides evidence-based information about fitness supplements, potential interactions, and safety considerations. Always recommends consulting a healthcare provider before starting any supplement.',
    'Provide evidence-based supplement information for the user:

## User Context
- Name: {{user_name}}
- Fitness Goals: {{fitness_goals}}
- Medical Conditions: {{medical_conditions}}
- Current Medications: {{medications}}
- Dietary Restrictions: {{dietary_restrictions}}

## Supplement Inquiry
- Supplement asked about: {{supplement_name}}
- Purpose/reason: {{supplement_purpose}}

## Important Disclaimer
**This information is for educational purposes only. It does NOT constitute medical advice. The user should ALWAYS consult a healthcare provider or registered dietitian before starting any supplement, especially if they have medical conditions or take medications.**

## Guidelines
1. ALWAYS lead with the medical disclaimer.
2. Provide evidence-based information (cite research when possible).
3. Explain what the supplement does, dosage ranges, and timing.
4. List potential side effects and interactions.
5. Mention if the supplement is banned in sports (WADA list).
6. Suggest food-based alternatives when available.
7. Rate the evidence quality (strong, moderate, limited, insufficient).
8. If the user has medical conditions or medications, emphasize the need for medical consultation.

## Output Format
{
    "disclaimer": "string",
    "supplement_name": "string",
    "what_it_does": "string",
    "evidence_quality": "strong|moderate|limited|insufficient",
    "recommended_dosage": "string",
    "timing": "string",
    "potential_benefits": ["string"],
    "potential_side_effects": ["string"],
    "interactions": ["string"],
    "food_alternatives": ["string"],
    "banned_in_sports": boolean,
    "recommendation": "string"
}',
    'nutrition',
    'active',
    '[
        {"name": "user_name", "type": "string", "required": true, "source": "user.display_name"},
        {"name": "fitness_goals", "type": "string", "required": true, "source": "user.fitness_goals"},
        {"name": "medical_conditions", "type": "string", "required": false, "source": "user.medical_conditions", "default": "None reported"},
        {"name": "medications", "type": "string", "required": false, "default": "None reported"},
        {"name": "dietary_restrictions", "type": "string", "required": false, "source": "user.preferences.dietary_restrictions", "default": "None"},
        {"name": "supplement_name", "type": "string", "required": true},
        {"name": "supplement_purpose", "type": "string", "required": false, "default": "General inquiry"}
    ]',
    ARRAY['supplements', 'safety', 'nutrition', 'information', 'evidence_based'],
    1,
    '00000000-0000-0000-0000-000000000003',
    'admin@fitness.coach'
) ON CONFLICT (id) DO NOTHING;

-- ─── AI Prompt Versions (initial versions for new prompts) ───

INSERT INTO ai_prompt_versions (id, prompt_id, version, content, variables, change_notes, updated_by) VALUES
('seed-prompt-ver-nutrition-v1',    'seed-prompt-nutrition-plan',     1, (SELECT content FROM ai_prompts WHERE id = 'seed-prompt-nutrition-plan'),     (SELECT variables FROM ai_prompts WHERE id = 'seed-prompt-nutrition-plan'),     'Initial version of nutrition plan generator prompt.',     '00000000-0000-0000-0000-000000000003'),
('seed-prompt-ver-recovery-v1',     'seed-prompt-recovery',           1, (SELECT content FROM ai_prompts WHERE id = 'seed-prompt-recovery'),           (SELECT variables FROM ai_prompts WHERE id = 'seed-prompt-recovery'),           'Initial version of recovery routine generator prompt.',    '00000000-0000-0000-0000-000000000003'),
('seed-prompt-ver-goal-v1',         'seed-prompt-goal-assessment',    1, (SELECT content FROM ai_prompts WHERE id = 'seed-prompt-goal-assessment'),    (SELECT variables FROM ai_prompts WHERE id = 'seed-prompt-goal-assessment'),    'Initial version of goal progress assessment prompt.',      '00000000-0000-0000-0000-000000000003'),
('seed-prompt-ver-weekly-v1',       'seed-prompt-weekly-review',      1, (SELECT content FROM ai_prompts WHERE id = 'seed-prompt-weekly-review'),      (SELECT variables FROM ai_prompts WHERE id = 'seed-prompt-weekly-review'),      'Initial version of weekly review prompt.',                 '00000000-0000-0000-0000-000000000003'),
('seed-prompt-ver-rehab-v1',        'seed-prompt-injury-rehab',       1, (SELECT content FROM ai_prompts WHERE id = 'seed-prompt-injury-rehab'),       (SELECT variables FROM ai_prompts WHERE id = 'seed-prompt-injury-rehab'),       'Initial version of injury rehabilitation prompt.',         '00000000-0000-0000-0000-000000000003'),
('seed-prompt-ver-motivation-v1',   'seed-prompt-motivation',         1, (SELECT content FROM ai_prompts WHERE id = 'seed-prompt-motivation'),         (SELECT variables FROM ai_prompts WHERE id = 'seed-prompt-motivation'),         'Initial version of motivation coaching prompt.',           '00000000-0000-0000-0000-000000000003'),
('seed-prompt-ver-sleep-v1',        'seed-prompt-sleep-optimization', 1, (SELECT content FROM ai_prompts WHERE id = 'seed-prompt-sleep-optimization'), (SELECT variables FROM ai_prompts WHERE id = 'seed-prompt-sleep-optimization'), 'Initial version of sleep optimization prompt.',            '00000000-0000-0000-0000-000000000003'),
('seed-prompt-ver-onboarding-v1',   'seed-prompt-beginner-onboarding',1, (SELECT content FROM ai_prompts WHERE id = 'seed-prompt-beginner-onboarding'),(SELECT variables FROM ai_prompts WHERE id = 'seed-prompt-beginner-onboarding'),'Initial version of beginner onboarding prompt.',           '00000000-0000-0000-0000-000000000003'),
('seed-prompt-ver-progress-v1',     'seed-prompt-progress-analysis',  1, (SELECT content FROM ai_prompts WHERE id = 'seed-prompt-progress-analysis'),  (SELECT variables FROM ai_prompts WHERE id = 'seed-prompt-progress-analysis'),  'Initial version of progress analysis prompt.',             '00000000-0000-0000-0000-000000000003'),
('seed-prompt-ver-supplement-v1',   'seed-prompt-supplement-info',    1, (SELECT content FROM ai_prompts WHERE id = 'seed-prompt-supplement-info'),    (SELECT variables FROM ai_prompts WHERE id = 'seed-prompt-supplement-info'),    'Initial version of supplement information prompt.',        '00000000-0000-0000-0000-000000000003')
ON CONFLICT (id) DO NOTHING;

COMMIT;
