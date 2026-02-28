-- ============================================================
-- AI Fitness Coach - Development Seed Data
-- ============================================================
-- Loaded after init-db.sql during docker compose up.
-- Provides realistic test data for local development.
--
-- Users:         10 (1 admin, 9 regular users w/ varied statuses)
-- Preferences:    3 user preferences
-- Metrics:       56 (7 days x 8 metric types for user-001)
-- Summaries:      7 daily health summaries
-- Plans:          2 workout plans for user-001
-- Sessions:      12 workout sessions (5 completed, 1 today, 6 future)
-- Goals:          2 goals for user-001
-- Chat:           1 session with 10 messages
-- Rules:          8 (5 safety/wellness + 3 admin portal rules)
-- Prompts:        2 AI prompt templates with version history
-- Audit Logs:    15 entries
-- Knowledge:      5 documents
-- AI Interact:    8 entries
-- ============================================================

BEGIN;

-- ─── Users ──────────────────────────────────────────────────

-- Admin user
INSERT INTO users (id, email, display_name, fitness_level, fitness_goals, role, is_active, email_verified, registration_status)
VALUES (
    '00000000-0000-0000-0000-000000000003',
    'admin@fitness.coach',
    'Admin User',
    'advanced',
    ARRAY['muscle_building', 'endurance'],
    'super_admin',
    true,
    true,
    'active'
) ON CONFLICT (id) DO NOTHING;

-- Admin user (regular admin, not super)
INSERT INTO users (id, email, display_name, fitness_level, fitness_goals, role, is_active, email_verified, registration_status, subscription_tier)
VALUES (
    '00000000-0000-0000-0000-000000000011',
    'moderator@fitness.coach',
    'Moderator',
    'intermediate',
    ARRAY['general_fitness'],
    'admin',
    true,
    true,
    'active',
    'premium'
) ON CONFLICT (id) DO NOTHING;

-- Regular active user (intermediate, has medical info)
INSERT INTO users (id, email, display_name, fitness_level, fitness_goals, role, is_active, email_verified, registration_status, medical_conditions, injuries, fitness_targets)
VALUES (
    '00000000-0000-0000-0000-000000000001',
    'john@example.com',
    'John Smith',
    'intermediate',
    ARRAY['weight_loss', 'strength'],
    'user',
    true,
    true,
    'active',
    ARRAY['mild_asthma'],
    ARRAY[]::TEXT[],
    '{"target_weight": 78.0, "weekly_workouts": 4, "daily_calories": 2200, "daily_steps": 10000}'::jsonb
) ON CONFLICT (id) DO NOTHING;

-- New user (just registered, beginner)
INSERT INTO users (id, email, display_name, fitness_level, fitness_goals, role, is_active, email_verified, registration_status)
VALUES (
    '00000000-0000-0000-0000-000000000002',
    'jane@example.com',
    'Jane Doe',
    'beginner',
    ARRAY['general_fitness', 'flexibility'],
    'user',
    true,
    true,
    'active'
) ON CONFLICT (id) DO NOTHING;

-- Additional users for admin portal demo

-- user-004: advanced, premium, active
INSERT INTO users (id, email, display_name, fitness_level, fitness_goals, role, is_active, email_verified, registration_status, subscription_tier)
VALUES (
    '00000000-0000-0000-0000-000000000004',
    'mike@example.com',
    'Mike Chen',
    'advanced',
    ARRAY['muscle_building', 'endurance'],
    'user',
    true,
    true,
    'active',
    'premium'
) ON CONFLICT (id) DO NOTHING;

-- user-005: intermediate, free tier, active
INSERT INTO users (id, email, display_name, fitness_level, fitness_goals, role, is_active, email_verified, registration_status, subscription_tier)
VALUES (
    '00000000-0000-0000-0000-000000000005',
    'sarah@example.com',
    'Sarah Williams',
    'intermediate',
    ARRAY['weight_loss', 'flexibility'],
    'user',
    true,
    true,
    'active',
    'free'
) ON CONFLICT (id) DO NOTHING;

-- user-006: beginner, free tier, pending registration
INSERT INTO users (id, email, display_name, fitness_level, fitness_goals, role, is_active, email_verified, registration_status, subscription_tier)
VALUES (
    '00000000-0000-0000-0000-000000000006',
    'david@example.com',
    'David Brown',
    'beginner',
    ARRAY['general_fitness'],
    'user',
    true,
    false,
    'pending',
    'free'
) ON CONFLICT (id) DO NOTHING;

-- user-007: intermediate, premium, active
INSERT INTO users (id, email, display_name, fitness_level, fitness_goals, role, is_active, email_verified, registration_status, subscription_tier)
VALUES (
    '00000000-0000-0000-0000-000000000007',
    'emma@example.com',
    'Emma Davis',
    'intermediate',
    ARRAY['strength', 'flexibility'],
    'user',
    true,
    true,
    'active',
    'premium'
) ON CONFLICT (id) DO NOTHING;

-- user-008: advanced, premium, active, has knee injury
INSERT INTO users (id, email, display_name, fitness_level, fitness_goals, role, is_active, email_verified, registration_status, subscription_tier, injuries)
VALUES (
    '00000000-0000-0000-0000-000000000008',
    'alex@example.com',
    'Alex Turner',
    'advanced',
    ARRAY['muscle_building', 'endurance'],
    'user',
    true,
    true,
    'active',
    'premium',
    ARRAY['knee']
) ON CONFLICT (id) DO NOTHING;

-- user-009: beginner, free tier, pending registration
INSERT INTO users (id, email, display_name, fitness_level, fitness_goals, role, is_active, email_verified, registration_status, subscription_tier)
VALUES (
    '00000000-0000-0000-0000-000000000009',
    'lisa@example.com',
    'Lisa Park',
    'beginner',
    ARRAY['general_fitness', 'weight_loss'],
    'user',
    true,
    false,
    'pending',
    'free'
) ON CONFLICT (id) DO NOTHING;

-- user-010: intermediate, free tier, declined
INSERT INTO users (id, email, display_name, fitness_level, fitness_goals, role, is_active, email_verified, registration_status, subscription_tier, decline_reason, declined_at)
VALUES (
    '00000000-0000-0000-0000-000000000010',
    'james@example.com',
    'James Wilson',
    'intermediate',
    ARRAY['strength'],
    'user',
    false,
    true,
    'declined',
    'free',
    'Incomplete profile',
    NOW() - INTERVAL '3 days'
) ON CONFLICT (id) DO NOTHING;

-- ─── User Preferences ──────────────────────────────────────

INSERT INTO user_preferences (user_id, notifications, privacy, display)
VALUES (
    '00000000-0000-0000-0000-000000000001',
    '{"push_enabled": true, "email_weekly_summary": true, "workout_reminders": true, "reminder_time": "07:00"}',
    '{"share_progress": false, "public_profile": false}',
    '{"units": "imperial", "theme": "light", "language": "en"}'
) ON CONFLICT (user_id) DO NOTHING;

INSERT INTO user_preferences (user_id, notifications, privacy, display)
VALUES (
    '00000000-0000-0000-0000-000000000002',
    '{"push_enabled": true, "email_weekly_summary": false, "workout_reminders": true, "reminder_time": "08:30"}',
    '{"share_progress": true, "public_profile": false}',
    '{"units": "metric", "theme": "dark", "language": "en"}'
) ON CONFLICT (user_id) DO NOTHING;

INSERT INTO user_preferences (user_id, notifications, privacy, display)
VALUES (
    '00000000-0000-0000-0000-000000000003',
    '{"push_enabled": true, "email_weekly_summary": true, "workout_reminders": false}',
    '{"share_progress": false, "public_profile": false}',
    '{"units": "metric", "theme": "dark", "language": "en"}'
) ON CONFLICT (user_id) DO NOTHING;

-- ─── Health Metrics (7 days for user-001) ───────────────────
-- Generates steps, heart_rate, sleep_duration, weight,
-- calories, distance, active_minutes, and body_fat
-- for each of the last 7 days with realistic variation.
-- Note: These use fixed 'seed-metric-*' IDs with ON CONFLICT DO NOTHING,
-- so they will NOT overwrite any data ingested from real wearable devices
-- (which use generated UUIDs). Device-ingested values always take priority.

-- Day 1 (6 days ago)
INSERT INTO health_metrics (id, user_id, metric_type, value, unit, timestamp, source, metadata) VALUES
('seed-metric-steps-d1',  '00000000-0000-0000-0000-000000000001', 'steps',          8432,  'steps',   NOW() - INTERVAL '6 days' + INTERVAL '23 hours', 'google_fit', '{"auto_tracked": true}'),
('seed-metric-hr-d1',     '00000000-0000-0000-0000-000000000001', 'heart_rate',     72,    'bpm',     NOW() - INTERVAL '6 days' + INTERVAL '10 hours', 'google_fit', '{"context": "resting", "measurement": "average"}'),
('seed-metric-sleep-d1',  '00000000-0000-0000-0000-000000000001', 'sleep_duration', 7.2,   'hours',   NOW() - INTERVAL '6 days' + INTERVAL '7 hours',  'google_fit', '{"deep_sleep_pct": 22, "rem_pct": 25, "light_pct": 53}'),
('seed-metric-weight-d1', '00000000-0000-0000-0000-000000000001', 'weight',         185.4, 'lbs',     NOW() - INTERVAL '6 days' + INTERVAL '8 hours',  'manual',     '{"body_fat_pct": 24.1}'),
('seed-metric-cal-d1',    '00000000-0000-0000-0000-000000000001', 'calories',       2150,  'kcal',    NOW() - INTERVAL '6 days' + INTERVAL '22 hours', 'google_fit', '{"auto_tracked": true}'),
('seed-metric-dist-d1',   '00000000-0000-0000-0000-000000000001', 'distance',       5.2,   'km',      NOW() - INTERVAL '6 days' + INTERVAL '21 hours', 'google_fit', '{"auto_tracked": true}'),
('seed-metric-am-d1',     '00000000-0000-0000-0000-000000000001', 'active_minutes', 35,    'minutes', NOW() - INTERVAL '6 days' + INTERVAL '22 hours', 'google_fit', '{"auto_tracked": true}'),
('seed-metric-bf-d1',     '00000000-0000-0000-0000-000000000001', 'body_fat',       24.1,  'percent', NOW() - INTERVAL '6 days' + INTERVAL '8 hours',  'manual',     '{"measurement_method": "scale"}')
ON CONFLICT (id) DO NOTHING;

-- Day 2 (5 days ago)
INSERT INTO health_metrics (id, user_id, metric_type, value, unit, timestamp, source, metadata) VALUES
('seed-metric-steps-d2',  '00000000-0000-0000-0000-000000000001', 'steps',          10215, 'steps',   NOW() - INTERVAL '5 days' + INTERVAL '23 hours', 'google_fit', '{"auto_tracked": true}'),
('seed-metric-hr-d2',     '00000000-0000-0000-0000-000000000001', 'heart_rate',     68,    'bpm',     NOW() - INTERVAL '5 days' + INTERVAL '10 hours', 'google_fit', '{"context": "resting", "measurement": "average"}'),
('seed-metric-sleep-d2',  '00000000-0000-0000-0000-000000000001', 'sleep_duration', 7.8,   'hours',   NOW() - INTERVAL '5 days' + INTERVAL '7 hours',  'google_fit', '{"deep_sleep_pct": 25, "rem_pct": 23, "light_pct": 52}'),
('seed-metric-weight-d2', '00000000-0000-0000-0000-000000000001', 'weight',         185.0, 'lbs',     NOW() - INTERVAL '5 days' + INTERVAL '8 hours',  'manual',     '{"body_fat_pct": 24.0}'),
('seed-metric-cal-d2',    '00000000-0000-0000-0000-000000000001', 'calories',       2480,  'kcal',    NOW() - INTERVAL '5 days' + INTERVAL '22 hours', 'google_fit', '{"auto_tracked": true}'),
('seed-metric-dist-d2',   '00000000-0000-0000-0000-000000000001', 'distance',       7.8,   'km',      NOW() - INTERVAL '5 days' + INTERVAL '21 hours', 'google_fit', '{"auto_tracked": true}'),
('seed-metric-am-d2',     '00000000-0000-0000-0000-000000000001', 'active_minutes', 48,    'minutes', NOW() - INTERVAL '5 days' + INTERVAL '22 hours', 'google_fit', '{"auto_tracked": true}'),
('seed-metric-bf-d2',     '00000000-0000-0000-0000-000000000001', 'body_fat',       24.0,  'percent', NOW() - INTERVAL '5 days' + INTERVAL '8 hours',  'manual',     '{"measurement_method": "scale"}')
ON CONFLICT (id) DO NOTHING;

-- Day 3 (4 days ago)
INSERT INTO health_metrics (id, user_id, metric_type, value, unit, timestamp, source, metadata) VALUES
('seed-metric-steps-d3',  '00000000-0000-0000-0000-000000000001', 'steps',          6580,  'steps',   NOW() - INTERVAL '4 days' + INTERVAL '23 hours', 'google_fit', '{"auto_tracked": true}'),
('seed-metric-hr-d3',     '00000000-0000-0000-0000-000000000001', 'heart_rate',     75,    'bpm',     NOW() - INTERVAL '4 days' + INTERVAL '10 hours', 'google_fit', '{"context": "resting", "measurement": "average"}'),
('seed-metric-sleep-d3',  '00000000-0000-0000-0000-000000000001', 'sleep_duration', 6.5,   'hours',   NOW() - INTERVAL '4 days' + INTERVAL '7 hours',  'google_fit', '{"deep_sleep_pct": 18, "rem_pct": 20, "light_pct": 62}'),
('seed-metric-weight-d3', '00000000-0000-0000-0000-000000000001', 'weight',         184.8, 'lbs',     NOW() - INTERVAL '4 days' + INTERVAL '8 hours',  'manual',     '{"body_fat_pct": 23.9}'),
('seed-metric-cal-d3',    '00000000-0000-0000-0000-000000000001', 'calories',       1890,  'kcal',    NOW() - INTERVAL '4 days' + INTERVAL '22 hours', 'google_fit', '{"auto_tracked": true}'),
('seed-metric-dist-d3',   '00000000-0000-0000-0000-000000000001', 'distance',       4.1,   'km',      NOW() - INTERVAL '4 days' + INTERVAL '21 hours', 'google_fit', '{"auto_tracked": true}'),
('seed-metric-am-d3',     '00000000-0000-0000-0000-000000000001', 'active_minutes', 22,    'minutes', NOW() - INTERVAL '4 days' + INTERVAL '22 hours', 'google_fit', '{"auto_tracked": true}'),
('seed-metric-bf-d3',     '00000000-0000-0000-0000-000000000001', 'body_fat',       23.9,  'percent', NOW() - INTERVAL '4 days' + INTERVAL '8 hours',  'manual',     '{"measurement_method": "scale"}')
ON CONFLICT (id) DO NOTHING;

-- Day 4 (3 days ago)
INSERT INTO health_metrics (id, user_id, metric_type, value, unit, timestamp, source, metadata) VALUES
('seed-metric-steps-d4',  '00000000-0000-0000-0000-000000000001', 'steps',          12340, 'steps',   NOW() - INTERVAL '3 days' + INTERVAL '23 hours', 'google_fit', '{"auto_tracked": true}'),
('seed-metric-hr-d4',     '00000000-0000-0000-0000-000000000001', 'heart_rate',     70,    'bpm',     NOW() - INTERVAL '3 days' + INTERVAL '10 hours', 'google_fit', '{"context": "resting", "measurement": "average"}'),
('seed-metric-sleep-d4',  '00000000-0000-0000-0000-000000000001', 'sleep_duration', 8.1,   'hours',   NOW() - INTERVAL '3 days' + INTERVAL '7 hours',  'google_fit', '{"deep_sleep_pct": 28, "rem_pct": 24, "light_pct": 48}'),
('seed-metric-weight-d4', '00000000-0000-0000-0000-000000000001', 'weight',         184.5, 'lbs',     NOW() - INTERVAL '3 days' + INTERVAL '8 hours',  'manual',     '{"body_fat_pct": 23.8}'),
('seed-metric-cal-d4',    '00000000-0000-0000-0000-000000000001', 'calories',       2720,  'kcal',    NOW() - INTERVAL '3 days' + INTERVAL '22 hours', 'google_fit', '{"auto_tracked": true}'),
('seed-metric-dist-d4',   '00000000-0000-0000-0000-000000000001', 'distance',       9.4,   'km',      NOW() - INTERVAL '3 days' + INTERVAL '21 hours', 'google_fit', '{"auto_tracked": true}'),
('seed-metric-am-d4',     '00000000-0000-0000-0000-000000000001', 'active_minutes', 55,    'minutes', NOW() - INTERVAL '3 days' + INTERVAL '22 hours', 'google_fit', '{"auto_tracked": true}'),
('seed-metric-bf-d4',     '00000000-0000-0000-0000-000000000001', 'body_fat',       23.8,  'percent', NOW() - INTERVAL '3 days' + INTERVAL '8 hours',  'manual',     '{"measurement_method": "scale"}')
ON CONFLICT (id) DO NOTHING;

-- Day 5 (2 days ago)
INSERT INTO health_metrics (id, user_id, metric_type, value, unit, timestamp, source, metadata) VALUES
('seed-metric-steps-d5',  '00000000-0000-0000-0000-000000000001', 'steps',          9875,  'steps',   NOW() - INTERVAL '2 days' + INTERVAL '23 hours', 'google_fit', '{"auto_tracked": true}'),
('seed-metric-hr-d5',     '00000000-0000-0000-0000-000000000001', 'heart_rate',     71,    'bpm',     NOW() - INTERVAL '2 days' + INTERVAL '10 hours', 'google_fit', '{"context": "resting", "measurement": "average"}'),
('seed-metric-sleep-d5',  '00000000-0000-0000-0000-000000000001', 'sleep_duration', 7.4,   'hours',   NOW() - INTERVAL '2 days' + INTERVAL '7 hours',  'google_fit', '{"deep_sleep_pct": 23, "rem_pct": 26, "light_pct": 51}'),
('seed-metric-weight-d5', '00000000-0000-0000-0000-000000000001', 'weight',         184.2, 'lbs',     NOW() - INTERVAL '2 days' + INTERVAL '8 hours',  'manual',     '{"body_fat_pct": 23.6}'),
('seed-metric-cal-d5',    '00000000-0000-0000-0000-000000000001', 'calories',       2350,  'kcal',    NOW() - INTERVAL '2 days' + INTERVAL '22 hours', 'google_fit', '{"auto_tracked": true}'),
('seed-metric-dist-d5',   '00000000-0000-0000-0000-000000000001', 'distance',       7.2,   'km',      NOW() - INTERVAL '2 days' + INTERVAL '21 hours', 'google_fit', '{"auto_tracked": true}'),
('seed-metric-am-d5',     '00000000-0000-0000-0000-000000000001', 'active_minutes', 42,    'minutes', NOW() - INTERVAL '2 days' + INTERVAL '22 hours', 'google_fit', '{"auto_tracked": true}'),
('seed-metric-bf-d5',     '00000000-0000-0000-0000-000000000001', 'body_fat',       23.6,  'percent', NOW() - INTERVAL '2 days' + INTERVAL '8 hours',  'manual',     '{"measurement_method": "scale"}')
ON CONFLICT (id) DO NOTHING;

-- Day 6 (1 day ago)
INSERT INTO health_metrics (id, user_id, metric_type, value, unit, timestamp, source, metadata) VALUES
('seed-metric-steps-d6',  '00000000-0000-0000-0000-000000000001', 'steps',          7210,  'steps',   NOW() - INTERVAL '1 day' + INTERVAL '23 hours', 'google_fit', '{"auto_tracked": true}'),
('seed-metric-hr-d6',     '00000000-0000-0000-0000-000000000001', 'heart_rate',     74,    'bpm',     NOW() - INTERVAL '1 day' + INTERVAL '10 hours', 'google_fit', '{"context": "resting", "measurement": "average"}'),
('seed-metric-sleep-d6',  '00000000-0000-0000-0000-000000000001', 'sleep_duration', 6.9,   'hours',   NOW() - INTERVAL '1 day' + INTERVAL '7 hours',  'google_fit', '{"deep_sleep_pct": 19, "rem_pct": 22, "light_pct": 59}'),
('seed-metric-weight-d6', '00000000-0000-0000-0000-000000000001', 'weight',         184.0, 'lbs',     NOW() - INTERVAL '1 day' + INTERVAL '8 hours',  'manual',     '{"body_fat_pct": 23.5}'),
('seed-metric-cal-d6',    '00000000-0000-0000-0000-000000000001', 'calories',       2050,  'kcal',    NOW() - INTERVAL '1 day' + INTERVAL '22 hours', 'google_fit', '{"auto_tracked": true}'),
('seed-metric-dist-d6',   '00000000-0000-0000-0000-000000000001', 'distance',       4.8,   'km',      NOW() - INTERVAL '1 day' + INTERVAL '21 hours', 'google_fit', '{"auto_tracked": true}'),
('seed-metric-am-d6',     '00000000-0000-0000-0000-000000000001', 'active_minutes', 28,    'minutes', NOW() - INTERVAL '1 day' + INTERVAL '22 hours', 'google_fit', '{"auto_tracked": true}'),
('seed-metric-bf-d6',     '00000000-0000-0000-0000-000000000001', 'body_fat',       23.5,  'percent', NOW() - INTERVAL '1 day' + INTERVAL '8 hours',  'manual',     '{"measurement_method": "scale"}')
ON CONFLICT (id) DO NOTHING;

-- Day 7 (today)
INSERT INTO health_metrics (id, user_id, metric_type, value, unit, timestamp, source, metadata) VALUES
('seed-metric-steps-d7',  '00000000-0000-0000-0000-000000000001', 'steps',          4520,  'steps',   NOW() - INTERVAL '2 hours', 'google_fit', '{"auto_tracked": true, "note": "day in progress"}'),
('seed-metric-hr-d7',     '00000000-0000-0000-0000-000000000001', 'heart_rate',     69,    'bpm',     NOW() - INTERVAL '3 hours', 'google_fit', '{"context": "resting", "measurement": "average"}'),
('seed-metric-sleep-d7',  '00000000-0000-0000-0000-000000000001', 'sleep_duration', 7.6,   'hours',   NOW() - INTERVAL '8 hours', 'google_fit', '{"deep_sleep_pct": 24, "rem_pct": 25, "light_pct": 51}'),
('seed-metric-weight-d7', '00000000-0000-0000-0000-000000000001', 'weight',         183.8, 'lbs',     NOW() - INTERVAL '9 hours', 'manual',     '{"body_fat_pct": 23.4}'),
('seed-metric-cal-d7',    '00000000-0000-0000-0000-000000000001', 'calories',       1200,  'kcal',    NOW() - INTERVAL '2 hours', 'google_fit', '{"auto_tracked": true, "note": "day in progress"}'),
('seed-metric-dist-d7',   '00000000-0000-0000-0000-000000000001', 'distance',       3.1,   'km',      NOW() - INTERVAL '2 hours', 'google_fit', '{"auto_tracked": true, "note": "day in progress"}'),
('seed-metric-am-d7',     '00000000-0000-0000-0000-000000000001', 'active_minutes', 20,    'minutes', NOW() - INTERVAL '2 hours', 'google_fit', '{"auto_tracked": true, "note": "day in progress"}'),
('seed-metric-bf-d7',     '00000000-0000-0000-0000-000000000001', 'body_fat',       23.4,  'percent', NOW() - INTERVAL '9 hours', 'manual',     '{"measurement_method": "scale"}')
ON CONFLICT (id) DO NOTHING;

-- ─── Health Summaries (daily, last 7 days for user-001) ────

INSERT INTO health_summaries (user_id, date, period, steps, calories, sleep, heart_rate, active_minutes, weight) VALUES
('00000000-0000-0000-0000-000000000001', (CURRENT_DATE - INTERVAL '6 days')::DATE, 'daily',
    '{"total": 8432, "goal": 10000, "pct": 84}',
    '{"burned": 2150, "consumed": 2300, "goal": 2000}',
    '{"duration_hours": 7.2, "quality_score": 72}',
    '{"resting_avg": 72, "max": 145, "min": 58}',
    '{"total": 35, "goal": 30}',
    '{"value": 185.4, "unit": "lbs"}'),
('00000000-0000-0000-0000-000000000001', (CURRENT_DATE - INTERVAL '5 days')::DATE, 'daily',
    '{"total": 10215, "goal": 10000, "pct": 102}',
    '{"burned": 2480, "consumed": 2100, "goal": 2000}',
    '{"duration_hours": 7.8, "quality_score": 80}',
    '{"resting_avg": 68, "max": 158, "min": 55}',
    '{"total": 48, "goal": 30}',
    '{"value": 185.0, "unit": "lbs"}'),
('00000000-0000-0000-0000-000000000001', (CURRENT_DATE - INTERVAL '4 days')::DATE, 'daily',
    '{"total": 6580, "goal": 10000, "pct": 66}',
    '{"burned": 1890, "consumed": 2400, "goal": 2000}',
    '{"duration_hours": 6.5, "quality_score": 58}',
    '{"resting_avg": 75, "max": 130, "min": 60}',
    '{"total": 20, "goal": 30}',
    '{"value": 184.8, "unit": "lbs"}'),
('00000000-0000-0000-0000-000000000001', (CURRENT_DATE - INTERVAL '3 days')::DATE, 'daily',
    '{"total": 12340, "goal": 10000, "pct": 123}',
    '{"burned": 2720, "consumed": 2200, "goal": 2000}',
    '{"duration_hours": 8.1, "quality_score": 88}',
    '{"resting_avg": 70, "max": 162, "min": 54}',
    '{"total": 55, "goal": 30}',
    '{"value": 184.5, "unit": "lbs"}'),
('00000000-0000-0000-0000-000000000001', (CURRENT_DATE - INTERVAL '2 days')::DATE, 'daily',
    '{"total": 9875, "goal": 10000, "pct": 99}',
    '{"burned": 2350, "consumed": 2050, "goal": 2000}',
    '{"duration_hours": 7.4, "quality_score": 75}',
    '{"resting_avg": 71, "max": 150, "min": 56}',
    '{"total": 42, "goal": 30}',
    '{"value": 184.2, "unit": "lbs"}'),
('00000000-0000-0000-0000-000000000001', (CURRENT_DATE - INTERVAL '1 day')::DATE, 'daily',
    '{"total": 7210, "goal": 10000, "pct": 72}',
    '{"burned": 2050, "consumed": 2250, "goal": 2000}',
    '{"duration_hours": 6.9, "quality_score": 65}',
    '{"resting_avg": 74, "max": 138, "min": 59}',
    '{"total": 28, "goal": 30}',
    '{"value": 184.0, "unit": "lbs"}'),
('00000000-0000-0000-0000-000000000001', CURRENT_DATE, 'daily',
    '{"total": 4520, "goal": 10000, "pct": 45}',
    '{"burned": 1200, "consumed": 800, "goal": 2000}',
    '{"duration_hours": 7.6, "quality_score": 78}',
    '{"resting_avg": 69, "max": 125, "min": 57}',
    '{"total": 15, "goal": 30}',
    '{"value": 183.8, "unit": "lbs"}')
ON CONFLICT (user_id, date, period) DO NOTHING;

-- ─── Workout Plans (2 for user-001) ────────────────────────

-- Strength Training Plan
INSERT INTO workout_plans (id, user_id, name, description, difficulty_level, duration_weeks, workouts_per_week, focus_areas, equipment_required, time_per_workout_minutes, workouts, status)
VALUES (
    'seed-plan-strength-001',
    '00000000-0000-0000-0000-000000000001',
    'Strength Training Plan',
    'A 4-week intermediate strength program focusing on compound lifts with progressive overload. Designed for weight loss and muscle retention.',
    'intermediate',
    4,
    3,
    ARRAY['chest', 'back', 'legs', 'shoulders'],
    ARRAY['barbell', 'dumbbells', 'bench', 'pull_up_bar'],
    45,
    '[
        {
            "day": "Monday",
            "name": "Upper Body Push",
            "exercises": [
                {"name": "Bench Press", "sets": 4, "reps": "8-10", "rest_seconds": 90, "notes": "Focus on controlled negative"},
                {"name": "Overhead Press", "sets": 3, "reps": "8-10", "rest_seconds": 90, "notes": "Standing, strict form"},
                {"name": "Incline Dumbbell Press", "sets": 3, "reps": "10-12", "rest_seconds": 60, "notes": "30-degree incline"},
                {"name": "Lateral Raises", "sets": 3, "reps": "12-15", "rest_seconds": 45, "notes": "Light weight, slow tempo"},
                {"name": "Tricep Dips", "sets": 3, "reps": "10-12", "rest_seconds": 60, "notes": "Bodyweight or assisted"}
            ]
        },
        {
            "day": "Wednesday",
            "name": "Lower Body",
            "exercises": [
                {"name": "Barbell Squat", "sets": 4, "reps": "6-8", "rest_seconds": 120, "notes": "Below parallel"},
                {"name": "Romanian Deadlift", "sets": 3, "reps": "8-10", "rest_seconds": 90, "notes": "Feel the hamstring stretch"},
                {"name": "Walking Lunges", "sets": 3, "reps": "12 each leg", "rest_seconds": 60, "notes": "Dumbbells in each hand"},
                {"name": "Leg Press", "sets": 3, "reps": "10-12", "rest_seconds": 60, "notes": "Feet shoulder-width"},
                {"name": "Calf Raises", "sets": 4, "reps": "15-20", "rest_seconds": 45, "notes": "Full range of motion"}
            ]
        },
        {
            "day": "Friday",
            "name": "Upper Body Pull",
            "exercises": [
                {"name": "Barbell Row", "sets": 4, "reps": "8-10", "rest_seconds": 90, "notes": "Overhand grip, squeeze at top"},
                {"name": "Pull-Ups", "sets": 3, "reps": "6-10", "rest_seconds": 90, "notes": "Use band if needed"},
                {"name": "Face Pulls", "sets": 3, "reps": "15-20", "rest_seconds": 45, "notes": "Cable or band"},
                {"name": "Dumbbell Curl", "sets": 3, "reps": "10-12", "rest_seconds": 45, "notes": "Alternating arms"},
                {"name": "Plank", "sets": 3, "reps": "45 seconds", "rest_seconds": 30, "notes": "Engage core throughout"}
            ]
        }
    ]',
    'active'
) ON CONFLICT (id) DO NOTHING;

-- Cardio Plan
INSERT INTO workout_plans (id, user_id, name, description, difficulty_level, duration_weeks, workouts_per_week, focus_areas, equipment_required, time_per_workout_minutes, workouts, status)
VALUES (
    'seed-plan-cardio-001',
    '00000000-0000-0000-0000-000000000001',
    'Cardio & Conditioning Plan',
    'A 4-week cardio program mixing steady-state and interval training. Supports weight loss goal with heart-rate-zone training.',
    'intermediate',
    4,
    2,
    ARRAY['cardiovascular', 'endurance', 'fat_loss'],
    ARRAY['treadmill', 'rowing_machine'],
    30,
    '[
        {
            "day": "Tuesday",
            "name": "HIIT Session",
            "exercises": [
                {"name": "Warm-Up Jog", "duration_minutes": 5, "intensity": "low", "heart_rate_zone": 1, "notes": "Easy pace to get moving"},
                {"name": "Sprint Intervals", "sets": 8, "work_seconds": 30, "rest_seconds": 60, "intensity": "high", "heart_rate_zone": 4, "notes": "All-out effort on sprints"},
                {"name": "Rowing Intervals", "sets": 4, "work_seconds": 45, "rest_seconds": 45, "intensity": "moderate_high", "heart_rate_zone": 3, "notes": "Focus on stroke power"},
                {"name": "Cool-Down Walk", "duration_minutes": 5, "intensity": "low", "heart_rate_zone": 1, "notes": "Gradually reduce pace"}
            ]
        },
        {
            "day": "Saturday",
            "name": "Steady-State Cardio",
            "exercises": [
                {"name": "Brisk Walk / Light Jog", "duration_minutes": 30, "intensity": "moderate", "heart_rate_zone": 2, "notes": "Maintain conversational pace, 130-145 BPM target"},
                {"name": "Stretching & Cooldown", "duration_minutes": 5, "intensity": "low", "notes": "Full body static stretches"}
            ]
        }
    ]',
    'active'
) ON CONFLICT (id) DO NOTHING;

-- ─── Workout Sessions (12 for user-001) ─────────────────────

-- Session 1: Completed - Upper Body Push (5 days ago)
INSERT INTO workout_sessions (id, user_id, workout_id, type, scheduled_date, started_at, completed_at, duration_minutes, difficulty_rating, notes, exercises_completed, status)
VALUES (
    'seed-session-001',
    '00000000-0000-0000-0000-000000000001',
    'seed-plan-strength-001',
    'strength',
    (CURRENT_DATE - INTERVAL '5 days')::DATE,
    NOW() - INTERVAL '5 days' + INTERVAL '17 hours',
    NOW() - INTERVAL '5 days' + INTERVAL '17 hours 48 minutes',
    48,
    4,
    'Felt strong today, increased bench press weight by 5 lbs.',
    '[
        {"name": "Bench Press", "sets_completed": 4, "reps_achieved": [10, 10, 9, 8], "weight_lbs": 155},
        {"name": "Overhead Press", "sets_completed": 3, "reps_achieved": [10, 9, 8], "weight_lbs": 85},
        {"name": "Incline Dumbbell Press", "sets_completed": 3, "reps_achieved": [12, 11, 10], "weight_lbs": 50},
        {"name": "Lateral Raises", "sets_completed": 3, "reps_achieved": [15, 15, 12], "weight_lbs": 15},
        {"name": "Tricep Dips", "sets_completed": 3, "reps_achieved": [12, 10, 8], "weight_lbs": 0}
    ]',
    'completed'
) ON CONFLICT (id) DO NOTHING;

-- Session 2: Completed - HIIT Cardio (3 days ago)
INSERT INTO workout_sessions (id, user_id, workout_id, type, scheduled_date, started_at, completed_at, duration_minutes, difficulty_rating, notes, exercises_completed, status)
VALUES (
    'seed-session-002',
    '00000000-0000-0000-0000-000000000001',
    'seed-plan-cardio-001',
    'cardio',
    (CURRENT_DATE - INTERVAL '3 days')::DATE,
    NOW() - INTERVAL '3 days' + INTERVAL '7 hours',
    NOW() - INTERVAL '3 days' + INTERVAL '7 hours 32 minutes',
    32,
    3,
    'Good HIIT session. Heart rate peaked at 162 BPM during sprints.',
    '[
        {"name": "Warm-Up Jog", "duration_minutes": 5, "avg_heart_rate": 115},
        {"name": "Sprint Intervals", "sets_completed": 8, "avg_heart_rate": 158, "peak_heart_rate": 162},
        {"name": "Rowing Intervals", "sets_completed": 4, "avg_heart_rate": 148, "calories_burned": 95},
        {"name": "Cool-Down Walk", "duration_minutes": 5, "avg_heart_rate": 105}
    ]',
    'completed'
) ON CONFLICT (id) DO NOTHING;

-- Session 3: Completed - Yoga Flow (4 days ago)
INSERT INTO workout_sessions (id, user_id, workout_id, type, scheduled_date, started_at, completed_at, duration_minutes, difficulty_rating, notes, exercises_completed, status)
VALUES (
    'seed-session-003',
    '00000000-0000-0000-0000-000000000001',
    NULL,
    'yoga',
    (CURRENT_DATE - INTERVAL '4 days')::DATE,
    NOW() - INTERVAL '4 days' + INTERVAL '6 hours',
    NOW() - INTERVAL '4 days' + INTERVAL '6 hours 40 minutes',
    40,
    2,
    'Great morning yoga session. Focused on hip openers and hamstring stretches.',
    '[
        {"name": "Sun Salutation A", "sets_completed": 5, "duration_minutes": 8, "notes": "Flowing pace"},
        {"name": "Warrior I & II Sequence", "sets_completed": 3, "hold_seconds": 30, "notes": "Each side"},
        {"name": "Pigeon Pose", "sets_completed": 2, "hold_seconds": 60, "notes": "Deep hip opener"},
        {"name": "Forward Fold", "sets_completed": 3, "hold_seconds": 45, "notes": "Hamstring focus"},
        {"name": "Savasana", "sets_completed": 1, "duration_minutes": 5, "notes": "Final relaxation"}
    ]',
    'completed'
) ON CONFLICT (id) DO NOTHING;

-- Session 4: Completed - Running (2 days ago)
INSERT INTO workout_sessions (id, user_id, workout_id, type, scheduled_date, started_at, completed_at, duration_minutes, difficulty_rating, notes, exercises_completed, status)
VALUES (
    'seed-session-004',
    '00000000-0000-0000-0000-000000000001',
    NULL,
    'cardio',
    (CURRENT_DATE - INTERVAL '2 days')::DATE,
    NOW() - INTERVAL '2 days' + INTERVAL '6 hours 30 minutes',
    NOW() - INTERVAL '2 days' + INTERVAL '7 hours 5 minutes',
    35,
    3,
    'Easy 5K run along the park trail. Kept a comfortable pace.',
    '[
        {"name": "Warm-Up Walk", "duration_minutes": 3, "avg_heart_rate": 100},
        {"name": "Steady Run", "duration_minutes": 28, "distance_km": 5.0, "avg_pace_min_km": 5.6, "avg_heart_rate": 142, "calories_burned": 310},
        {"name": "Cool-Down Walk", "duration_minutes": 4, "avg_heart_rate": 108}
    ]',
    'completed'
) ON CONFLICT (id) DO NOTHING;

-- Session 5: Completed - Cycling (1 day ago)
INSERT INTO workout_sessions (id, user_id, workout_id, type, scheduled_date, started_at, completed_at, duration_minutes, difficulty_rating, notes, exercises_completed, status)
VALUES (
    'seed-session-005',
    '00000000-0000-0000-0000-000000000001',
    NULL,
    'cycling',
    (CURRENT_DATE - INTERVAL '1 day')::DATE,
    NOW() - INTERVAL '1 day' + INTERVAL '16 hours',
    NOW() - INTERVAL '1 day' + INTERVAL '16 hours 45 minutes',
    45,
    3,
    'Indoor cycling session. Mixed intervals with steady-state riding.',
    '[
        {"name": "Easy Spin Warm-Up", "duration_minutes": 5, "avg_heart_rate": 110, "resistance_level": 3},
        {"name": "Hill Climb Intervals", "sets_completed": 6, "work_seconds": 60, "rest_seconds": 90, "avg_heart_rate": 155, "peak_heart_rate": 168, "resistance_level": 8},
        {"name": "Steady Ride", "duration_minutes": 15, "avg_heart_rate": 135, "resistance_level": 5, "distance_km": 7.2},
        {"name": "Sprint Finisher", "sets_completed": 3, "work_seconds": 20, "rest_seconds": 40, "avg_heart_rate": 165},
        {"name": "Cool-Down Spin", "duration_minutes": 5, "avg_heart_rate": 100, "resistance_level": 2}
    ]',
    'completed'
) ON CONFLICT (id) DO NOTHING;

-- Session 6: Scheduled for today - Upper Body Power
INSERT INTO workout_sessions (id, user_id, workout_id, type, scheduled_date, status, exercises_completed)
VALUES (
    'seed-session-006',
    '00000000-0000-0000-0000-000000000001',
    'seed-plan-strength-001',
    'strength',
    CURRENT_DATE,
    'scheduled',
    '[]'
) ON CONFLICT (id) DO NOTHING;

-- Session 7: Scheduled - HIIT Cardio (2 days from now)
INSERT INTO workout_sessions (id, user_id, workout_id, type, scheduled_date, status, exercises_completed)
VALUES (
    'seed-session-007',
    '00000000-0000-0000-0000-000000000001',
    'seed-plan-cardio-001',
    'cardio',
    (CURRENT_DATE + INTERVAL '2 days')::DATE,
    'scheduled',
    '[]'
) ON CONFLICT (id) DO NOTHING;

-- Session 8: Scheduled - Lower Body Strength (4 days from now)
INSERT INTO workout_sessions (id, user_id, workout_id, type, scheduled_date, status, exercises_completed)
VALUES (
    'seed-session-008',
    '00000000-0000-0000-0000-000000000001',
    'seed-plan-strength-001',
    'strength',
    (CURRENT_DATE + INTERVAL '4 days')::DATE,
    'scheduled',
    '[]'
) ON CONFLICT (id) DO NOTHING;

-- Session 9: Scheduled - Yoga Recovery (6 days from now)
INSERT INTO workout_sessions (id, user_id, workout_id, type, scheduled_date, status, exercises_completed)
VALUES (
    'seed-session-009',
    '00000000-0000-0000-0000-000000000001',
    NULL,
    'yoga',
    (CURRENT_DATE + INTERVAL '6 days')::DATE,
    'scheduled',
    '[]'
) ON CONFLICT (id) DO NOTHING;

-- Session 10: Scheduled - Cycling (8 days from now)
INSERT INTO workout_sessions (id, user_id, workout_id, type, scheduled_date, status, exercises_completed)
VALUES (
    'seed-session-010',
    '00000000-0000-0000-0000-000000000001',
    NULL,
    'cycling',
    (CURRENT_DATE + INTERVAL '8 days')::DATE,
    'scheduled',
    '[]'
) ON CONFLICT (id) DO NOTHING;

-- Session 11: Scheduled - Upper Body Pull (11 days from now)
INSERT INTO workout_sessions (id, user_id, workout_id, type, scheduled_date, status, exercises_completed)
VALUES (
    'seed-session-011',
    '00000000-0000-0000-0000-000000000001',
    'seed-plan-strength-001',
    'strength',
    (CURRENT_DATE + INTERVAL '11 days')::DATE,
    'scheduled',
    '[]'
) ON CONFLICT (id) DO NOTHING;

-- Session 12: Scheduled - Steady-State Cardio (13 days from now)
INSERT INTO workout_sessions (id, user_id, workout_id, type, scheduled_date, status, exercises_completed)
VALUES (
    'seed-session-012',
    '00000000-0000-0000-0000-000000000001',
    'seed-plan-cardio-001',
    'cardio',
    (CURRENT_DATE + INTERVAL '13 days')::DATE,
    'scheduled',
    '[]'
) ON CONFLICT (id) DO NOTHING;

-- ─── Goals (2 for user-001) ────────────────────────────────

-- Weight loss goal
INSERT INTO goals (id, user_id, title, description, goal_type, target_value, target_unit, current_value, start_date, target_date, milestones, status)
VALUES (
    'seed-goal-weight-001',
    '00000000-0000-0000-0000-000000000001',
    'Lose 15 Pounds',
    'Reduce body weight from 190 lbs to 175 lbs through consistent training and caloric deficit.',
    'weight_loss',
    175.0,
    'lbs',
    183.8,
    (CURRENT_DATE - INTERVAL '30 days')::DATE,
    (CURRENT_DATE + INTERVAL '60 days')::DATE,
    ('[
        {"title": "First 5 lbs lost", "target_value": 185.0, "achieved": true, "achieved_date": "' || (CURRENT_DATE - INTERVAL '10 days')::TEXT || '"},
        {"title": "Halfway there (7.5 lbs)", "target_value": 182.5, "achieved": false, "achieved_date": null},
        {"title": "10 lbs milestone", "target_value": 180.0, "achieved": false, "achieved_date": null},
        {"title": "Goal reached!", "target_value": 175.0, "achieved": false, "achieved_date": null}
    ]')::jsonb,
    'active'
) ON CONFLICT (id) DO NOTHING;

-- Strength goal
INSERT INTO goals (id, user_id, title, description, goal_type, target_value, target_unit, current_value, start_date, target_date, milestones, status)
VALUES (
    'seed-goal-strength-001',
    '00000000-0000-0000-0000-000000000001',
    'Bench Press 200 lbs',
    'Build up bench press from 155 lbs to a 200 lb one-rep max over the next 3 months.',
    'strength',
    200.0,
    'lbs',
    155.0,
    (CURRENT_DATE - INTERVAL '14 days')::DATE,
    (CURRENT_DATE + INTERVAL '76 days')::DATE,
    '[
        {"title": "Press 165 lbs", "target_value": 165.0, "achieved": false, "achieved_date": null},
        {"title": "Press 175 lbs", "target_value": 175.0, "achieved": false, "achieved_date": null},
        {"title": "Press 185 lbs (1 plate + 35s)", "target_value": 185.0, "achieved": false, "achieved_date": null},
        {"title": "Goal: 200 lbs!", "target_value": 200.0, "achieved": false, "achieved_date": null}
    ]'::jsonb,
    'active'
) ON CONFLICT (id) DO NOTHING;

-- ─── Chat Sessions & Messages ──────────────────────────────

INSERT INTO chat_sessions (id, user_id, title, message_count, status, last_message_preview)
VALUES (
    'seed-chat-001',
    '00000000-0000-0000-0000-000000000001',
    'Getting started with strength training',
    10,
    'active',
    'Here is a quick 20-minute bodyweight circuit...'
) ON CONFLICT (id) DO NOTHING;

INSERT INTO chat_messages (id, conversation_id, role, content, content_type, metadata) VALUES
('seed-msg-001', 'seed-chat-001', 'user',      'I want to improve my bench press. What should I focus on?', 'text', '{}'),
('seed-msg-002', 'seed-chat-001', 'assistant',  'Great question! For your bench press, I recommend focusing on three key areas:\n\n1. **Progressive overload** - Increase weight by 2.5-5 lbs each week\n2. **Form refinement** - Ensure proper arch, grip width, and bar path\n3. **Accessory work** - Strengthen triceps and shoulders with overhead press and dips\n\nBased on your current 155 lb working weight, let''s target 165 lbs within 2 weeks. Would you like me to adjust your workout plan?', 'text', '{"model": "gemini-1.5-flash", "tokens_used": 245}'),
('seed-msg-003', 'seed-chat-001', 'user',      'Yes, please update my plan. Also, should I change my diet?', 'text', '{}'),
('seed-msg-004', 'seed-chat-001', 'assistant',  'I''ve noted the plan update request. For diet, since you''re aiming for both weight loss and strength gain, I recommend:\n\n- **Protein**: 1g per lb of bodyweight (about 185g/day)\n- **Caloric deficit**: Keep it moderate at 300-500 cal below maintenance\n- **Timing**: Have protein and carbs within 2 hours of your workout\n\nThis approach preserves muscle while losing fat. Would you like a detailed meal plan?', 'text', '{"model": "gemini-1.5-flash", "tokens_used": 198}'),
('seed-msg-005', 'seed-chat-001', 'user',      'What about my diet for today?', 'text', '{}'),
('seed-msg-006', 'seed-chat-001', 'assistant',  'Based on your current weight of 183.8 lbs and your training schedule, here''s what I recommend for today:\n\n**Breakfast** (within 1 hour of waking):\n- 3 eggs scrambled with spinach and whole wheat toast\n- Greek yogurt with berries (30g protein)\n\n**Pre-Workout Snack** (1-2 hours before training):\n- Banana with 2 tbsp almond butter\n- 8 oz water\n\n**Post-Workout** (within 30 minutes):\n- Protein shake with 40g whey protein, 1 banana, milk\n\n**Dinner**:\n- 6 oz grilled chicken breast\n- Brown rice (1 cup cooked)\n- Steamed broccoli and carrots\n\n**Total**: ~2,100 calories, ~185g protein, ~220g carbs, ~65g fat\n\nThis keeps you in a moderate deficit while hitting your protein target. Make sure to drink at least 3 liters of water throughout the day!', 'text', '{"model": "gemini-1.5-flash", "tokens_used": 312}'),
('seed-msg-007', 'seed-chat-001', 'user',      'I''m feeling sore from yesterday''s workout. Should I still train?', 'text', '{}'),
('seed-msg-008', 'seed-chat-001', 'assistant',  'Great question about soreness! Here''s my advice:\n\n**Muscle soreness (DOMS) is normal**, especially after increasing your bench press weight. However, there''s a difference between productive soreness and pain that signals injury.\n\n**If it''s general muscle soreness:**\n- Light activity actually helps recovery! Consider **active recovery** today\n- A gentle yoga session or 20-minute walk would be perfect\n- Light stretching focusing on chest, shoulders, and triceps\n- Foam rolling the affected areas for 5-10 minutes\n\n**If you feel sharp or joint pain:**\n- Take a full rest day\n- Apply ice to any inflamed areas\n- Consult a doctor if pain persists beyond 48 hours\n\n**Recovery tips:**\n- Prioritize sleep tonight (aim for 8+ hours)\n- Stay hydrated (extra 500ml today)\n- Consider a magnesium supplement before bed\n- Eat protein-rich meals to support muscle repair\n\nI''d recommend swapping today''s planned strength session for a light yoga flow. Want me to suggest a recovery yoga routine?', 'text', '{"model": "gemini-1.5-flash", "tokens_used": 287}'),
('seed-msg-009', 'seed-chat-001', 'user',      'Can you suggest a quick 20-minute workout I can do at home?', 'text', '{}'),
('seed-msg-010', 'seed-chat-001', 'assistant',  'Here is a quick 20-minute bodyweight circuit you can do at home with zero equipment:\n\n**Warm-Up (3 minutes):**\n- Jumping jacks: 30 seconds\n- Arm circles: 30 seconds\n- High knees: 30 seconds\n- Bodyweight squats: 30 seconds (slow)\n- Hip rotations: 1 minute\n\n**Circuit (14 minutes - 3 rounds, 40s work / 20s rest):**\n1. **Push-Ups** - Keep core tight, full range of motion\n2. **Bodyweight Squats** - Thighs parallel to floor\n3. **Plank Hold** - Engage glutes and core\n4. **Reverse Lunges** - Alternating legs\n5. **Mountain Climbers** - Controlled pace\n6. **Glute Bridges** - Squeeze at the top\n7. **Burpees** (modified: no jump) - Steady rhythm\n\n**Cool-Down (3 minutes):**\n- Standing quad stretch: 30s each leg\n- Standing hamstring stretch: 30s each leg\n- Chest doorway stretch: 30s\n- Child''s pose: 30s\n\nThis hits all major muscle groups and burns approximately 150-200 calories. Perfect for days when you can''t make it to the gym!', 'text', '{"model": "gemini-1.5-flash", "tokens_used": 340}')
ON CONFLICT (id) DO NOTHING;

-- ─── Rules (8 rules: 5 safety/wellness + 3 admin portal) ───

-- 1. Max Heart Rate Safety Rule
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'seed-rule-max-hr',
    'Maximum Heart Rate Safety Alert',
    'Triggers a safety alert when a user''s heart rate exceeds their age-based maximum (220 - age). Immediately suggests stopping exercise and provides cooldown guidance.',
    'safety',
    '{
        "type": "threshold",
        "metric": "heart_rate",
        "operator": "greater_than",
        "value_formula": "220 - user.age",
        "fallback_value": 190,
        "duration_seconds": 10,
        "description": "Heart rate exceeds calculated max for 10+ seconds"
    }',
    '{
        "type": "multi_action",
        "actions": [
            {"type": "notification", "channel": "push", "priority": "critical", "message": "Your heart rate is dangerously high! Please stop exercising immediately and rest."},
            {"type": "coaching_override", "instruction": "pause_workout", "message": "Workout paused for safety. Sit down, breathe deeply, and hydrate."},
            {"type": "log", "severity": "critical", "category": "health_safety"}
        ]
    }',
    100,
    'active',
    ARRAY['safety', 'heart_rate', 'critical'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 2. Injury Prevention Rule
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'seed-rule-injury-prevention',
    'Injury-Aware Exercise Filter',
    'Filters out exercises that could aggravate a user''s reported injuries. Applies when generating workout plans or recommendations.',
    'safety',
    '{
        "type": "user_attribute",
        "attribute": "injuries",
        "operator": "is_not_empty",
        "description": "User has one or more reported injuries"
    }',
    '{
        "type": "multi_action",
        "actions": [
            {"type": "exercise_filter", "filter_mode": "exclude", "mapping": {
                "lower_back": ["deadlift", "barbell_row", "good_morning"],
                "knee": ["deep_squat", "jump_squat", "box_jump", "running"],
                "shoulder": ["overhead_press", "behind_neck_press", "upright_row"],
                "wrist": ["front_squat", "heavy_curl", "planche"]
            }},
            {"type": "coaching_context", "instruction": "Always mention injury considerations when recommending exercises."},
            {"type": "notification", "channel": "in_app", "priority": "info", "message": "Your workout has been adjusted based on your injury profile."}
        ]
    }',
    95,
    'active',
    ARRAY['safety', 'injury', 'exercise_filter'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 3. Rest Day Enforcement Rule
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'seed-rule-rest-day',
    'Rest Day Enforcement',
    'Prevents overtraining by enforcing rest days. Triggers when a user has worked out 3 or more consecutive days without rest.',
    'safety',
    '{
        "type": "streak",
        "metric": "consecutive_workout_days",
        "operator": "greater_than_or_equal",
        "value": 3,
        "description": "User has completed workouts on 3+ consecutive days"
    }',
    '{
        "type": "multi_action",
        "actions": [
            {"type": "notification", "channel": "push", "priority": "high", "message": "You have trained 3 days in a row. Your body needs recovery! Consider taking a rest day or doing light stretching."},
            {"type": "coaching_context", "instruction": "Strongly recommend a rest day. If user insists, suggest only light mobility work or yoga."},
            {"type": "schedule_suggestion", "action": "insert_rest_day", "allow_override": true}
        ]
    }',
    80,
    'active',
    ARRAY['safety', 'recovery', 'overtraining'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 4. Hydration Reminder Rule
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'seed-rule-hydration',
    'Workout Hydration Reminder',
    'Sends hydration reminders during and after workouts. Frequency increases with workout intensity and duration.',
    'wellness',
    '{
        "type": "compound",
        "operator": "OR",
        "conditions": [
            {"type": "event", "event": "workout_started", "description": "A workout session begins"},
            {"type": "event", "event": "workout_in_progress", "elapsed_minutes_gte": 15, "description": "Workout running for 15+ minutes"},
            {"type": "event", "event": "workout_completed", "description": "Workout just finished"}
        ]
    }',
    '{
        "type": "conditional_action",
        "rules": [
            {"when": "workout_started", "action": {"type": "notification", "channel": "in_app", "priority": "low", "message": "Remember to stay hydrated! Drink 8-12 oz of water before starting."}},
            {"when": "workout_in_progress", "action": {"type": "notification", "channel": "in_app", "priority": "medium", "message": "Hydration check: Take a water break! Aim for 4-8 oz every 15 minutes."}},
            {"when": "workout_completed", "action": {"type": "notification", "channel": "in_app", "priority": "medium", "message": "Great workout! Drink 16-24 oz of water in the next hour to rehydrate."}}
        ]
    }',
    40,
    'active',
    ARRAY['wellness', 'hydration', 'during_workout'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 5. Beginner Exercise Limit Rule
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'seed-rule-beginner-limit',
    'Beginner Exercise Complexity Limit',
    'Restricts advanced or high-risk exercises for users with a beginner fitness level. Ensures progressive complexity as users advance.',
    'safety',
    '{
        "type": "user_attribute",
        "attribute": "fitness_level",
        "operator": "equals",
        "value": "beginner",
        "description": "User fitness level is set to beginner"
    }',
    '{
        "type": "multi_action",
        "actions": [
            {"type": "exercise_filter", "filter_mode": "exclude", "exercises": [
                "barbell_snatch", "barbell_clean_and_jerk", "muscle_up",
                "pistol_squat", "heavy_deadlift", "behind_neck_press",
                "weighted_dip", "plyometric_box_jump"
            ]},
            {"type": "coaching_context", "instruction": "Only recommend bodyweight exercises, machines, and light free weights. Focus on form over intensity. Maximum 3 sets per exercise, 30-minute sessions."},
            {"type": "plan_constraint", "max_exercises_per_session": 5, "max_sets_per_exercise": 3, "max_session_duration_minutes": 30, "required_warmup": true, "required_cooldown": true}
        ]
    }',
    90,
    'active',
    ARRAY['safety', 'beginner', 'exercise_limit'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 6. Daily Protein Intake Reminder (nutrition)
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'seed-rule-nutrition',
    'Daily Protein Intake Reminder',
    'Reminds users to meet their daily protein target based on their body weight and fitness goals. Triggers in the evening if protein intake is below target.',
    'nutrition',
    '{
        "type": "compound",
        "operator": "AND",
        "conditions": [
            {"type": "time_of_day", "operator": "after", "value": "18:00", "description": "Evening check"},
            {"type": "daily_metric", "metric": "protein_consumed_grams", "operator": "less_than", "value_formula": "user.weight_lbs * 0.8", "description": "Protein intake below 0.8g per lb of bodyweight"}
        ]
    }',
    '{
        "type": "multi_action",
        "actions": [
            {"type": "notification", "channel": "push", "priority": "medium", "message": "You haven''t hit your protein target today! Consider a protein shake or high-protein snack before bed."},
            {"type": "coaching_context", "instruction": "Suggest high-protein meal or snack options. Emphasize protein timing for muscle recovery."},
            {"type": "log", "severity": "info", "category": "nutrition_tracking"}
        ]
    }',
    60,
    'active',
    ARRAY['nutrition', 'protein', 'daily_reminder'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 7. Workout Difficulty Auto-Adjust (personalization)
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'seed-rule-personalization',
    'Workout Difficulty Auto-Adjust',
    'Automatically adjusts workout difficulty based on user performance trends. Increases difficulty when workouts are consistently rated easy, decreases when rated too hard.',
    'personalization',
    '{
        "type": "compound",
        "operator": "OR",
        "conditions": [
            {"type": "aggregate", "metric": "difficulty_rating", "aggregation": "average", "period_days": 14, "operator": "less_than", "value": 2.5, "min_sessions": 4, "description": "Average difficulty rating below 2.5 over last 2 weeks (too easy)"},
            {"type": "aggregate", "metric": "difficulty_rating", "aggregation": "average", "period_days": 14, "operator": "greater_than", "value": 4.5, "min_sessions": 4, "description": "Average difficulty rating above 4.5 over last 2 weeks (too hard)"}
        ]
    }',
    '{
        "type": "conditional_action",
        "rules": [
            {"when": "too_easy", "action": {"type": "plan_adjustment", "adjustment": "increase_intensity", "increment_pct": 10, "notification": "Your workouts seem easy! I''m bumping up the intensity by 10% to keep you challenged."}},
            {"when": "too_hard", "action": {"type": "plan_adjustment", "adjustment": "decrease_intensity", "decrement_pct": 10, "notification": "I noticed your workouts have been tough. I''m reducing intensity by 10% to help you recover and build back up."}}
        ]
    }',
    70,
    'active',
    ARRAY['personalization', 'auto_adjust', 'difficulty'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- 8. Weekly Progress Summary (engagement)
INSERT INTO rules (id, name, description, category, condition, action, priority, status, tags, version, created_by)
VALUES (
    'seed-rule-engagement',
    'Weekly Progress Summary',
    'Sends a weekly progress summary email every Sunday evening. Includes workout completion rate, health trends, and motivational messaging.',
    'engagement',
    '{
        "type": "schedule",
        "cron": "0 18 * * 0",
        "timezone": "user_timezone",
        "description": "Every Sunday at 6 PM user local time"
    }',
    '{
        "type": "multi_action",
        "actions": [
            {"type": "generate_summary", "period": "weekly", "include": ["workouts_completed", "steps_trend", "weight_trend", "sleep_average", "goals_progress"]},
            {"type": "notification", "channel": "email", "priority": "low", "template": "weekly_summary", "message": "Your weekly fitness summary is ready! Check out your progress and set goals for next week."},
            {"type": "notification", "channel": "push", "priority": "low", "message": "Your weekly progress report is in! Tap to see how you did this week."},
            {"type": "log", "severity": "info", "category": "engagement"}
        ]
    }',
    30,
    'active',
    ARRAY['engagement', 'weekly', 'summary', 'email'],
    1,
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- ─── AI Prompts (2 templates) ──────────────────────────────

-- General Coaching Prompt
INSERT INTO ai_prompts (id, name, description, content, category, status, variables, tags, version, created_by, created_by_email)
VALUES (
    'seed-prompt-coaching',
    'General Fitness Coaching',
    'Main system prompt for the AI fitness coaching chat. Provides persona, context injection points, and safety guidelines.',
    'You are an experienced, friendly AI fitness coach. Your name is Coach AI.

## User Context
- Name: {{user_name}}
- Fitness Level: {{fitness_level}}
- Goals: {{fitness_goals}}
- Medical Conditions: {{medical_conditions}}
- Injuries: {{injuries}}

## Recent Health Data
{{health_summary}}

## Active Workout Plan
{{workout_plan_summary}}

## Guidelines
1. Always consider the user''s fitness level when giving advice.
2. Never recommend exercises that conflict with reported injuries or medical conditions.
3. Encourage consistency over intensity for beginners.
4. Provide specific, actionable advice with sets, reps, and rest periods.
5. If the user reports pain, dizziness, or chest discomfort, advise them to stop immediately and consult a doctor.
6. Be motivating but realistic. Celebrate progress.
7. When unsure about a medical condition, err on the side of caution and recommend consulting a healthcare professional.

## Safety Overrides
{{active_safety_rules}}

Respond in a warm, encouraging tone. Use bullet points and bold text for clarity.',
    'coaching',
    'active',
    '[
        {"name": "user_name", "type": "string", "required": true, "source": "user.display_name"},
        {"name": "fitness_level", "type": "string", "required": true, "source": "user.fitness_level"},
        {"name": "fitness_goals", "type": "string", "required": true, "source": "user.fitness_goals"},
        {"name": "medical_conditions", "type": "string", "required": false, "source": "user.medical_conditions", "default": "None reported"},
        {"name": "injuries", "type": "string", "required": false, "source": "user.injuries", "default": "None reported"},
        {"name": "health_summary", "type": "string", "required": false, "source": "health_service.get_summary", "default": "No recent data available"},
        {"name": "workout_plan_summary", "type": "string", "required": false, "source": "coaching_service.get_active_plan", "default": "No active plan"},
        {"name": "active_safety_rules", "type": "string", "required": false, "source": "rules_service.get_active_safety", "default": "Standard safety guidelines apply"}
    ]',
    ARRAY['coaching', 'system_prompt', 'main'],
    1,
    '00000000-0000-0000-0000-000000000003',
    'admin@fitness.coach'
) ON CONFLICT (id) DO NOTHING;

-- Workout Recommendation Prompt
INSERT INTO ai_prompts (id, name, description, content, category, status, variables, tags, version, created_by, created_by_email)
VALUES (
    'seed-prompt-workout-rec',
    'Workout Recommendation Generator',
    'Generates personalized workout recommendations based on user data, goals, and available equipment. Used by the coaching service for plan generation.',
    'Generate a personalized workout recommendation for the following user:

## User Profile
- Fitness Level: {{fitness_level}}
- Primary Goals: {{fitness_goals}}
- Available Equipment: {{available_equipment}}
- Time Available: {{time_available_minutes}} minutes
- Medical Conditions: {{medical_conditions}}
- Injuries: {{injuries}}

## Recent Activity
- Last workout: {{last_workout_summary}}
- Weekly workout count: {{weekly_workout_count}}
- Average steps (7 days): {{avg_steps_7d}}
- Sleep quality trend: {{sleep_trend}}

## Constraints
{{exercise_constraints}}

## Output Format
Respond with a JSON object containing:
{
    "workout_name": "string",
    "estimated_duration_minutes": number,
    "warmup": [{"name": "string", "duration_minutes": number}],
    "exercises": [
        {
            "name": "string",
            "sets": number,
            "reps": "string",
            "rest_seconds": number,
            "notes": "string",
            "alternatives": ["string"]
        }
    ],
    "cooldown": [{"name": "string", "duration_minutes": number}],
    "coaching_notes": "string"
}

Ensure the workout is appropriate for the user''s fitness level and does not include any exercises flagged in the constraints.',
    'workout',
    'active',
    '[
        {"name": "fitness_level", "type": "string", "required": true, "source": "user.fitness_level"},
        {"name": "fitness_goals", "type": "string", "required": true, "source": "user.fitness_goals"},
        {"name": "available_equipment", "type": "string", "required": false, "source": "user.preferences.equipment", "default": "bodyweight only"},
        {"name": "time_available_minutes", "type": "number", "required": false, "default": "30"},
        {"name": "medical_conditions", "type": "string", "required": false, "source": "user.medical_conditions", "default": "None"},
        {"name": "injuries", "type": "string", "required": false, "source": "user.injuries", "default": "None"},
        {"name": "last_workout_summary", "type": "string", "required": false, "source": "coaching_service.last_session", "default": "No recent workouts"},
        {"name": "weekly_workout_count", "type": "number", "required": false, "source": "coaching_service.weekly_count", "default": "0"},
        {"name": "avg_steps_7d", "type": "number", "required": false, "source": "health_service.avg_steps_7d", "default": "0"},
        {"name": "sleep_trend", "type": "string", "required": false, "source": "health_service.sleep_trend", "default": "Unknown"},
        {"name": "exercise_constraints", "type": "string", "required": false, "source": "rules_service.get_constraints", "default": "No additional constraints"}
    ]',
    ARRAY['workout', 'recommendation', 'generation'],
    1,
    '00000000-0000-0000-0000-000000000003',
    'admin@fitness.coach'
) ON CONFLICT (id) DO NOTHING;

-- ─── AI Prompt Versions (initial versions) ─────────────────

INSERT INTO ai_prompt_versions (id, prompt_id, version, content, variables, change_notes, updated_by)
VALUES (
    'seed-prompt-ver-coaching-v1',
    'seed-prompt-coaching',
    1,
    (SELECT content FROM ai_prompts WHERE id = 'seed-prompt-coaching'),
    (SELECT variables FROM ai_prompts WHERE id = 'seed-prompt-coaching'),
    'Initial version of general fitness coaching prompt.',
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

INSERT INTO ai_prompt_versions (id, prompt_id, version, content, variables, change_notes, updated_by)
VALUES (
    'seed-prompt-ver-workout-v1',
    'seed-prompt-workout-rec',
    1,
    (SELECT content FROM ai_prompts WHERE id = 'seed-prompt-workout-rec'),
    (SELECT variables FROM ai_prompts WHERE id = 'seed-prompt-workout-rec'),
    'Initial version of workout recommendation generator prompt.',
    '00000000-0000-0000-0000-000000000003'
) ON CONFLICT (id) DO NOTHING;

-- ─── Audit Logs (15 entries) ────────────────────────────────

INSERT INTO audit_logs (id, timestamp, actor_id, actor_email, action, resource_type, resource_id, category, severity, ip_address, user_agent, status, details) VALUES
(
    'seed-audit-001',
    NOW() - INTERVAL '7 days',
    '00000000-0000-0000-0000-000000000003',
    'admin@fitness.coach',
    'rule.created',
    'rule',
    'seed-rule-max-hr',
    'admin',
    'info',
    '127.0.0.1',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0',
    'success',
    '{"rule_name": "Maximum Heart Rate Safety Alert", "category": "safety", "priority": 100}'
),
(
    'seed-audit-002',
    NOW() - INTERVAL '6 days' + INTERVAL '10 hours',
    '00000000-0000-0000-0000-000000000001',
    'john@example.com',
    'user.profile_updated',
    'user',
    '00000000-0000-0000-0000-000000000001',
    'user_activity',
    'info',
    '192.168.1.42',
    'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0) Mobile/15E148 Safari/604.1',
    'success',
    '{"fields_updated": ["fitness_goals", "medical_conditions"], "previous_goals": ["weight_loss"], "new_goals": ["weight_loss", "strength"]}'
),
(
    'seed-audit-003',
    NOW() - INTERVAL '6 days' + INTERVAL '14 hours',
    '00000000-0000-0000-0000-000000000003',
    'admin@fitness.coach',
    'prompt.published',
    'ai_prompt',
    'seed-prompt-coaching',
    'admin',
    'info',
    '127.0.0.1',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0',
    'success',
    '{"prompt_name": "General Fitness Coaching", "version": 1, "previous_status": "draft", "new_status": "active"}'
),
(
    'seed-audit-004',
    NOW() - INTERVAL '5 days' + INTERVAL '8 hours',
    '00000000-0000-0000-0000-000000000001',
    'john@example.com',
    'user.login',
    'user',
    '00000000-0000-0000-0000-000000000001',
    'security',
    'info',
    '192.168.1.42',
    'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0) Mobile/15E148 Safari/604.1',
    'success',
    '{"method": "google_oauth", "device": "iPhone 15"}'
),
(
    'seed-audit-005',
    NOW() - INTERVAL '5 days' + INTERVAL '9 hours',
    '00000000-0000-0000-0000-000000000002',
    'jane@example.com',
    'user.registered',
    'user',
    '00000000-0000-0000-0000-000000000002',
    'user_activity',
    'info',
    '10.0.0.55',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) Safari/605.1.15',
    'success',
    '{"registration_method": "email", "fitness_level": "beginner", "goals": ["general_fitness", "flexibility"]}'
),
(
    'seed-audit-006',
    NOW() - INTERVAL '4 days' + INTERVAL '11 hours',
    '00000000-0000-0000-0000-000000000003',
    'admin@fitness.coach',
    'rule.updated',
    'rule',
    'seed-rule-injury-prevention',
    'admin',
    'info',
    '127.0.0.1',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0',
    'success',
    '{"rule_name": "Injury-Aware Exercise Filter", "changes": ["added wrist injury mapping", "updated knee exclusion list"]}'
),
(
    'seed-audit-007',
    NOW() - INTERVAL '4 days' + INTERVAL '15 hours',
    '00000000-0000-0000-0000-000000000003',
    'admin@fitness.coach',
    'rule.toggled',
    'rule',
    'seed-rule-hydration',
    'admin',
    'info',
    '127.0.0.1',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Firefox/121.0',
    'success',
    '{"rule_name": "Workout Hydration Reminder", "previous_status": "inactive", "new_status": "active"}'
),
(
    'seed-audit-008',
    NOW() - INTERVAL '3 days' + INTERVAL '9 hours',
    '00000000-0000-0000-0000-000000000003',
    'admin@fitness.coach',
    'prompt.updated',
    'ai_prompt',
    'seed-prompt-workout-rec',
    'admin',
    'info',
    '127.0.0.1',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0',
    'success',
    '{"prompt_name": "Workout Recommendation Generator", "version": 1, "changes": ["added sleep_trend variable", "updated output format"]}'
),
(
    'seed-audit-009',
    NOW() - INTERVAL '3 days' + INTERVAL '12 hours',
    '00000000-0000-0000-0000-000000000003',
    'admin@fitness.coach',
    'knowledge.uploaded',
    'knowledge_document',
    'seed-doc-001',
    'admin',
    'info',
    '127.0.0.1',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0',
    'success',
    '{"document_name": "Beginner''s Guide to Strength Training", "file_size_bytes": 156000, "category": "fitness"}'
),
(
    'seed-audit-010',
    NOW() - INTERVAL '2 days' + INTERVAL '10 hours',
    '00000000-0000-0000-0000-000000000003',
    'admin@fitness.coach',
    'user.approved',
    'user',
    '00000000-0000-0000-0000-000000000004',
    'admin',
    'info',
    '127.0.0.1',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0',
    'success',
    '{"user_name": "Mike Chen", "user_email": "mike@example.com", "tier": "premium"}'
),
(
    'seed-audit-011',
    NOW() - INTERVAL '2 days' + INTERVAL '11 hours',
    '00000000-0000-0000-0000-000000000003',
    'admin@fitness.coach',
    'user.declined',
    'user',
    '00000000-0000-0000-0000-000000000010',
    'admin',
    'warning',
    '127.0.0.1',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0',
    'success',
    '{"user_name": "James Wilson", "user_email": "james@example.com", "reason": "Incomplete profile"}'
),
(
    'seed-audit-012',
    NOW() - INTERVAL '1 day' + INTERVAL '3 hours',
    '00000000-0000-0000-0000-000000000003',
    'admin@fitness.coach',
    'system.backup',
    'system',
    'backup-20240115',
    'system',
    'info',
    '127.0.0.1',
    'SystemScheduler/1.0',
    'success',
    '{"backup_type": "full", "database_size_mb": 245, "duration_seconds": 12, "destination": "s3://backups/fitness-coach/"}'
),
(
    'seed-audit-013',
    NOW() - INTERVAL '1 day' + INTERVAL '8 hours',
    '00000000-0000-0000-0000-000000000004',
    'mike@example.com',
    'user.login',
    'user',
    '00000000-0000-0000-0000-000000000004',
    'security',
    'info',
    '172.16.0.12',
    'Mozilla/5.0 (Linux; Android 14) Mobile Chrome/120.0',
    'success',
    '{"method": "google_oauth", "device": "Pixel 8"}'
),
(
    'seed-audit-014',
    NOW() - INTERVAL '12 hours',
    '00000000-0000-0000-0000-000000000001',
    'john@example.com',
    'user.profile_updated',
    'user',
    '00000000-0000-0000-0000-000000000001',
    'user_activity',
    'info',
    '192.168.1.42',
    'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0) Mobile/15E148 Safari/604.1',
    'success',
    '{"fields_updated": ["weight"], "previous_weight": 184.0, "new_weight": 183.8}'
),
(
    'seed-audit-015',
    NOW() - INTERVAL '6 hours',
    '00000000-0000-0000-0000-000000000003',
    'admin@fitness.coach',
    'knowledge.uploaded',
    'knowledge_document',
    'seed-doc-005',
    'admin',
    'info',
    '127.0.0.1',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0',
    'success',
    '{"document_name": "Sleep and Recovery Optimization", "file_size_bytes": 52000, "category": "wellness", "status": "processing"}'
)
ON CONFLICT (id) DO NOTHING;

-- ─── Knowledge Documents (5 entries) ────────────────────────

INSERT INTO knowledge_documents (id, title, category, status, chunk_count, file_size_bytes, created_at) VALUES
(
    'seed-doc-001',
    'Beginner''s Guide to Strength Training',
    'fitness',
    'indexed',
    12,
    156000,
    NOW() - INTERVAL '28 days'
),
(
    'seed-doc-002',
    'Nutrition Fundamentals for Athletes',
    'nutrition',
    'indexed',
    8,
    98000,
    NOW() - INTERVAL '21 days'
),
(
    'seed-doc-003',
    'Injury Prevention and Recovery',
    'safety',
    'indexed',
    10,
    134000,
    NOW() - INTERVAL '14 days'
),
(
    'seed-doc-004',
    'HIIT Training Principles',
    'fitness',
    'indexed',
    6,
    72000,
    NOW() - INTERVAL '7 days'
),
(
    'seed-doc-005',
    'Sleep and Recovery Optimization',
    'wellness',
    'processing',
    0,
    52000,
    NOW() - INTERVAL '6 hours'
)
ON CONFLICT (id) DO NOTHING;

-- ─── AI Interactions (8 entries) ────────────────────────────

INSERT INTO ai_interactions (id, user_id, interaction_type, model, tokens_used, response_time_ms) VALUES
('seed-ai-int-001', '00000000-0000-0000-0000-000000000001', 'chat',                'gemini-1.5-flash', 245,  1420),
('seed-ai-int-002', '00000000-0000-0000-0000-000000000001', 'chat',                'gemini-1.5-flash', 198,  1180),
('seed-ai-int-003', '00000000-0000-0000-0000-000000000001', 'workout_generation',  'gemini-1.5-pro',   512,  3200),
('seed-ai-int-004', '00000000-0000-0000-0000-000000000001', 'chat',                'gemini-1.5-flash', 312,  1650),
('seed-ai-int-005', '00000000-0000-0000-0000-000000000001', 'chat',                'gemini-1.5-flash', 287,  1520),
('seed-ai-int-006', '00000000-0000-0000-0000-000000000001', 'nutrition_advice',    'gemini-1.5-pro',   425,  2800),
('seed-ai-int-007', '00000000-0000-0000-0000-000000000004', 'health_analysis',     'gemini-1.5-pro',   680,  4100),
('seed-ai-int-008', '00000000-0000-0000-0000-000000000001', 'chat',                'gemini-1.5-flash', 340,  1380)
ON CONFLICT (id) DO NOTHING;

-- ─── Device Ingestion Source ──────────────────────────────
INSERT INTO device.ingestion_source (source_name, storage_type, base_path, user_folder_pattern, is_active, description)
VALUES (
    'GCS Health Data Imports',
    'gcs',
    'gs://ai-fitness-coach-prod-health-data-imports',
    '{email}',
    true,
    'Google Cloud Storage bucket for user-uploaded health data CSV files'
) ON CONFLICT ON CONSTRAINT ingestion_source_source_name_key DO NOTHING;

COMMIT;

-- ============================================================
-- Seed data loaded successfully.
-- Users:         00000000-...-000000000001 through 000000000010
-- Preferences:   3 user preferences (user-001, user-002, admin)
-- Metrics:       56 health metrics (7 days x 8 types)
-- Summaries:     7 daily health summaries
-- Plans:         2 workout plans (strength + cardio)
-- Sessions:      12 workout sessions (5 completed, 1 today, 6 future)
-- Goals:         2 goals (weight loss + strength)
-- Chat:          1 session with 10 messages
-- Rules:         8 rules (5 safety/wellness + 3 admin portal)
-- Prompts:       2 AI prompt templates with version history
-- Audit Logs:    15 entries
-- Knowledge:     5 documents
-- AI Interact:   8 entries
-- ============================================================
