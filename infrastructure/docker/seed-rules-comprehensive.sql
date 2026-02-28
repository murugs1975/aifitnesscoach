-- ============================================================
-- AI Fitness Coach - Comprehensive Rules Engine Seed Data
-- ============================================================
-- 50 new rules covering safety, health constraints, nutrition,
-- wellness/recovery, personalization, and engagement.
--
-- Designed to be idempotent: ON CONFLICT (id) DO NOTHING.
-- Run after seed-data.sql and seed-rules-prompts-extended.sql.
-- ============================================================

BEGIN;

-- ═══════════════════════════════════════════════════════════════
-- SECTION 1: SAFETY RULES (10 rules)
-- ═══════════════════════════════════════════════════════════════

-- 1. Blood Pressure Safety During Exercise
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'rule-safety-blood-pressure',
    'Blood Pressure Safety During Exercise',
    'Monitors blood pressure readings and restricts high-intensity exercise when systolic exceeds 160 mmHg or diastolic exceeds 100 mmHg. Recommends medical consultation for persistent hypertension.',
    'safety',
    '{
        "type": "compound",
        "operator": "OR",
        "conditions": [
            {"type": "threshold", "metric": "blood_pressure_systolic", "operator": "greater_than", "value": 160, "description": "Systolic BP exceeds 160 mmHg"},
            {"type": "threshold", "metric": "blood_pressure_diastolic", "operator": "greater_than", "value": 100, "description": "Diastolic BP exceeds 100 mmHg"}
        ]
    }',
    '{
        "type": "multi_action",
        "actions": [
            {"type": "coaching_override", "instruction": "User has elevated blood pressure. Do NOT recommend high-intensity exercise, heavy lifting, or exercises involving Valsalva maneuver. Limit to light walking, gentle stretching, or breathing exercises until BP normalizes. Suggest monitoring BP before and after exercise."},
            {"type": "exercise_filter", "filter_mode": "exclude", "exercises": ["heavy_deadlift", "heavy_squat", "leg_press_max", "sprint", "burpees", "battle_ropes", "isometric_holds"]},
            {"type": "notification", "channel": "push", "priority": "high", "message": "Your blood pressure reading is elevated. High-intensity exercise has been restricted for your safety. Please consult your healthcare provider."},
            {"type": "log", "severity": "warning", "category": "health_safety"}
        ]
    }',
    97,
    'active',
    ARRAY['safety', 'blood_pressure', 'hypertension', 'critical'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 2. Dehydration Risk Detection
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'rule-safety-dehydration-risk',
    'Dehydration Risk Detection',
    'Detects potential dehydration risk based on elevated resting heart rate combined with low water intake or high workout intensity. Triggers hydration warnings and workout modification.',
    'safety',
    '{
        "type": "compound",
        "operator": "AND",
        "conditions": [
            {"type": "threshold", "metric": "resting_heart_rate", "operator": "greater_than", "value_formula": "user.baseline_resting_hr * 1.15", "fallback_value": 85, "description": "Resting HR elevated 15% above baseline"},
            {"type": "daily_metric", "metric": "water_intake_oz", "operator": "less_than", "value": 32, "description": "Water intake below 32 oz for the day"}
        ]
    }',
    '{
        "type": "multi_action",
        "actions": [
            {"type": "notification", "channel": "push", "priority": "high", "message": "Dehydration risk detected! Your resting heart rate is elevated and water intake is low. Please hydrate before exercising."},
            {"type": "coaching_override", "instruction": "User shows signs of dehydration (elevated resting HR + low water intake). Recommend drinking 16-24 oz water and waiting 30 minutes before any exercise. If exercising, reduce intensity by 30% and take water breaks every 10 minutes. Watch for dizziness, dark urine, or headache."},
            {"type": "plan_constraint", "reduce_intensity_pct": 30, "mandatory_water_breaks_every_minutes": 10},
            {"type": "log", "severity": "warning", "category": "health_safety"}
        ]
    }',
    94,
    'active',
    ARRAY['safety', 'dehydration', 'hydration', 'heart_rate'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 3. Overtraining Syndrome Detection
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'rule-safety-overtraining-syndrome',
    'Overtraining Syndrome Detection',
    'Detects signs of overtraining syndrome through multiple indicators: persistent elevated resting HR, declining performance, poor sleep quality, and excessive training volume over 2 weeks.',
    'safety',
    '{
        "type": "compound",
        "operator": "AND",
        "conditions": [
            {"type": "aggregate", "metric": "resting_heart_rate", "aggregation": "average", "period_days": 7, "operator": "greater_than", "value_formula": "user.baseline_resting_hr * 1.10", "fallback_value": 80, "description": "7-day average resting HR elevated 10%+ above baseline"},
            {"type": "aggregate", "metric": "sleep_quality_score", "aggregation": "average", "period_days": 7, "operator": "less_than", "value": 60, "description": "Average sleep quality below 60/100 for the past week"},
            {"type": "aggregate", "metric": "workout_sessions", "aggregation": "count", "period_days": 14, "operator": "greater_than", "value": 12, "description": "More than 12 workout sessions in 14 days"}
        ]
    }',
    '{
        "type": "multi_action",
        "actions": [
            {"type": "notification", "channel": "push", "priority": "high", "message": "Warning: Multiple signs of overtraining detected. Your body needs recovery. We strongly recommend taking 3-5 days of rest or very light activity."},
            {"type": "coaching_override", "instruction": "User shows overtraining syndrome indicators: elevated resting HR, poor sleep, and excessive training volume. Prescribe mandatory 3-5 day recovery period. Allow only light walking, gentle yoga, or stretching. Monitor resting HR daily. Return to training only when resting HR normalizes and sleep quality improves above 70."},
            {"type": "plan_adjustment", "adjustment": "forced_recovery", "recovery_days": 5, "max_allowed_activity": "light_walking_yoga"},
            {"type": "log", "severity": "warning", "category": "overtraining_detection"}
        ]
    }',
    96,
    'active',
    ARRAY['safety', 'overtraining', 'recovery', 'heart_rate', 'sleep'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 4. Heart Rate Age-Based Zones Safety
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'rule-safety-hr-age-warning',
    'Age-Based Heart Rate Warning Zones',
    'Provides tiered warnings when heart rate approaches or exceeds safe thresholds based on age. Warning at 85% max HR, alert at 90% max HR, critical at 95% max HR.',
    'safety',
    '{
        "type": "event",
        "event": "workout_in_progress",
        "has_heart_rate_data": true,
        "description": "Heart rate data available during active workout"
    }',
    '{
        "type": "conditional_action",
        "rules": [
            {"when": "caution_zone", "condition": {"metric": "heart_rate_pct_max", "range": [85, 90]}, "action": {"type": "notification", "channel": "in_app", "priority": "medium", "message": "Your heart rate is at 85-90% of your estimated max. Consider reducing intensity slightly."}},
            {"when": "warning_zone", "condition": {"metric": "heart_rate_pct_max", "range": [90, 95]}, "action": {"type": "notification", "channel": "push", "priority": "high", "message": "Your heart rate is at 90-95% of max. Slow down and take a breather. Sustained effort at this level is not recommended outside of short intervals."}},
            {"when": "critical_zone", "condition": {"metric": "heart_rate_pct_max", "operator": "greater_than", "value": 95}, "action": {"type": "coaching_override", "instruction": "Heart rate critical. Immediately reduce intensity or stop exercise. Sit down, breathe deeply, hydrate. If symptoms like chest pain, dizziness, or nausea occur, seek emergency help."}}
        ]
    }',
    99,
    'active',
    ARRAY['safety', 'heart_rate', 'age', 'zones', 'critical'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 5. Medication Interaction Safety
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'rule-safety-medication-interactions',
    'Medication Interaction Safety',
    'Adjusts exercise recommendations based on common medications that affect exercise capacity or safety, such as beta-blockers, blood thinners, insulin, and statins.',
    'safety',
    '{
        "type": "user_attribute",
        "attribute": "medications",
        "operator": "is_not_empty",
        "description": "User has one or more medications listed in their profile"
    }',
    '{
        "type": "conditional_action",
        "rules": [
            {"when": "beta_blockers", "condition": {"attribute": "medications", "operator": "contains_any", "value": ["beta_blocker", "metoprolol", "atenolol", "propranolol"]}, "action": {"type": "coaching_context", "instruction": "User takes beta-blockers. Heart rate is NOT a reliable intensity indicator. Use Rate of Perceived Exertion (RPE 1-10) instead. Target RPE 4-6 for moderate exercise. Avoid sudden position changes (orthostatic hypotension). Allow longer warm-up."}},
            {"when": "blood_thinners", "condition": {"attribute": "medications", "operator": "contains_any", "value": ["warfarin", "blood_thinner", "anticoagulant", "aspirin_therapy"]}, "action": {"type": "coaching_context", "instruction": "User takes blood thinners. Avoid contact sports and activities with high fall risk. Bruising and bleeding risk is elevated. No exercises that cause straining or excessive impact. Prefer controlled, low-impact movements."}},
            {"when": "insulin", "condition": {"attribute": "medications", "operator": "contains_any", "value": ["insulin", "metformin", "diabetes_medication"]}, "action": {"type": "coaching_context", "instruction": "User takes diabetes medication. Monitor blood glucose before, during, and after exercise. Have fast-acting carbs available. Avoid exercise if glucose < 100 mg/dL or > 300 mg/dL. Reduce insulin dose on exercise days per doctor guidance."}},
            {"when": "statins", "condition": {"attribute": "medications", "operator": "contains_any", "value": ["statin", "atorvastatin", "rosuvastatin"]}, "action": {"type": "coaching_context", "instruction": "User takes statins. Monitor for unusual muscle pain, cramping, or weakness (rhabdomyolysis risk). Start new exercises gradually. Report persistent muscle soreness to doctor. Ensure adequate hydration."}}
        ]
    }',
    93,
    'active',
    ARRAY['safety', 'medications', 'beta_blockers', 'blood_thinners', 'insulin', 'medical'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 6. Beginner Intensity Ramp-Up Safety
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'rule-safety-beginner-ramp-up',
    'Beginner Intensity Ramp-Up Safety',
    'For new users in their first 4 weeks of training, enforces a gradual intensity ramp-up schedule: Week 1 at 50% intensity, Week 2 at 60%, Week 3 at 70%, Week 4 at 80%.',
    'safety',
    '{
        "type": "compound",
        "operator": "AND",
        "conditions": [
            {"type": "user_attribute", "attribute": "fitness_level", "operator": "equals", "value": "beginner", "description": "User is a beginner"},
            {"type": "user_attribute", "attribute": "account_age_days", "operator": "less_than_or_equal", "value": 28, "description": "Account created within last 28 days"}
        ]
    }',
    '{
        "type": "conditional_action",
        "rules": [
            {"when": "week_1", "condition": {"attribute": "account_age_days", "operator": "less_than_or_equal", "value": 7}, "action": {"type": "plan_constraint", "max_intensity_pct": 50, "max_session_duration_minutes": 25, "notification": "Week 1: Building your foundation. Sessions at 50% intensity and 25 minutes max."}},
            {"when": "week_2", "condition": {"attribute": "account_age_days", "range": [8, 14]}, "action": {"type": "plan_constraint", "max_intensity_pct": 60, "max_session_duration_minutes": 30, "notification": "Week 2: Stepping it up! Sessions at 60% intensity and 30 minutes max."}},
            {"when": "week_3", "condition": {"attribute": "account_age_days", "range": [15, 21]}, "action": {"type": "plan_constraint", "max_intensity_pct": 70, "max_session_duration_minutes": 35, "notification": "Week 3: Great progress! Sessions at 70% intensity and 35 minutes max."}},
            {"when": "week_4", "condition": {"attribute": "account_age_days", "range": [22, 28]}, "action": {"type": "plan_constraint", "max_intensity_pct": 80, "max_session_duration_minutes": 40, "notification": "Week 4: Almost there! Sessions at 80% intensity and 40 minutes max."}}
        ]
    }',
    88,
    'active',
    ARRAY['safety', 'beginner', 'ramp_up', 'intensity', 'onboarding'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 7. Post-Illness Return to Exercise
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'rule-safety-post-illness-return',
    'Post-Illness Return to Exercise Safety',
    'When a user reports recent illness or has had an extended break (7+ days) due to sickness, enforces a gradual return-to-exercise protocol with reduced intensity and volume.',
    'safety',
    '{
        "type": "compound",
        "operator": "OR",
        "conditions": [
            {"type": "user_attribute", "attribute": "recent_illness", "operator": "equals", "value": true, "description": "User has flagged recent illness"},
            {"type": "compound", "operator": "AND", "conditions": [
                {"type": "aggregate", "metric": "workout_sessions", "aggregation": "count", "period_days": 10, "operator": "equals", "value": 0, "description": "No workouts in the last 10 days"},
                {"type": "user_attribute", "attribute": "absence_reason", "operator": "equals", "value": "illness", "description": "User indicated illness as reason for absence"}
            ]}
        ]
    }',
    '{
        "type": "multi_action",
        "actions": [
            {"type": "coaching_override", "instruction": "User is returning from illness. Apply the neck-check rule: if symptoms were above the neck (cold, congestion) light exercise is okay. If below the neck (chest congestion, fever, body aches) require full symptom resolution before exercise. Start at 50% normal intensity for the first week back. No high-intensity or endurance work for at least 5 sessions."},
            {"type": "plan_constraint", "max_intensity_pct": 50, "max_session_duration_minutes": 30, "no_hiit": true, "gradual_return_sessions": 5},
            {"type": "notification", "channel": "in_app", "priority": "medium", "message": "Welcome back! Your workouts have been adjusted for a safe return after illness. We will gradually increase intensity over the next 5 sessions."}
        ]
    }',
    91,
    'active',
    ARRAY['safety', 'illness', 'return_to_exercise', 'gradual'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 8. Exercise Form Fatigue Alert
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'rule-safety-form-fatigue',
    'Exercise Form Fatigue Alert',
    'Alerts users when workout duration or rep count suggests form degradation risk. Extended sets and late-workout compound movements carry elevated injury risk.',
    'safety',
    '{
        "type": "compound",
        "operator": "OR",
        "conditions": [
            {"type": "threshold", "metric": "workout_elapsed_minutes", "operator": "greater_than", "value": 60, "description": "Workout has exceeded 60 minutes"},
            {"type": "threshold", "metric": "total_reps_completed", "operator": "greater_than", "value": 200, "description": "Total reps in session exceed 200"}
        ]
    }',
    '{
        "type": "multi_action",
        "actions": [
            {"type": "notification", "channel": "in_app", "priority": "medium", "message": "You have been training for a while. Fatigue can compromise your form. Focus on controlled movements or consider wrapping up."},
            {"type": "coaching_context", "instruction": "User has been exercising for an extended period or has accumulated high rep volume. Remind them to prioritize form over reps. Suggest reducing weight by 10-15% for remaining sets. Avoid introducing new compound movements at this stage of the workout. Encourage finishing with lighter isolation or stretching work."}
        ]
    }',
    72,
    'active',
    ARRAY['safety', 'form', 'fatigue', 'injury_prevention'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 9. Night Exercise Sleep Impact Warning
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'rule-safety-night-exercise',
    'Late-Night Exercise Sleep Impact Warning',
    'Warns users about the negative impact of high-intensity exercise within 2 hours of their typical bedtime. Suggests alternative low-intensity activities.',
    'safety',
    '{
        "type": "compound",
        "operator": "AND",
        "conditions": [
            {"type": "event", "event": "workout_started", "description": "User begins a workout"},
            {"type": "time_of_day", "operator": "within_hours_of_bedtime", "value": 2, "description": "Within 2 hours of user typical bedtime"}
        ]
    }',
    '{
        "type": "multi_action",
        "actions": [
            {"type": "notification", "channel": "in_app", "priority": "medium", "message": "Heads up: High-intensity exercise close to bedtime can disrupt your sleep. Consider a lighter workout like yoga, stretching, or a gentle walk."},
            {"type": "coaching_context", "instruction": "User is exercising within 2 hours of bedtime. Discourage HIIT, heavy lifting, or vigorous cardio. Recommend yoga, gentle stretching, foam rolling, or a light walk instead. Elevated core temperature and stimulation from intense exercise can delay sleep onset by 30-60 minutes."},
            {"type": "recommend", "alternatives": ["yoga", "stretching", "foam_rolling", "light_walk", "meditation"]}
        ]
    }',
    68,
    'active',
    ARRAY['safety', 'sleep', 'night_exercise', 'timing'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 10. Fasting Exercise Safety
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'rule-safety-fasting-exercise',
    'Fasting Exercise Safety Protocol',
    'Applies safety restrictions when a user exercises in a fasted state (no food intake for 8+ hours). Limits intensity and duration to prevent hypoglycemia.',
    'safety',
    '{
        "type": "compound",
        "operator": "AND",
        "conditions": [
            {"type": "event", "event": "workout_started", "description": "User begins a workout"},
            {"type": "daily_metric", "metric": "hours_since_last_meal", "operator": "greater_than", "value": 8, "description": "No meal logged in the past 8 hours"}
        ]
    }',
    '{
        "type": "multi_action",
        "actions": [
            {"type": "notification", "channel": "in_app", "priority": "medium", "message": "It appears you have not eaten in 8+ hours. Fasted training is limited to moderate intensity and 45 minutes max. Watch for dizziness or weakness."},
            {"type": "coaching_context", "instruction": "User is exercising fasted (8+ hours without food). Limit to low-moderate intensity (RPE 4-6). Cap session at 45 minutes. No heavy compound lifts. Prioritize steady-state cardio or light resistance. Have a fast-acting carb source nearby. Stop immediately if dizzy, shaky, or lightheaded. Recommend eating within 30 minutes post-workout."},
            {"type": "plan_constraint", "max_intensity": "moderate", "max_session_duration_minutes": 45, "no_heavy_compounds": true}
        ]
    }',
    86,
    'active',
    ARRAY['safety', 'fasting', 'nutrition', 'hypoglycemia'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- ═══════════════════════════════════════════════════════════════
-- SECTION 2: HEALTH CONSTRAINTS (8 rules)
-- ═══════════════════════════════════════════════════════════════

-- 11. Diabetes Exercise Management
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'rule-health-diabetes-management',
    'Diabetes Exercise Management',
    'Provides exercise guidance for users with Type 1 or Type 2 diabetes. Includes blood glucose monitoring requirements, hypo/hyperglycemia awareness, and carbohydrate management during exercise.',
    'health_constraints',
    '{
        "type": "user_attribute",
        "attribute": "medical_conditions",
        "operator": "contains_any",
        "value": ["type_1_diabetes", "type_2_diabetes", "diabetes", "prediabetes"],
        "description": "User has diabetes or prediabetes"
    }',
    '{
        "type": "multi_action",
        "actions": [
            {"type": "coaching_context", "instruction": "User has diabetes. CRITICAL: Check blood glucose before exercise. Do NOT exercise if glucose < 100 mg/dL (have 15-20g fast carbs first) or > 300 mg/dL (risk of ketoacidosis). Ideal pre-exercise range: 100-250 mg/dL. Keep fast-acting glucose (juice, glucose tabs) accessible at all times. For sessions >30 min, check glucose every 30 min. Post-exercise hypoglycemia can occur up to 24 hours later. Prefer moderate-intensity exercise. Avoid exercising during peak insulin action."},
            {"type": "plan_constraint", "require_pre_workout_glucose_check": true, "max_session_without_glucose_check_minutes": 30, "require_fast_carbs_available": true},
            {"type": "notification", "channel": "in_app", "priority": "high", "message": "Diabetes safety protocols are active. Please check your blood glucose before starting your workout."},
            {"type": "log", "severity": "info", "category": "health_constraints"}
        ]
    }',
    96,
    'active',
    ARRAY['health_constraints', 'diabetes', 'blood_glucose', 'medical'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 12. Hypertension Exercise Limits
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'rule-health-hypertension-limits',
    'Hypertension Exercise Modifications',
    'For users with diagnosed hypertension, limits isometric exercises, heavy lifting, and overhead movements. Promotes aerobic exercise and controlled breathing patterns.',
    'health_constraints',
    '{
        "type": "user_attribute",
        "attribute": "medical_conditions",
        "operator": "contains_any",
        "value": ["hypertension", "high_blood_pressure"],
        "description": "User has diagnosed hypertension"
    }',
    '{
        "type": "multi_action",
        "actions": [
            {"type": "exercise_filter", "filter_mode": "exclude", "exercises": ["heavy_deadlift", "leg_press_max", "overhead_press_heavy", "isometric_wall_sit", "planche", "heavy_squat", "inverted_row_weighted"]},
            {"type": "coaching_context", "instruction": "User has hypertension. Prioritize moderate-intensity aerobic exercise (brisk walking, cycling, swimming) for 30-45 minutes most days. Avoid heavy lifting above 80% 1RM. Never hold breath during exercise (no Valsalva maneuver). Avoid rapid position changes. Keep head above heart level. Emphasize exhaling during exertion phase. Monitor perceived exertion: keep at RPE 5-7. Resistance training is okay with lighter weights and higher reps (12-15)."},
            {"type": "plan_constraint", "max_weight_pct_1rm": 80, "min_reps_per_set": 12, "prefer_exercise_types": ["aerobic", "walking", "cycling", "swimming"], "avoid_valsalva": true},
            {"type": "notification", "channel": "in_app", "priority": "info", "message": "Your workout plan has been adapted for blood pressure management. Focus on controlled breathing throughout."}
        ]
    }',
    94,
    'active',
    ARRAY['health_constraints', 'hypertension', 'blood_pressure', 'aerobic'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 13. Asthma and Respiratory Conditions
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'rule-health-asthma-respiratory',
    'Asthma and Respiratory Condition Safety',
    'Provides exercise modifications for users with asthma or respiratory conditions. Includes pre-exercise inhaler reminders, environmental triggers awareness, and intensity management.',
    'health_constraints',
    '{
        "type": "user_attribute",
        "attribute": "medical_conditions",
        "operator": "contains_any",
        "value": ["asthma", "mild_asthma", "exercise_induced_asthma", "copd", "respiratory_condition"],
        "description": "User has asthma or respiratory condition"
    }',
    '{
        "type": "multi_action",
        "actions": [
            {"type": "coaching_context", "instruction": "User has asthma/respiratory condition. Remind to use rescue inhaler 15 min before exercise if prescribed. Extend warm-up to 10-15 minutes with gradual intensity increase. Avoid cold, dry air (recommend indoor exercise in winter). Avoid exercising near high-traffic areas or during high pollen counts. Prefer swimming (warm, humid air is beneficial), walking, or cycling. HIIT is possible but with longer rest intervals. Always have rescue inhaler accessible. Stop immediately if wheezing, chest tightness, or excessive breathlessness occurs."},
            {"type": "plan_constraint", "required_warmup_minutes": 10, "gradual_intensity_increase": true, "require_rescue_inhaler_accessible": true},
            {"type": "notification", "channel": "in_app", "priority": "info", "message": "Asthma safety protocols active. Remember your inhaler and allow extra warm-up time."}
        ]
    }',
    92,
    'active',
    ARRAY['health_constraints', 'asthma', 'respiratory', 'inhaler'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 14. Cardiac Condition Exercise Protocol
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'rule-health-cardiac-conditions',
    'Cardiac Condition Exercise Protocol',
    'Strict exercise limitations for users with heart conditions. Requires medical clearance, limits intensity, and provides continuous heart rate monitoring guidance.',
    'health_constraints',
    '{
        "type": "user_attribute",
        "attribute": "medical_conditions",
        "operator": "contains_any",
        "value": ["heart_disease", "cardiac_condition", "arrhythmia", "heart_failure", "post_cardiac_event", "angina"],
        "description": "User has a cardiac condition"
    }',
    '{
        "type": "multi_action",
        "actions": [
            {"type": "coaching_override", "instruction": "CRITICAL: User has a cardiac condition. All exercise must be approved by their cardiologist. Do NOT recommend any exercise without confirmed medical clearance. If clearance is given, limit to prescribed heart rate zones only. No sudden high-intensity bursts. Extended warm-up (15 min) and cool-down (15 min) mandatory. No isometric holds. No exercises that involve straining or breath-holding. Monitor for chest pain, unusual shortness of breath, dizziness, or irregular heartbeat. If any symptoms occur, stop immediately and seek medical attention."},
            {"type": "exercise_filter", "filter_mode": "exclude", "exercises": ["sprint", "burpees", "heavy_deadlift", "heavy_squat", "box_jump", "battle_ropes", "muscle_up", "power_clean", "sled_push"]},
            {"type": "plan_constraint", "require_medical_clearance": true, "max_intensity": "light_to_moderate", "required_warmup_minutes": 15, "required_cooldown_minutes": 15, "continuous_hr_monitoring": true},
            {"type": "notification", "channel": "push", "priority": "critical", "message": "Cardiac safety protocols active. Please ensure you have medical clearance for exercise. All workouts are limited to your cardiologist-approved intensity."},
            {"type": "log", "severity": "critical", "category": "cardiac_safety"}
        ]
    }',
    99,
    'active',
    ARRAY['health_constraints', 'cardiac', 'heart_disease', 'medical_clearance', 'critical'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 15. Arthritis and Joint Condition Modifications
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'rule-health-arthritis-joints',
    'Arthritis and Joint Condition Modifications',
    'Modifies exercise selection and parameters for users with arthritis or chronic joint conditions. Emphasizes low-impact movements, range-of-motion work, and aquatic exercise.',
    'health_constraints',
    '{
        "type": "user_attribute",
        "attribute": "medical_conditions",
        "operator": "contains_any",
        "value": ["arthritis", "rheumatoid_arthritis", "osteoarthritis", "joint_condition", "joint_pain"],
        "description": "User has arthritis or chronic joint condition"
    }',
    '{
        "type": "multi_action",
        "actions": [
            {"type": "exercise_filter", "filter_mode": "exclude", "exercises": ["jump_squat", "box_jump", "running", "burpees", "jump_rope", "plyometric_lunge", "heavy_squat", "deep_squat"]},
            {"type": "coaching_context", "instruction": "User has arthritis/joint condition. Prioritize low-impact activities: swimming, water aerobics, cycling, elliptical. Include daily range-of-motion exercises. Strength training with lighter weights and higher reps (15-20). Avoid high-impact, jarring movements. Exercise when joints feel least stiff (often mid-morning after warm-up). Apply heat before exercise and ice after if needed. Respect pain: if a joint hurts during exercise, modify or skip that movement. Gentle stretching daily. Consider yoga or tai chi for mobility."},
            {"type": "plan_constraint", "prefer_low_impact": true, "include_range_of_motion": true, "max_impact_level": "low", "min_reps_per_set": 15},
            {"type": "notification", "channel": "in_app", "priority": "info", "message": "Joint-friendly modifications are active. Your workouts focus on low-impact exercises and gentle mobility."}
        ]
    }',
    90,
    'active',
    ARRAY['health_constraints', 'arthritis', 'joints', 'low_impact', 'mobility'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 16. Obesity-Specific Exercise Modifications
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'rule-health-obesity-modifications',
    'Obesity-Specific Exercise Modifications',
    'Provides exercise modifications for users with BMI >= 35. Focuses on joint protection, seated/supported alternatives, and gradual progression to prevent injuries.',
    'health_constraints',
    '{
        "type": "user_attribute",
        "attribute": "bmi",
        "operator": "greater_than_or_equal",
        "value": 35,
        "description": "User BMI is 35 or above (Class II/III obesity)"
    }',
    '{
        "type": "multi_action",
        "actions": [
            {"type": "exercise_filter", "filter_mode": "exclude", "exercises": ["running", "jump_squat", "box_jump", "burpees", "jump_rope", "mountain_climbers", "high_knees", "plyometric_lunge"]},
            {"type": "coaching_context", "instruction": "User has elevated BMI (35+). Protect joints by avoiding high-impact activities. Recommend: water-based exercise (reduces joint load by 90%), recumbent cycling, seated exercises, resistance bands, and walking on flat surfaces. Start with 10-15 minute sessions and build to 30 minutes over 4-6 weeks. Provide seated or supported alternatives for all exercises. Focus on consistency over intensity. Celebrate every movement. Watch for shortness of breath, joint pain, or skin chafing. Recommend proper supportive footwear."},
            {"type": "plan_constraint", "prefer_exercise_types": ["swimming", "water_aerobics", "recumbent_bike", "seated_exercises", "walking"], "initial_session_duration_minutes": 15, "provide_seated_alternatives": true, "gradual_duration_increase": true},
            {"type": "notification", "channel": "in_app", "priority": "info", "message": "Your workout plan has been customized with joint-friendly, supportive exercises. Every step counts!"}
        ]
    }',
    89,
    'active',
    ARRAY['health_constraints', 'obesity', 'bmi', 'low_impact', 'joint_protection'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 17. Chronic Fatigue Syndrome Exercise Protocol
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'rule-health-chronic-fatigue',
    'Chronic Fatigue Syndrome Exercise Protocol',
    'Carefully manages exercise for users with chronic fatigue syndrome (CFS/ME). Prevents post-exertional malaise through strict intensity and duration limits with emphasis on pacing.',
    'health_constraints',
    '{
        "type": "user_attribute",
        "attribute": "medical_conditions",
        "operator": "contains_any",
        "value": ["chronic_fatigue", "cfs", "me_cfs", "fibromyalgia"],
        "description": "User has chronic fatigue syndrome or fibromyalgia"
    }',
    '{
        "type": "multi_action",
        "actions": [
            {"type": "coaching_override", "instruction": "CRITICAL: User has CFS/ME or fibromyalgia. Post-exertional malaise (PEM) is the primary concern. NEVER push through fatigue. Use pacing strategy: exercise at 50-60% of what feels manageable. Start with 5-minute sessions and increase by 1-2 minutes per week ONLY if no PEM occurs within 24-48 hours. If PEM occurs, reduce to last tolerated level. Prefer gentle walking, light stretching, or tai chi. No HIIT, no vigorous exercise. Best time to exercise: when energy is highest. Stop well before exhaustion. Rest days between exercise days are mandatory."},
            {"type": "plan_constraint", "max_intensity": "light", "initial_session_duration_minutes": 5, "max_session_duration_minutes": 20, "mandatory_rest_days_between": true, "increment_minutes_per_week": 2},
            {"type": "notification", "channel": "in_app", "priority": "medium", "message": "CFS/ME pacing protocols active. Your sessions are carefully limited to prevent post-exertional malaise. Listen to your body."},
            {"type": "log", "severity": "info", "category": "health_constraints"}
        ]
    }',
    95,
    'active',
    ARRAY['health_constraints', 'chronic_fatigue', 'cfs', 'fibromyalgia', 'pacing'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 18. Back Problems Exercise Modifications
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'rule-health-back-problems',
    'Back Problems Exercise Modifications',
    'Modifies exercise selection for users with chronic back pain, herniated discs, sciatica, or spinal conditions. Eliminates spinal loading exercises and promotes core stability.',
    'health_constraints',
    '{
        "type": "compound",
        "operator": "OR",
        "conditions": [
            {"type": "user_attribute", "attribute": "medical_conditions", "operator": "contains_any", "value": ["herniated_disc", "sciatica", "spinal_stenosis", "chronic_back_pain", "scoliosis", "degenerative_disc"], "description": "User has back/spinal condition"},
            {"type": "user_attribute", "attribute": "injuries", "operator": "contains_any", "value": ["lower_back", "upper_back", "spine"], "description": "User has back injury"}
        ]
    }',
    '{
        "type": "multi_action",
        "actions": [
            {"type": "exercise_filter", "filter_mode": "exclude", "exercises": ["deadlift", "barbell_row", "good_morning", "sit_ups", "crunches", "leg_press_heavy", "overhead_squat", "barbell_back_squat", "toe_touches", "superman"]},
            {"type": "coaching_context", "instruction": "User has back problems. Eliminate all spinal compression and flexion-heavy exercises. Core stability is priority: bird-dog, dead bug, plank (short holds), pallof press. Strengthen glutes and hip stabilizers. Use neutral spine position for all movements. No loaded spinal flexion or extension. Hip hinge with bodyweight only until cleared. Swimming and walking are excellent. Avoid prolonged sitting during rest periods. If pain increases during any exercise, stop immediately."},
            {"type": "plan_constraint", "exclude_spinal_loading": true, "include_core_stability": true, "prefer_exercise_types": ["swimming", "walking", "core_stability", "hip_mobility"], "neutral_spine_required": true},
            {"type": "notification", "channel": "in_app", "priority": "info", "message": "Back-safe exercise modifications active. Your plan focuses on core stability and pain-free movements."}
        ]
    }',
    93,
    'active',
    ARRAY['health_constraints', 'back_pain', 'spine', 'core_stability', 'herniated_disc'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- ═══════════════════════════════════════════════════════════════
-- SECTION 3: NUTRITION RULES (10 rules)
-- ═══════════════════════════════════════════════════════════════

-- 19. Calorie Deficit Safety Limit
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'rule-nutrition-calorie-deficit-limit',
    'Calorie Deficit Safety Limit',
    'Prevents dangerous calorie deficits by alerting when daily intake drops below BMR or exceeds a 500-calorie deficit from TDEE. Ensures sustainable weight loss.',
    'nutrition',
    '{
        "type": "compound",
        "operator": "OR",
        "conditions": [
            {"type": "daily_metric", "metric": "calories_consumed", "operator": "less_than", "value_formula": "user.bmr", "fallback_value": 1200, "description": "Calorie intake below BMR"},
            {"type": "daily_metric", "metric": "calorie_deficit", "operator": "greater_than", "value": 500, "description": "Calorie deficit exceeds 500 kcal from TDEE"}
        ]
    }',
    '{
        "type": "multi_action",
        "actions": [
            {"type": "notification", "channel": "push", "priority": "high", "message": "Your calorie intake is too low! Eating below your BMR can slow your metabolism and harm your health. Please eat more to support your body."},
            {"type": "coaching_context", "instruction": "User''s calorie intake is dangerously low, below BMR or in excessive deficit. Never recommend deficits exceeding 500 kcal/day. Minimum intake: 1200 kcal for women, 1500 kcal for men. Explain metabolic adaptation risks. Suggest adding nutrient-dense foods (nuts, avocado, lean protein). If user is intentionally restricting, screen for disordered eating patterns and recommend professional guidance."},
            {"type": "log", "severity": "warning", "category": "nutrition_safety"}
        ]
    }',
    91,
    'active',
    ARRAY['nutrition', 'calories', 'deficit', 'safety', 'weight_loss'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 20. Pre-Workout Nutrition Timing
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'rule-nutrition-pre-workout-timing',
    'Pre-Workout Nutrition Timing',
    'Provides guidance on optimal pre-workout nutrition timing and macronutrient composition based on time until workout. Recommends different meals for 2-3hr, 1-2hr, and <1hr windows.',
    'nutrition',
    '{
        "type": "event",
        "event": "workout_scheduled_within_hours",
        "value": 3,
        "description": "Workout is scheduled within the next 3 hours"
    }',
    '{
        "type": "conditional_action",
        "rules": [
            {"when": "2_to_3_hours_before", "condition": {"metric": "hours_until_workout", "range": [2, 3]}, "action": {"type": "coaching_context", "instruction": "Workout in 2-3 hours. Recommend a balanced meal: lean protein (20-30g), complex carbs (40-60g), moderate fat. Examples: chicken breast with rice and vegetables, oatmeal with protein powder and banana."}},
            {"when": "1_to_2_hours_before", "condition": {"metric": "hours_until_workout", "range": [1, 2]}, "action": {"type": "coaching_context", "instruction": "Workout in 1-2 hours. Recommend a lighter meal: moderate protein (15-20g), easily digestible carbs (30-40g), low fat. Examples: Greek yogurt with fruit, turkey sandwich on white bread, protein smoothie with banana."}},
            {"when": "under_1_hour", "condition": {"metric": "hours_until_workout", "range": [0, 1]}, "action": {"type": "coaching_context", "instruction": "Workout in under 1 hour. Recommend only a small, easily digestible snack: simple carbs (15-25g) with minimal protein and fat. Examples: banana, rice cake with honey, handful of dried fruit, sports drink. Avoid fiber and fat to prevent GI distress."}}
        ]
    }',
    55,
    'active',
    ARRAY['nutrition', 'pre_workout', 'timing', 'meals', 'carbs'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 21. Post-Workout Recovery Nutrition
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'rule-nutrition-post-workout-recovery',
    'Post-Workout Recovery Nutrition Window',
    'Triggers post-workout nutrition guidance within the 30-minute anabolic window. Recommends protein and carb ratios based on workout type (strength vs cardio).',
    'nutrition',
    '{
        "type": "event",
        "event": "workout_completed",
        "description": "User has just completed a workout session"
    }',
    '{
        "type": "conditional_action",
        "rules": [
            {"when": "strength_workout", "condition": {"attribute": "workout_type", "operator": "in", "value": ["strength", "resistance", "hypertrophy"]}, "action": {"type": "coaching_context", "instruction": "Strength workout completed. Within 30-60 min, consume 20-40g protein + 30-50g fast-digesting carbs (3:1 to 4:1 carb:protein ratio). Examples: whey protein shake with banana, chocolate milk, chicken with white rice. This maximizes muscle protein synthesis and glycogen replenishment."}},
            {"when": "cardio_workout", "condition": {"attribute": "workout_type", "operator": "in", "value": ["cardio", "hiit", "endurance", "running"]}, "action": {"type": "coaching_context", "instruction": "Cardio workout completed. Within 30-60 min, prioritize carbohydrate replenishment: 40-60g carbs + 15-25g protein (4:1 carb:protein ratio). Glycogen stores are depleted. Examples: fruit smoothie with protein, bagel with peanut butter, rice with lean protein. Also replenish electrolytes: sodium, potassium, magnesium."}},
            {"when": "flexibility_workout", "condition": {"attribute": "workout_type", "operator": "in", "value": ["yoga", "stretching", "mobility"]}, "action": {"type": "coaching_context", "instruction": "Low-intensity session completed. No urgent refueling needed but a balanced snack with 10-15g protein within 1-2 hours is beneficial. Focus on hydration and anti-inflammatory foods (berries, leafy greens, turmeric)."}}
        ]
    }',
    58,
    'active',
    ARRAY['nutrition', 'post_workout', 'recovery', 'protein', 'carbs', 'timing'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 22. Daily Hydration Target
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'rule-nutrition-daily-hydration-target',
    'Daily Hydration Target Tracking',
    'Calculates and monitors personalized daily hydration targets based on body weight, activity level, and climate. Sends progressive reminders throughout the day.',
    'nutrition',
    '{
        "type": "compound",
        "operator": "AND",
        "conditions": [
            {"type": "time_of_day", "operator": "after", "value": "14:00", "description": "Afternoon check (2 PM)"},
            {"type": "daily_metric", "metric": "water_intake_pct_of_target", "operator": "less_than", "value": 50, "description": "Water intake below 50% of daily target by afternoon"}
        ]
    }',
    '{
        "type": "multi_action",
        "actions": [
            {"type": "notification", "channel": "in_app", "priority": "medium", "message": "Hydration check: You are behind on your water intake for today. Try to drink a glass of water now and set reminders for every hour."},
            {"type": "coaching_context", "instruction": "User is behind on hydration. Daily target: body weight (lbs) / 2 = ounces of water. Add 16-24 oz for every 30 minutes of exercise. Suggest practical strategies: carry a water bottle, set hourly reminders, flavor water with lemon or cucumber, eat water-rich foods (watermelon, cucumber, oranges). Dehydration impacts exercise performance, recovery, cognitive function, and metabolism."}
        ]
    }',
    45,
    'active',
    ARRAY['nutrition', 'hydration', 'water', 'daily_target', 'reminder'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 23. Protein Target by Goal Type
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'rule-nutrition-protein-by-goal',
    'Goal-Based Protein Target Calculator',
    'Calculates daily protein targets based on user fitness goals: muscle building (1.0-1.2g/lb), weight loss (0.8-1.0g/lb), endurance (0.6-0.8g/lb), general fitness (0.7-0.9g/lb).',
    'nutrition_rules',
    '{
        "type": "event",
        "event": "daily_plan_generated",
        "description": "Daily nutrition plan is being generated"
    }',
    '{
        "type": "conditional_action",
        "rules": [
            {"when": "muscle_building", "condition": {"attribute": "fitness_goals", "operator": "contains_any", "value": ["muscle_building", "hypertrophy", "strength"]}, "action": {"type": "coaching_context", "instruction": "Goal: muscle building. Protein target: 1.0-1.2g per pound of body weight daily. Distribute protein evenly across 4-5 meals (30-40g per meal). Include protein with every meal and snack. Leucine-rich sources (whey, eggs, chicken) are optimal. Consider casein protein before bed for overnight muscle protein synthesis."}},
            {"when": "weight_loss", "condition": {"attribute": "fitness_goals", "operator": "contains_any", "value": ["weight_loss", "fat_loss", "cutting"]}, "action": {"type": "coaching_context", "instruction": "Goal: weight loss. Protein target: 0.8-1.0g per pound of body weight daily. Higher protein during a deficit preserves muscle mass, increases satiety, and boosts thermogenesis. Prioritize lean protein sources: chicken breast, fish, egg whites, Greek yogurt, lean turkey. Protein should be 30-35% of total calories."}},
            {"when": "endurance", "condition": {"attribute": "fitness_goals", "operator": "contains_any", "value": ["endurance", "marathon", "cycling", "cardio"]}, "action": {"type": "coaching_context", "instruction": "Goal: endurance. Protein target: 0.6-0.8g per pound of body weight daily. Carbohydrates are your primary fuel (55-65% of calories). Protein supports recovery between long sessions. Focus on protein timing: immediately post-workout for recovery. Include anti-inflammatory foods."}},
            {"when": "general_fitness", "condition": {"attribute": "fitness_goals", "operator": "contains_any", "value": ["general_fitness", "flexibility", "wellness"]}, "action": {"type": "coaching_context", "instruction": "Goal: general fitness. Protein target: 0.7-0.9g per pound of body weight daily. Balanced macronutrient distribution: 25-30% protein, 40-50% carbs, 25-30% fat. Focus on whole foods, varied protein sources including plant-based options."}}
        ]
    }',
    62,
    'active',
    ARRAY['nutrition', 'protein', 'goals', 'macros', 'calculator'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 24. Fat Intake Minimum Threshold
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'rule-nutrition-fat-minimum',
    'Minimum Fat Intake Threshold',
    'Ensures daily fat intake does not drop below 20% of total calories (essential for hormone production, vitamin absorption, and brain function). Alerts when fat intake is chronically low.',
    'nutrition',
    '{
        "type": "compound",
        "operator": "AND",
        "conditions": [
            {"type": "aggregate", "metric": "fat_pct_of_calories", "aggregation": "average", "period_days": 7, "operator": "less_than", "value": 20, "description": "Average fat intake below 20% of calories over 7 days"},
            {"type": "daily_metric", "metric": "fat_consumed_grams", "operator": "less_than", "value_formula": "user.tdee * 0.20 / 9", "fallback_value": 44, "description": "Fat grams below minimum threshold"}
        ]
    }',
    '{
        "type": "multi_action",
        "actions": [
            {"type": "notification", "channel": "in_app", "priority": "medium", "message": "Your fat intake has been consistently low this week. Healthy fats are essential for hormone production, brain function, and vitamin absorption."},
            {"type": "coaching_context", "instruction": "User''s fat intake has been below 20% of total calories for 7+ days. This is too low for hormonal health. Minimum fat intake: 0.3g per pound of body weight or 20-25% of calories. Recommend adding healthy fat sources: avocado, nuts, olive oil, fatty fish (salmon), seeds, nut butter. Essential fatty acids (omega-3, omega-6) are critical for inflammation management and recovery. Very low-fat diets can impair testosterone production, vitamin absorption (A, D, E, K), and joint health."}
        ]
    }',
    64,
    'active',
    ARRAY['nutrition', 'fat', 'minimum', 'hormones', 'health'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 25. Fiber Intake Recommendation
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'rule-nutrition-fiber-intake',
    'Daily Fiber Intake Recommendation',
    'Monitors daily fiber intake and recommends 25-38g per day based on gender. Provides guidance when fiber is consistently below target.',
    'nutrition',
    '{
        "type": "aggregate",
        "metric": "fiber_consumed_grams",
        "aggregation": "average",
        "period_days": 7,
        "operator": "less_than",
        "value": 20,
        "description": "Average daily fiber intake below 20g over the past week"
    }',
    '{
        "type": "multi_action",
        "actions": [
            {"type": "notification", "channel": "in_app", "priority": "low", "message": "Your fiber intake has been low this week. Aim for 25-38g daily for digestive health, satiety, and heart health."},
            {"type": "coaching_context", "instruction": "User''s fiber intake is below recommended levels. Target: 25g/day for women, 38g/day for men. High-fiber foods to suggest: oats, beans, lentils, broccoli, berries, chia seeds, sweet potato, whole grains. Increase fiber gradually (5g per week) to avoid GI discomfort. Fiber aids satiety (great for weight loss), blood sugar regulation, and gut microbiome health. Ensure adequate water intake with increased fiber."}
        ]
    }',
    48,
    'active',
    ARRAY['nutrition', 'fiber', 'digestive_health', 'daily_target'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 26. Sugar Intake Limit
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'rule-nutrition-sugar-limit',
    'Added Sugar Intake Limit',
    'Monitors added sugar intake and warns when it exceeds 25g (women) or 36g (men) per day as recommended by the American Heart Association.',
    'nutrition_rules',
    '{
        "type": "daily_metric",
        "metric": "added_sugar_grams",
        "operator": "greater_than",
        "value": 36,
        "description": "Added sugar intake exceeds 36g in a day"
    }',
    '{
        "type": "multi_action",
        "actions": [
            {"type": "notification", "channel": "in_app", "priority": "medium", "message": "Your added sugar intake is above the recommended daily limit. High sugar intake can hinder your fitness goals and increase inflammation."},
            {"type": "coaching_context", "instruction": "User''s added sugar exceeds recommended limits (25g women, 36g men per AHA guidelines). High sugar intake causes energy crashes, increases inflammation, promotes fat storage, and impairs recovery. Suggest swaps: fruit instead of candy, sparkling water instead of soda, dark chocolate instead of milk chocolate, oats instead of sugary cereal. Distinguish natural sugars (fruit, dairy) from added sugars. Post-workout is the best time for simple sugars if needed."}
        ]
    }',
    52,
    'active',
    ARRAY['nutrition', 'sugar', 'limit', 'inflammation', 'health'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 27. Meal Frequency and Timing
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'rule-nutrition-meal-timing',
    'Optimal Meal Frequency and Timing',
    'Monitors meal spacing and provides guidance on optimal eating frequency for performance and recovery. Alerts when large gaps between meals may impact energy and metabolism.',
    'nutrition',
    '{
        "type": "daily_metric",
        "metric": "hours_between_meals_max",
        "operator": "greater_than",
        "value": 6,
        "description": "Gap between meals exceeds 6 hours during waking hours"
    }',
    '{
        "type": "multi_action",
        "actions": [
            {"type": "notification", "channel": "in_app", "priority": "low", "message": "It has been over 6 hours since your last meal. Regular eating supports stable energy, blood sugar control, and muscle recovery."},
            {"type": "coaching_context", "instruction": "User has a large gap between meals (6+ hours during waking hours). For most fitness goals, eating every 3-4 hours optimizes: muscle protein synthesis (protein doses of 20-40g), energy stability, blood sugar management, and nutrient absorption. Recommend 3 main meals + 2 snacks. Pre-bed protein (casein) supports overnight recovery. Exception: if user follows intermittent fasting intentionally, respect their eating window but ensure adequate nutrition during that window."}
        ]
    }',
    38,
    'active',
    ARRAY['nutrition', 'meal_timing', 'frequency', 'energy', 'blood_sugar'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 28. Carb Cycling for Athletes
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'rule-nutrition-carb-cycling',
    'Athletic Carbohydrate Cycling',
    'Provides carbohydrate cycling recommendations for advanced athletes, adjusting carb intake based on training day type: high carb on intense days, moderate on light days, low on rest days.',
    'nutrition_rules',
    '{
        "type": "compound",
        "operator": "AND",
        "conditions": [
            {"type": "user_attribute", "attribute": "fitness_level", "operator": "in", "value": ["advanced"], "description": "User is advanced level"},
            {"type": "user_attribute", "attribute": "fitness_goals", "operator": "contains_any", "value": ["muscle_building", "endurance", "body_composition", "athletic_performance"], "description": "Performance or composition goal"}
        ]
    }',
    '{
        "type": "conditional_action",
        "rules": [
            {"when": "heavy_training_day", "condition": {"attribute": "today_workout_intensity", "operator": "in", "value": ["high", "very_high"]}, "action": {"type": "coaching_context", "instruction": "High-intensity training day. HIGH CARB day: 2.5-3.5g carbs per pound body weight. Front-load carbs around workout: 40% pre/intra/post workout, 60% rest of day. Prioritize complex carbs (rice, oats, sweet potato) with simple carbs (fruit, honey) peri-workout."}},
            {"when": "moderate_training_day", "condition": {"attribute": "today_workout_intensity", "operator": "in", "value": ["moderate"]}, "action": {"type": "coaching_context", "instruction": "Moderate training day. MODERATE CARB day: 1.5-2.0g carbs per pound body weight. Focus carbs around workout window. Choose complex carbs throughout the day. Keep protein consistent at goal level."}},
            {"when": "rest_day", "condition": {"attribute": "today_workout_intensity", "operator": "in", "value": ["none", "rest", "active_recovery"]}, "action": {"type": "coaching_context", "instruction": "Rest day. LOW CARB day: 0.5-1.0g carbs per pound body weight. Increase healthy fats to compensate for lower carb calories. Focus on fibrous vegetables, protein, and healthy fats. This promotes fat oxidation and insulin sensitivity. Keep protein intake the same as training days."}}
        ]
    }',
    56,
    'active',
    ARRAY['nutrition', 'carb_cycling', 'advanced', 'athletes', 'periodization'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- ═══════════════════════════════════════════════════════════════
-- SECTION 4: WELLNESS AND RECOVERY RULES (8 rules)
-- ═══════════════════════════════════════════════════════════════

-- 29. Sleep Duration Recommendations
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'rule-wellness-sleep-duration',
    'Sleep Duration Recommendations',
    'Monitors sleep duration trends and provides coaching adjustments when users consistently get less than 7 hours. Adjusts workout intensity based on sleep debt.',
    'wellness',
    '{
        "type": "aggregate",
        "metric": "sleep_duration_hours",
        "aggregation": "average",
        "period_days": 7,
        "operator": "less_than",
        "value": 7,
        "description": "Average sleep duration below 7 hours over the past week"
    }',
    '{
        "type": "multi_action",
        "actions": [
            {"type": "notification", "channel": "push", "priority": "medium", "message": "Your average sleep this week is below 7 hours. Sleep is when your body repairs and grows stronger. Prioritize getting 7-9 hours tonight."},
            {"type": "coaching_context", "instruction": "User is sleep-deprived (averaging < 7 hrs/week). Sleep debt impacts: muscle recovery (GH release reduced), cortisol elevation, appetite dysregulation, injury risk increase, cognitive function decline. Reduce workout intensity by 15-20% until sleep normalizes. No HIIT on <6hr sleep nights. Recommend sleep hygiene: consistent bed/wake times, dark cool room (65-68F), no screens 1hr before bed, no caffeine after 2PM, limit alcohol. Target 7-9 hours for adults, 8-10 for athletes."},
            {"type": "plan_adjustment", "adjustment": "reduce_intensity", "reduce_intensity_pct": 15, "reason": "sleep_debt"}
        ]
    }',
    73,
    'active',
    ARRAY['wellness', 'sleep', 'recovery', 'intensity_adjustment'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 30. Active Recovery Day Suggestions
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'rule-wellness-active-recovery',
    'Active Recovery Day Suggestions',
    'On scheduled rest days or when recovery metrics indicate need, suggests active recovery activities like light walking, yoga, swimming, or foam rolling.',
    'wellness',
    '{
        "type": "compound",
        "operator": "OR",
        "conditions": [
            {"type": "event", "event": "rest_day_scheduled", "description": "Today is a scheduled rest day"},
            {"type": "aggregate", "metric": "muscle_soreness_rating", "aggregation": "latest", "operator": "greater_than", "value": 7, "description": "User reports high muscle soreness (>7/10)"}
        ]
    }',
    '{
        "type": "multi_action",
        "actions": [
            {"type": "coaching_context", "instruction": "Today is a recovery day. Active recovery is more beneficial than complete rest for most people. Recommend 20-30 minutes of light activity: gentle walking (RPE 2-3), yoga flow, swimming at easy pace, cycling at low resistance, or foam rolling routine. Keep heart rate below 120 BPM. Focus on movement that promotes blood flow without creating additional muscle damage. Include 10 min stretching targeting sore areas. Active recovery reduces DOMS, improves mobility, and supports mental wellness."},
            {"type": "recommend", "activities": ["light_walk", "yoga", "swimming_easy", "foam_rolling", "stretching", "tai_chi", "light_cycling"]},
            {"type": "notification", "channel": "in_app", "priority": "low", "message": "Rest day! Try some active recovery: a gentle walk, yoga, or foam rolling can help you recover faster and feel better."}
        ]
    }',
    44,
    'active',
    ARRAY['wellness', 'recovery', 'active_recovery', 'rest_day', 'foam_rolling'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 31. Stress Management Integration
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'rule-wellness-stress-management',
    'Stress-Based Workout Adjustment',
    'Adjusts workout recommendations based on user-reported stress levels. High stress triggers lower-intensity recommendations and mindfulness suggestions.',
    'wellness',
    '{
        "type": "user_attribute",
        "attribute": "stress_level",
        "operator": "greater_than_or_equal",
        "value": 7,
        "description": "User reports stress level >= 7 out of 10"
    }',
    '{
        "type": "multi_action",
        "actions": [
            {"type": "coaching_context", "instruction": "User reports high stress (7+/10). High cortisol from stress combined with intense exercise can be counterproductive, leading to muscle breakdown, poor recovery, and burnout. Recommend stress-reducing exercise: yoga, walking in nature, swimming, light cycling, or tai chi. Include 5-10 min breathing exercise (box breathing: 4 sec inhale, 4 sec hold, 4 sec exhale, 4 sec hold). If user wants to train, limit to moderate intensity and add extended cool-down with meditation/breathing. Strength training is fine but reduce volume by 25%."},
            {"type": "plan_adjustment", "adjustment": "stress_modification", "reduce_volume_pct": 25, "prefer_types": ["yoga", "walking", "swimming", "light_cardio"]},
            {"type": "notification", "channel": "in_app", "priority": "medium", "message": "We notice you are feeling stressed. Your workout has been adjusted to support recovery. Consider starting with some deep breathing exercises."}
        ]
    }',
    66,
    'active',
    ARRAY['wellness', 'stress', 'cortisol', 'mindfulness', 'adjustment'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 32. Stretching and Mobility Reminders
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'rule-wellness-mobility-reminders',
    'Stretching and Mobility Routine Reminders',
    'Reminds users to perform daily mobility work, especially on non-training days. Provides targeted stretches based on recent workout muscle groups.',
    'wellness',
    '{
        "type": "compound",
        "operator": "AND",
        "conditions": [
            {"type": "time_of_day", "operator": "between", "value": ["09:00", "11:00"], "description": "Morning mobility window"},
            {"type": "aggregate", "metric": "mobility_sessions", "aggregation": "count", "period_days": 3, "operator": "less_than", "value": 1, "description": "No mobility work in the past 3 days"}
        ]
    }',
    '{
        "type": "multi_action",
        "actions": [
            {"type": "notification", "channel": "in_app", "priority": "low", "message": "You have not done any mobility work in 3 days. A 10-minute stretching routine can improve your performance and reduce injury risk."},
            {"type": "coaching_context", "instruction": "User has not performed mobility work recently. Suggest a 10-15 minute routine targeting common tight areas: hip flexors, hamstrings, thoracic spine, ankles, and shoulders. Include: 90/90 hip stretch (60s each side), world''s greatest stretch (5 each side), cat-cow (10 reps), ankle circles (10 each), shoulder dislocates with band (10 reps). Mobility work improves range of motion, reduces injury risk, enhances exercise performance, and alleviates stiffness from sedentary work."},
            {"type": "schedule_suggestion", "action": "add_mobility_session", "duration_minutes": 15, "allow_override": true}
        ]
    }',
    36,
    'active',
    ARRAY['wellness', 'mobility', 'stretching', 'flexibility', 'reminder'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 33. Foam Rolling Protocol
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'rule-wellness-foam-rolling',
    'Post-Training Foam Rolling Protocol',
    'Recommends targeted foam rolling after intense workouts or when muscle soreness is reported. Provides body-part-specific rolling instructions.',
    'wellness',
    '{
        "type": "compound",
        "operator": "OR",
        "conditions": [
            {"type": "event", "event": "workout_completed", "attribute": "intensity", "operator": "in", "value": ["high", "very_high"], "description": "High-intensity workout just completed"},
            {"type": "user_attribute", "attribute": "muscle_soreness_areas", "operator": "is_not_empty", "description": "User has reported sore muscles"}
        ]
    }',
    '{
        "type": "multi_action",
        "actions": [
            {"type": "coaching_context", "instruction": "Recommend foam rolling session targeting worked/sore muscle groups. Protocol: roll each area for 60-90 seconds with moderate pressure. Roll slowly (1 inch per second). Pause on tender spots for 20-30 seconds. DO NOT roll directly on joints, bones, or the lower back. Target areas by workout type: Lower body - quads, hamstrings, glutes, IT band, calves. Upper body - lats, upper back, pecs, triceps. Full body - all major groups. Foam rolling reduces DOMS, improves blood flow, breaks up fascial adhesions, and speeds recovery. Best done within 2 hours post-workout."},
            {"type": "recommend", "activity": "foam_rolling", "duration_minutes": 10, "timing": "post_workout"},
            {"type": "notification", "channel": "in_app", "priority": "low", "message": "Great workout! A 10-minute foam rolling session now can reduce soreness and speed up your recovery."}
        ]
    }',
    35,
    'active',
    ARRAY['wellness', 'foam_rolling', 'recovery', 'myofascial_release', 'soreness'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 34. Consecutive Workout Days Warning
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'rule-wellness-consecutive-days-warning',
    'Extended Consecutive Training Warning',
    'Escalates warnings when users train 5 or more consecutive days without rest. Provides stronger intervention than the base 3-day rest day rule.',
    'wellness',
    '{
        "type": "streak",
        "metric": "consecutive_workout_days",
        "operator": "greater_than_or_equal",
        "value": 5,
        "description": "User has completed workouts on 5+ consecutive days without rest"
    }',
    '{
        "type": "multi_action",
        "actions": [
            {"type": "notification", "channel": "push", "priority": "high", "message": "You have been training 5+ days straight! Your muscles, joints, and nervous system need rest to adapt and grow. Please take a rest day tomorrow."},
            {"type": "coaching_override", "instruction": "User has trained 5+ consecutive days. This is above the recommended limit for any fitness level. Strongly prescribe a rest day or active recovery day (light walk/yoga only). Explain: muscle repair takes 48-72 hours, CNS fatigue accumulates, cortisol rises with chronic training, and injury risk increases significantly. Even elite athletes include rest days. If user insists on training, allow only 20 min of light stretching or walking."},
            {"type": "schedule_suggestion", "action": "force_rest_day", "allow_override": false},
            {"type": "log", "severity": "warning", "category": "overtraining_risk"}
        ]
    }',
    84,
    'active',
    ARRAY['wellness', 'recovery', 'consecutive_days', 'overtraining', 'rest'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 35. Muscle Group Recovery Tracking
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'rule-wellness-muscle-recovery',
    'Muscle Group Recovery Time Tracking',
    'Tracks recovery time per muscle group and warns when users plan to train a muscle group that has not had adequate recovery time (minimum 48 hours for the same major muscle group).',
    'wellness',
    '{
        "type": "compound",
        "operator": "AND",
        "conditions": [
            {"type": "event", "event": "workout_plan_generated", "description": "Workout plan being generated"},
            {"type": "aggregate", "metric": "muscle_group_last_trained_hours", "aggregation": "minimum", "operator": "less_than", "value": 48, "description": "A major muscle group was trained less than 48 hours ago"}
        ]
    }',
    '{
        "type": "multi_action",
        "actions": [
            {"type": "coaching_context", "instruction": "A muscle group in today''s planned workout was trained within the last 48 hours. Major muscle groups need 48-72 hours to recover: chest, back, legs (quads/hamstrings), shoulders. Smaller groups recover faster (24-48 hours): biceps, triceps, calves, abs. Suggest training a different muscle group today or switching to a lighter load/higher rep scheme for the overlapping muscles. Training an under-recovered muscle leads to diminished performance, not growth."},
            {"type": "notification", "channel": "in_app", "priority": "medium", "message": "Some muscle groups in today''s workout haven''t fully recovered from your last session. Consider training different muscles or reducing intensity."},
            {"type": "plan_adjustment", "adjustment": "suggest_alternative_muscle_groups", "recovery_hours_minimum": 48}
        ]
    }',
    71,
    'active',
    ARRAY['wellness', 'recovery', 'muscle_groups', 'rest', 'programming'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 36. Heart Rate Variability Recovery Monitoring
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'rule-wellness-hrv-monitoring',
    'HRV-Based Recovery Monitoring',
    'Uses Heart Rate Variability (HRV) data to assess recovery status. Low HRV relative to baseline indicates the body is still recovering and intense training should be avoided.',
    'wellness',
    '{
        "type": "compound",
        "operator": "AND",
        "conditions": [
            {"type": "threshold", "metric": "hrv_morning", "operator": "less_than", "value_formula": "user.baseline_hrv * 0.80", "fallback_value": 40, "description": "Morning HRV is 20%+ below personal baseline"},
            {"type": "event", "event": "workout_planned", "description": "A workout is planned for today"}
        ]
    }',
    '{
        "type": "multi_action",
        "actions": [
            {"type": "coaching_context", "instruction": "User''s morning HRV is significantly below their baseline, indicating incomplete recovery or accumulated stress. The autonomic nervous system is not ready for intense training. Recommend: switch to a low-intensity session (RPE 3-5), active recovery, or mobility work. If HRV has been low for 3+ consecutive days, recommend a full rest day. HRV is one of the best objective markers of recovery status. Re-evaluate tomorrow. Sleep quality, hydration, and stress management are key to improving HRV."},
            {"type": "plan_adjustment", "adjustment": "reduce_to_recovery", "reason": "low_hrv", "max_intensity": "light"},
            {"type": "notification", "channel": "in_app", "priority": "medium", "message": "Your HRV is below your baseline today, suggesting your body needs more recovery. We recommend a lighter session today."}
        ]
    }',
    74,
    'active',
    ARRAY['wellness', 'hrv', 'recovery', 'autonomic', 'readiness'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- ═══════════════════════════════════════════════════════════════
-- SECTION 5: PERSONALIZATION RULES (8 rules)
-- ═══════════════════════════════════════════════════════════════

-- 37. Workout Time Preference Optimization
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'rule-personalization-time-preference',
    'Workout Time Preference Optimization',
    'Schedules workouts at the user preferred time of day. Adjusts workout type recommendations based on circadian rhythm: strength in afternoon, cardio flexible, yoga in evening.',
    'personalization',
    '{
        "type": "user_attribute",
        "attribute": "preferred_workout_time",
        "operator": "exists",
        "description": "User has set a preferred workout time"
    }',
    '{
        "type": "conditional_action",
        "rules": [
            {"when": "early_morning", "condition": {"attribute": "preferred_workout_time", "operator": "in", "value": ["early_morning", "5am_7am"]}, "action": {"type": "coaching_context", "instruction": "User prefers early morning workouts (5-7 AM). Schedule extended warm-up (10+ min) as body temperature is lower. Recommend moderate-intensity cardio or full-body resistance. Suggest light pre-workout snack (banana, coffee). Avoid heavy maximal lifts at this hour due to spinal disc hydration. Morning exercise boosts metabolism and mood for the day."}},
            {"when": "morning", "condition": {"attribute": "preferred_workout_time", "operator": "in", "value": ["morning", "7am_10am"]}, "action": {"type": "coaching_context", "instruction": "User prefers morning workouts (7-10 AM). Good for both cardio and moderate strength work. Body temperature rising, cortisol is naturally elevated which aids performance. Ensure adequate pre-workout nutrition 1-2 hours before. Great time for fat-burning cardio."}},
            {"when": "afternoon", "condition": {"attribute": "preferred_workout_time", "operator": "in", "value": ["afternoon", "12pm_4pm"]}, "action": {"type": "coaching_context", "instruction": "User prefers afternoon workouts (12-4 PM). This is near-optimal for strength training: body temperature peaks, reaction time is fastest, muscle strength and power peak. Ideal for heavy compound lifts and PR attempts. Ensure lunch was 2+ hours before."}},
            {"when": "evening", "condition": {"attribute": "preferred_workout_time", "operator": "in", "value": ["evening", "4pm_8pm"]}, "action": {"type": "coaching_context", "instruction": "User prefers evening workouts (4-8 PM). Excellent for strength and flexibility work. Body temperature still elevated. Recommend finishing vigorous exercise 2+ hours before bedtime. Include extended cool-down to help transition to rest. Good time for yoga or stretching."}}
        ]
    }',
    46,
    'active',
    ARRAY['personalization', 'time_preference', 'scheduling', 'circadian'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 38. Equipment Availability Adaptation
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'rule-personalization-equipment',
    'Equipment Availability Adaptation',
    'Adapts workout plans based on available equipment. Provides home workout alternatives, bodyweight substitutions, and minimal equipment routines.',
    'personalization',
    '{
        "type": "user_attribute",
        "attribute": "available_equipment",
        "operator": "exists",
        "description": "User has specified their available equipment"
    }',
    '{
        "type": "conditional_action",
        "rules": [
            {"when": "no_equipment", "condition": {"attribute": "available_equipment", "operator": "in", "value": ["none", "bodyweight_only"]}, "action": {"type": "coaching_context", "instruction": "User has no equipment. Build all plans using bodyweight exercises: push-ups (and variations), squats, lunges, planks, burpees, mountain climbers, dips (using chair), inverted rows (using table), step-ups, glute bridges. For progressive overload: increase reps, slow tempo, add pauses, use single-limb variations, or elevate feet. Isometric holds are excellent. Recommend resistance bands as first equipment purchase."}},
            {"when": "home_basic", "condition": {"attribute": "available_equipment", "operator": "contains_any", "value": ["dumbbells", "resistance_bands", "pull_up_bar"]}, "action": {"type": "coaching_context", "instruction": "User has basic home equipment (dumbbells/bands/pull-up bar). Expand exercise library to include: dumbbell rows, goblet squats, dumbbell press, band pull-aparts, banded squats, chin-ups, dumbbell lunges, overhead press. Bands allow variable resistance. Combine bodyweight and equipment exercises for comprehensive training."}},
            {"when": "home_gym", "condition": {"attribute": "available_equipment", "operator": "contains_any", "value": ["barbell", "squat_rack", "bench_press"]}, "action": {"type": "coaching_context", "instruction": "User has a home gym with barbell and rack. Full compound lift programming available: squat, bench press, deadlift, overhead press, barbell row. Add accessory work with any dumbbells or cables available. Program like a full gym with consideration for lack of spotter: recommend safety pins/bars, avoid training to absolute failure on bench/squat without safety measures."}},
            {"when": "full_gym", "condition": {"attribute": "available_equipment", "operator": "contains_any", "value": ["full_gym", "commercial_gym"]}, "action": {"type": "coaching_context", "instruction": "User has full gym access. Utilize full range of equipment including machines, cables, free weights, cardio equipment. Machines are excellent for isolation work and beginners. Cable exercises allow constant tension. Mix free weights (compound strength) with machines (isolation, safety, volume)."}}
        ]
    }',
    50,
    'active',
    ARRAY['personalization', 'equipment', 'home_workout', 'bodyweight', 'adaptation'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 39. Goal-Based Plan Architecture
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'rule-personalization-goal-plan',
    'Goal-Based Workout Plan Architecture',
    'Structures workout plan architecture (sets, reps, rest, frequency) based on the user primary fitness goal. Different goals require different training methodologies.',
    'personalization_rules',
    '{
        "type": "event",
        "event": "workout_plan_generated",
        "description": "A new workout plan is being created"
    }',
    '{
        "type": "conditional_action",
        "rules": [
            {"when": "muscle_building", "condition": {"attribute": "fitness_goals", "operator": "contains", "value": "muscle_building"}, "action": {"type": "plan_constraint", "sets_range": [3, 5], "reps_range": [6, 12], "rest_seconds_range": [60, 120], "workouts_per_week": [4, 6], "split_type": "push_pull_legs_or_upper_lower", "progressive_overload": true, "notification": "Hypertrophy plan: moderate-heavy weights, 6-12 reps, 3-5 sets, 60-120s rest. Progressive overload weekly."}},
            {"when": "strength", "condition": {"attribute": "fitness_goals", "operator": "contains", "value": "strength"}, "action": {"type": "plan_constraint", "sets_range": [3, 6], "reps_range": [1, 6], "rest_seconds_range": [120, 300], "workouts_per_week": [3, 5], "split_type": "strength_focused", "progressive_overload": true, "notification": "Strength plan: heavy weights, 1-6 reps, 3-6 sets, 2-5 min rest. Focus on compound lifts."}},
            {"when": "weight_loss", "condition": {"attribute": "fitness_goals", "operator": "contains", "value": "weight_loss"}, "action": {"type": "plan_constraint", "sets_range": [3, 4], "reps_range": [10, 15], "rest_seconds_range": [30, 60], "workouts_per_week": [4, 5], "include_cardio": true, "split_type": "full_body_or_upper_lower", "notification": "Weight loss plan: moderate weights, higher reps, shorter rest. Mix of resistance + cardio for maximum calorie burn."}},
            {"when": "endurance", "condition": {"attribute": "fitness_goals", "operator": "contains", "value": "endurance"}, "action": {"type": "plan_constraint", "sets_range": [2, 3], "reps_range": [15, 25], "rest_seconds_range": [30, 45], "workouts_per_week": [4, 6], "cardio_emphasis": true, "notification": "Endurance plan: lighter weights, high reps, minimal rest. Cardio is primary focus."}}
        ]
    }',
    60,
    'active',
    ARRAY['personalization', 'goals', 'plan_architecture', 'training_methodology'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 40. Experience-Level Exercise Scaling
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'rule-personalization-experience-scaling',
    'Experience-Level Exercise Scaling',
    'Scales exercise complexity, volume, and intensity based on user training experience. Provides appropriate progressions from beginner through advanced.',
    'personalization',
    '{
        "type": "user_attribute",
        "attribute": "fitness_level",
        "operator": "exists",
        "description": "User has a fitness level set"
    }',
    '{
        "type": "conditional_action",
        "rules": [
            {"when": "beginner", "condition": {"attribute": "fitness_level", "operator": "equals", "value": "beginner"}, "action": {"type": "coaching_context", "instruction": "Beginner user. Prioritize: learning movement patterns, building base fitness, establishing consistency. Use machines and bodyweight before free weights. Full-body workouts 3x/week. High supervision cues (form reminders). 2-3 sets of 10-15 reps. RPE 5-7. Teach RPE scale. Build to 30-min sessions. Celebrate every workout. Avoid jargon. No supersets or advanced techniques."}},
            {"when": "intermediate", "condition": {"attribute": "fitness_level", "operator": "equals", "value": "intermediate"}, "action": {"type": "coaching_context", "instruction": "Intermediate user. Can handle: split routines (upper/lower, push/pull/legs), free weights, moderate-advanced exercises. 3-5 sets of 6-12 reps. Introduce supersets, drop sets, tempo work. 4-5 workouts/week. Track progressive overload. RPE 6-8. Can train closer to failure. Periodization becomes important. Include deload weeks."}},
            {"when": "advanced", "condition": {"attribute": "fitness_level", "operator": "equals", "value": "advanced"}, "action": {"type": "coaching_context", "instruction": "Advanced user. Full exercise library available including Olympic lifts, plyometrics, complex movements. 4-6 workouts/week with periodized programming. Advanced techniques: cluster sets, rest-pause, myoreps, blood flow restriction. RPE 7-10. Training to or near failure. Undulating periodization. Track volume, intensity, and tonnage. Auto-regulation based on daily readiness. Deload every 4-6 weeks."}}
        ]
    }',
    54,
    'active',
    ARRAY['personalization', 'experience', 'scaling', 'progression', 'fitness_level'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 41. Age-Appropriate Exercise Modifications
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'rule-personalization-age-modifications',
    'Age-Appropriate Exercise Modifications',
    'Adjusts exercise selection and parameters across age groups: 18-30, 30-45, 45-55, 55-65. Accounts for changing recovery capacity, joint health, and training priorities.',
    'personalization',
    '{
        "type": "user_attribute",
        "attribute": "age",
        "operator": "exists",
        "description": "User age is known"
    }',
    '{
        "type": "conditional_action",
        "rules": [
            {"when": "young_adult", "condition": {"attribute": "age", "range": [18, 30]}, "action": {"type": "coaching_context", "instruction": "Age 18-30: Peak training capacity. Can handle highest volume and intensity. Faster recovery allows higher frequency. Ideal time for strength PRs and high-intensity training. Still prioritize form and injury prevention. Can train 5-6 days/week with adequate nutrition and sleep."}},
            {"when": "adult", "condition": {"attribute": "age", "range": [31, 45]}, "action": {"type": "coaching_context", "instruction": "Age 31-45: Maintain intensity but extend warm-ups to 8-10 min. Recovery takes slightly longer; ensure rest days. Focus on maintaining muscle mass and bone density. Joint-friendly exercise variations when needed. Address common issues: tight hips from sitting, shoulder mobility. 4-5 workouts/week optimal."}},
            {"when": "middle_age", "condition": {"attribute": "age", "range": [46, 55]}, "action": {"type": "coaching_context", "instruction": "Age 46-55: Prioritize joint health and mobility. Extend warm-ups to 10-12 min. Include dedicated mobility work 2-3x/week. Reduce plyometric and high-impact exercises. Focus on maintaining strength and muscle mass (sarcopenia prevention). Bone density exercises important (weight-bearing). Recovery between sessions: 48-72 hours per muscle group. 3-4 workouts/week."}},
            {"when": "older_adult", "condition": {"attribute": "age", "range": [56, 64]}, "action": {"type": "coaching_context", "instruction": "Age 56-64: Balance and functional fitness become priorities alongside strength maintenance. Warm-ups 12-15 min. Include balance training 2x/week. Lower-impact cardio preferred. Resistance training is critical for bone density and muscle preservation. Moderate weights, controlled movements. Ensure adequate protein intake (higher needs). Include flexibility work daily. 3-4 workouts/week with rest days between."}}
        ]
    }',
    52,
    'active',
    ARRAY['personalization', 'age', 'modifications', 'recovery', 'joint_health'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 42. Workout Frequency Optimization
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'rule-personalization-frequency-optimization',
    'Workout Frequency Optimization',
    'Adjusts recommended workout frequency based on recovery capacity, schedule compliance, and training history. Finds the optimal frequency that maximizes adherence and results.',
    'personalization_rules',
    '{
        "type": "aggregate",
        "metric": "workout_completion_rate",
        "aggregation": "average",
        "period_days": 28,
        "operator": "exists",
        "min_sessions": 4,
        "description": "At least 4 weeks of training data available"
    }',
    '{
        "type": "conditional_action",
        "rules": [
            {"when": "low_adherence", "condition": {"metric": "workout_completion_rate", "operator": "less_than", "value": 0.5}, "action": {"type": "plan_adjustment", "adjustment": "reduce_frequency", "recommended_days": 3, "notification": "We noticed you have been completing less than half your planned workouts. Let us adjust to 3 days per week to make it more manageable. Consistency beats intensity!"}},
            {"when": "moderate_adherence", "condition": {"metric": "workout_completion_rate", "range": [0.5, 0.75]}, "action": {"type": "plan_adjustment", "adjustment": "maintain_frequency", "notification": "Your workout completion rate is improving. Keep at your current frequency and focus on building the habit."}},
            {"when": "high_adherence", "condition": {"metric": "workout_completion_rate", "range": [0.75, 0.95]}, "action": {"type": "plan_adjustment", "adjustment": "maintain_or_increase", "notification": "Great consistency! You are ready to maintain or slightly increase your training frequency if you want more challenge."}},
            {"when": "perfect_adherence", "condition": {"metric": "workout_completion_rate", "operator": "greater_than", "value": 0.95}, "action": {"type": "plan_adjustment", "adjustment": "consider_increase", "notification": "Incredible dedication! If you feel recovered and want more, we can add another training day. Make sure recovery is still adequate."}}
        ]
    }',
    53,
    'active',
    ARRAY['personalization', 'frequency', 'adherence', 'optimization', 'scheduling'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 43. Body Composition Goal Adjustments
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'rule-personalization-body-composition',
    'Body Composition Goal Adjustments',
    'Adjusts training and nutrition strategy based on current body composition metrics (body fat percentage) and goals. Determines if user should focus on fat loss, lean bulk, or recomposition.',
    'personalization',
    '{
        "type": "compound",
        "operator": "AND",
        "conditions": [
            {"type": "user_attribute", "attribute": "body_fat_pct", "operator": "exists", "description": "Body fat percentage is available"},
            {"type": "user_attribute", "attribute": "fitness_goals", "operator": "contains_any", "value": ["weight_loss", "muscle_building", "body_composition"], "description": "User has composition-related goal"}
        ]
    }',
    '{
        "type": "conditional_action",
        "rules": [
            {"when": "high_body_fat_male", "condition": {"compound": "AND", "conditions": [{"attribute": "gender", "operator": "equals", "value": "male"}, {"attribute": "body_fat_pct", "operator": "greater_than", "value": 25}]}, "action": {"type": "coaching_context", "instruction": "Male user with body fat >25%. Recommend cutting phase: calorie deficit of 300-500 kcal/day. High protein (1g/lb). Prioritize compound lifts to maintain muscle. Add 2-3 cardio sessions/week. Target 0.5-1% body weight loss per week. Reasses at 15% BF."}},
            {"when": "high_body_fat_female", "condition": {"compound": "AND", "conditions": [{"attribute": "gender", "operator": "equals", "value": "female"}, {"attribute": "body_fat_pct", "operator": "greater_than", "value": 32}]}, "action": {"type": "coaching_context", "instruction": "Female user with body fat >32%. Recommend cutting phase: calorie deficit of 250-400 kcal/day. High protein (0.8-1g/lb). Resistance training 3-4x/week plus moderate cardio. Target 0.5-0.75% body weight loss per week. Reassess at 25% BF."}},
            {"when": "lean_bulk_candidate", "condition": {"attribute": "body_fat_pct", "operator": "less_than", "value": 15}, "action": {"type": "coaching_context", "instruction": "User has low body fat (<15%). Good candidate for lean bulk: calorie surplus of 200-300 kcal/day. High protein (1-1.2g/lb). Progressive overload in strength training. Minimize fat gain with controlled surplus. Monitor body fat monthly. If BF exceeds 18%, switch to maintenance or mini-cut."}},
            {"when": "recomposition", "condition": {"attribute": "body_fat_pct", "range": [15, 25]}, "action": {"type": "coaching_context", "instruction": "User in moderate body fat range (15-25%). Body recomposition is optimal: eat at maintenance or slight deficit on rest days, slight surplus on training days. High protein (0.9-1.1g/lb). Heavy resistance training 4x/week. Results are slower but sustainable. Track body measurements and photos over scale weight."}}
        ]
    }',
    58,
    'active',
    ARRAY['personalization', 'body_composition', 'cutting', 'bulking', 'recomposition'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 44. Workout Variety and Plateau Prevention
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'rule-personalization-variety-plateau',
    'Workout Variety and Plateau Prevention',
    'Detects when a user has been performing the same workout routine for 6+ weeks and suggests variations to prevent plateaus and maintain engagement.',
    'personalization',
    '{
        "type": "compound",
        "operator": "AND",
        "conditions": [
            {"type": "aggregate", "metric": "same_routine_weeks", "aggregation": "count", "operator": "greater_than_or_equal", "value": 6, "description": "Same workout routine for 6+ weeks"},
            {"type": "aggregate", "metric": "performance_improvement_pct", "aggregation": "average", "period_days": 14, "operator": "less_than", "value": 2, "description": "Performance improvement has stalled (<2% in last 2 weeks)"}
        ]
    }',
    '{
        "type": "multi_action",
        "actions": [
            {"type": "coaching_context", "instruction": "User has been on the same routine for 6+ weeks with stalling progress, indicating a plateau. Suggest one or more changes: 1) Change rep ranges (switch from 8-10 to 12-15 or 4-6). 2) Swap exercises for variations targeting same muscles. 3) Change training split. 4) Alter tempo (add 3-sec negatives). 5) Introduce new training techniques (supersets, drop sets, pause reps). 6) Adjust rest periods. 7) Take a deload week then restart with new program. The body adapts to repeated stimuli; change is necessary for continued progress."},
            {"type": "notification", "channel": "in_app", "priority": "medium", "message": "You have been doing the same routine for a while and progress may be plateauing. Time to mix things up! Check your updated plan for fresh exercises and techniques."},
            {"type": "plan_adjustment", "adjustment": "introduce_variation", "change_exercise_pct": 30, "vary_rep_ranges": true}
        ]
    }',
    49,
    'active',
    ARRAY['personalization', 'variety', 'plateau', 'progression', 'adaptation'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- ═══════════════════════════════════════════════════════════════
-- SECTION 6: ENGAGEMENT RULES (6 rules)
-- ═══════════════════════════════════════════════════════════════

-- 45. Workout Streak Maintenance
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'rule-engagement-streak-maintenance',
    'Workout Streak Maintenance',
    'Tracks and encourages workout streaks (consecutive weeks with target workouts completed). Sends motivational messages to maintain streaks and warns when a streak is at risk.',
    'engagement',
    '{
        "type": "compound",
        "operator": "OR",
        "conditions": [
            {"type": "aggregate", "metric": "weekly_workout_streak_weeks", "aggregation": "count", "operator": "greater_than_or_equal", "value": 2, "description": "User has a 2+ week workout streak"},
            {"type": "compound", "operator": "AND", "conditions": [
                {"type": "aggregate", "metric": "weekly_workout_streak_weeks", "aggregation": "count", "operator": "greater_than_or_equal", "value": 1, "description": "Active streak exists"},
                {"type": "aggregate", "metric": "workouts_this_week", "aggregation": "count", "operator": "equals", "value": 0, "description": "No workouts yet this week"},
                {"type": "time_of_week", "operator": "day_of_week_gte", "value": 5, "description": "It is Friday or later in the week"}
            ]}
        ]
    }',
    '{
        "type": "conditional_action",
        "rules": [
            {"when": "streak_at_risk", "condition": {"metric": "workouts_this_week", "operator": "equals", "value": 0}, "action": {"type": "notification", "channel": "push", "priority": "high", "message": "Your workout streak is at risk! You have not worked out this week yet. Even a short session will keep your streak alive. You have got this!"}},
            {"when": "streak_active", "condition": {"metric": "weekly_workout_streak_weeks", "operator": "greater_than_or_equal", "value": 2}, "action": {"type": "notification", "channel": "in_app", "priority": "low", "message": "You are on a streak! Keep up the amazing consistency. Every week you show up, you are building a stronger habit."}}
        ]
    }',
    28,
    'active',
    ARRAY['engagement', 'streak', 'consistency', 'motivation', 'habit'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 46. Milestone Celebrations
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'rule-engagement-milestone-celebrations',
    'Fitness Milestone Celebrations',
    'Celebrates user milestones: first workout, 10th workout, 50th workout, 100th workout, weight loss milestones, strength PRs, and streak milestones.',
    'engagement',
    '{
        "type": "event",
        "event": "milestone_reached",
        "description": "User has reached any trackable fitness milestone"
    }',
    '{
        "type": "conditional_action",
        "rules": [
            {"when": "first_workout", "condition": {"attribute": "total_workouts", "operator": "equals", "value": 1}, "action": {"type": "notification", "channel": "push", "priority": "high", "message": "Congratulations on completing your FIRST workout! The hardest part is starting, and you just did it. Welcome to your fitness journey!"}},
            {"when": "10th_workout", "condition": {"attribute": "total_workouts", "operator": "equals", "value": 10}, "action": {"type": "notification", "channel": "push", "priority": "medium", "message": "10 workouts completed! You are building a real habit. Most people never make it this far. Keep pushing!"}},
            {"when": "50th_workout", "condition": {"attribute": "total_workouts", "operator": "equals", "value": 50}, "action": {"type": "notification", "channel": "push", "priority": "medium", "message": "50 workouts! You are officially dedicated. Your body has transformed in ways you cannot even see yet. Incredible work!"}},
            {"when": "100th_workout", "condition": {"attribute": "total_workouts", "operator": "equals", "value": 100}, "action": {"type": "notification", "channel": "push", "priority": "high", "message": "100 WORKOUTS! This is a massive achievement. You are in the top 1% of people who take their fitness seriously. You should be incredibly proud!"}},
            {"when": "weight_loss_5lbs", "condition": {"attribute": "weight_lost_lbs", "operator": "greater_than_or_equal", "value": 5}, "action": {"type": "notification", "channel": "push", "priority": "medium", "message": "You have lost 5+ pounds! Your hard work in the gym and kitchen is paying off. Keep going, you are making incredible progress!"}},
            {"when": "strength_pr", "condition": {"attribute": "personal_record_set", "operator": "equals", "value": true}, "action": {"type": "notification", "channel": "push", "priority": "medium", "message": "NEW PERSONAL RECORD! You just lifted more than ever before. Your strength is growing. Celebrate this win!"}}
        ]
    }',
    22,
    'active',
    ARRAY['engagement', 'milestones', 'celebration', 'motivation', 'achievement'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 47. Inactivity Motivational Nudge
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'rule-engagement-inactivity-nudge',
    'Inactivity Motivational Nudge',
    'Sends progressively stronger motivational messages when users have been inactive for increasing periods: 3 days, 7 days, and 14+ days.',
    'engagement',
    '{
        "type": "aggregate",
        "metric": "days_since_last_workout",
        "aggregation": "latest",
        "operator": "greater_than_or_equal",
        "value": 3,
        "description": "User has not worked out in 3+ days"
    }',
    '{
        "type": "conditional_action",
        "rules": [
            {"when": "3_days_inactive", "condition": {"metric": "days_since_last_workout", "range": [3, 6]}, "action": {"type": "notification", "channel": "in_app", "priority": "low", "message": "Hey, we have not seen you in a few days! Even a 15-minute walk counts. Your body is ready when you are."}},
            {"when": "7_days_inactive", "condition": {"metric": "days_since_last_workout", "range": [7, 13]}, "action": {"type": "notification", "channel": "push", "priority": "medium", "message": "It has been a week since your last workout. No judgment at all -- life happens! How about a short, easy session to get back in the groove? We have a quick 20-minute workout ready for you."}},
            {"when": "14_plus_days_inactive", "condition": {"metric": "days_since_last_workout", "operator": "greater_than_or_equal", "value": 14}, "action": {"type": "multi_action", "actions": [
                {"type": "notification", "channel": "push", "priority": "medium", "message": "We miss you! It has been 2+ weeks. Remember why you started. Coming back is always the hardest part, but you have done it before. Let us create a gentle re-start plan for you."},
                {"type": "coaching_context", "instruction": "User has been inactive for 14+ days. Create a gentle re-engagement plan: Week 1 at 50% of previous intensity, 3 sessions max. Focus on rebuilding the habit, not performance. Be encouraging, not guilt-inducing. Acknowledge the break without judgment. Ask about barriers to exercise. Remind them of past achievements."}
            ]}}
        ]
    }',
    32,
    'active',
    ARRAY['engagement', 'inactivity', 'motivation', 'nudge', 're_engagement'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 48. Consistency Reward System
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'rule-engagement-consistency-rewards',
    'Consistency Reward and Recognition System',
    'Awards badges and recognition for consistent behavior: weekly targets met, monthly consistency, perfect weeks, and habit streaks across workout, nutrition, and sleep.',
    'engagement',
    '{
        "type": "event",
        "event": "weekly_review",
        "description": "End-of-week review triggers reward evaluation"
    }',
    '{
        "type": "conditional_action",
        "rules": [
            {"when": "perfect_workout_week", "condition": {"metric": "weekly_workout_completion_rate", "operator": "equals", "value": 1.0}, "action": {"type": "notification", "channel": "in_app", "priority": "medium", "message": "PERFECT WEEK! You completed every planned workout this week. That is elite-level consistency. Badge unlocked: Perfect Week!"}},
            {"when": "nutrition_consistency", "condition": {"metric": "weekly_nutrition_tracking_days", "operator": "greater_than_or_equal", "value": 6}, "action": {"type": "notification", "channel": "in_app", "priority": "low", "message": "Great nutrition tracking this week! You logged meals on 6+ days. Awareness is the first step to great nutrition."}},
            {"when": "sleep_champion", "condition": {"metric": "weekly_avg_sleep_hours", "operator": "greater_than_or_equal", "value": 7.5}, "action": {"type": "notification", "channel": "in_app", "priority": "low", "message": "Sleep Champion this week! Averaging 7.5+ hours of sleep means your recovery is on point. Your gains thank you."}},
            {"when": "triple_crown", "condition": {"compound": "AND", "conditions": [{"metric": "weekly_workout_completion_rate", "operator": "greater_than", "value": 0.8}, {"metric": "weekly_nutrition_tracking_days", "operator": "greater_than_or_equal", "value": 5}, {"metric": "weekly_avg_sleep_hours", "operator": "greater_than_or_equal", "value": 7}]}, "action": {"type": "notification", "channel": "push", "priority": "high", "message": "TRIPLE CROWN! Great workouts, solid nutrition tracking, AND good sleep this week. You are firing on all cylinders. This is how real results happen!"}}
        ]
    }',
    25,
    'active',
    ARRAY['engagement', 'consistency', 'rewards', 'badges', 'gamification'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 49. Re-Engagement After Extended Break
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'rule-engagement-reengagement-plan',
    'Re-Engagement After Extended Break',
    'Creates a structured re-engagement plan when a user returns after 30+ days of inactivity. Includes fitness reassessment, reduced targets, and progressive rebuilding.',
    'engagement',
    '{
        "type": "compound",
        "operator": "AND",
        "conditions": [
            {"type": "aggregate", "metric": "days_since_last_workout", "aggregation": "latest", "operator": "greater_than_or_equal", "value": 30, "description": "User has been inactive for 30+ days"},
            {"type": "event", "event": "user_login", "description": "User has just logged back in"}
        ]
    }',
    '{
        "type": "multi_action",
        "actions": [
            {"type": "coaching_context", "instruction": "User is returning after 30+ days of inactivity. Welcome them back warmly without any guilt or judgment. Create a 4-week re-engagement plan: Week 1-2: 50% of previous intensity/volume, 2-3 sessions/week, focus on movement quality. Week 3: 65% intensity, 3 sessions/week. Week 4: 80% intensity, 3-4 sessions/week. Reassess fitness level (may have changed). Expect significant DOMS in the first week. Recommend extra warm-up and cool-down. Ask what brought them back and set fresh, achievable short-term goals (2-4 weeks)."},
            {"type": "plan_adjustment", "adjustment": "re_engagement_protocol", "initial_intensity_pct": 50, "ramp_up_weeks": 4, "initial_frequency": 3},
            {"type": "notification", "channel": "push", "priority": "high", "message": "Welcome back! We are so glad to see you. Everyone takes breaks -- what matters is that you are here now. We have created a gentle comeback plan just for you."},
            {"type": "log", "severity": "info", "category": "engagement_reengagement"}
        ]
    }',
    34,
    'active',
    ARRAY['engagement', 're_engagement', 'comeback', 'break', 'onboarding'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 50. Daily Motivational Check-In
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'rule-engagement-daily-checkin',
    'Daily Motivational Check-In',
    'Sends a personalized daily check-in message based on the user schedule, recent performance, and upcoming workouts. Adapts tone based on recent engagement patterns.',
    'engagement',
    '{
        "type": "compound",
        "operator": "AND",
        "conditions": [
            {"type": "schedule", "cron": "0 8 * * *", "timezone": "user_timezone", "description": "Every day at 8 AM user local time"},
            {"type": "user_attribute", "attribute": "notifications.push_enabled", "operator": "equals", "value": true, "description": "User has push notifications enabled"}
        ]
    }',
    '{
        "type": "conditional_action",
        "rules": [
            {"when": "workout_day", "condition": {"attribute": "is_workout_day", "operator": "equals", "value": true}, "action": {"type": "notification", "channel": "push", "priority": "low", "message": "Good morning! You have a workout scheduled today. Fuel up, hydrate, and let us make it a great session!"}},
            {"when": "rest_day", "condition": {"attribute": "is_rest_day", "operator": "equals", "value": true}, "action": {"type": "notification", "channel": "in_app", "priority": "low", "message": "Rest day today! Your body grows stronger during recovery. Focus on hydration, nutrition, and sleep. Consider some light stretching or a walk."}},
            {"when": "post_great_workout", "condition": {"attribute": "yesterday_workout_rating", "operator": "greater_than_or_equal", "value": 4}, "action": {"type": "notification", "channel": "in_app", "priority": "low", "message": "You crushed yesterday''s workout! That effort is building real results. Let that momentum carry you through today."}},
            {"when": "post_tough_workout", "condition": {"attribute": "yesterday_workout_rating", "operator": "less_than_or_equal", "value": 2}, "action": {"type": "notification", "channel": "in_app", "priority": "low", "message": "Yesterday was tough, and that is okay. Not every workout will feel great. The fact that you showed up matters more than how it went. Be kind to yourself today."}}
        ]
    }',
    20,
    'active',
    ARRAY['engagement', 'daily', 'check_in', 'motivation', 'personalized'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

COMMIT;
