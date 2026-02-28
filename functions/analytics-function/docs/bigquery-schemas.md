# BigQuery Table Schemas

This document defines the BigQuery table schemas for the Analytics Function.

## Dataset: `fitness_analytics`

### Table: `raw_events`

Stores all raw incoming events for audit and reprocessing purposes.

```sql
CREATE TABLE IF NOT EXISTS `fitness_analytics.raw_events` (
  event_id STRING NOT NULL,
  event_type STRING NOT NULL,
  timestamp TIMESTAMP NOT NULL,
  user_id STRING,
  session_id STRING,
  event_date DATE NOT NULL,
  event_hour INT64,
  day_of_week STRING,
  raw_payload STRING,
  processed_at TIMESTAMP NOT NULL,
  processing_version STRING,
  -- Event-specific fields (nullable, populated based on event_type)
  action STRING,
  device_type STRING,
  platform STRING,
  app_version STRING,
  conversation_id STRING,
  interaction_type STRING,
  message_length INT64,
  response_time_ms INT64,
  intent_detected STRING,
  sentiment_score FLOAT64,
  workout_id STRING,
  workout_type STRING,
  duration_minutes INT64,
  calories_burned INT64,
  exercises_completed INT64,
  difficulty_level STRING,
  completion_rate FLOAT64,
  feature_name STRING,
  duration_ms INT64,
  success BOOL,
  metadata STRING
)
PARTITION BY event_date
CLUSTER BY event_type, user_id
OPTIONS (
  description = 'Raw analytics events from all sources',
  partition_expiration_days = 90
);
```

### Table: `user_sessions`

Aggregated user session data.

```sql
CREATE TABLE IF NOT EXISTS `fitness_analytics.user_sessions` (
  event_id STRING NOT NULL,
  event_date DATE NOT NULL,
  timestamp TIMESTAMP NOT NULL,
  user_id STRING NOT NULL,
  session_id STRING NOT NULL,
  action STRING NOT NULL,
  device_type STRING,
  platform STRING,
  app_version STRING,
  processed_at TIMESTAMP NOT NULL,
  -- Calculated fields (populated by batch jobs)
  session_duration_seconds INT64,
  is_bounce BOOL
)
PARTITION BY event_date
CLUSTER BY user_id, session_id
OPTIONS (
  description = 'User session events and metrics'
);
```

### Table: `chat_metrics`

Chat interaction metrics.

```sql
CREATE TABLE IF NOT EXISTS `fitness_analytics.chat_metrics` (
  event_id STRING NOT NULL,
  event_date DATE NOT NULL,
  timestamp TIMESTAMP NOT NULL,
  user_id STRING NOT NULL,
  session_id STRING,
  conversation_id STRING NOT NULL,
  interaction_type STRING NOT NULL,
  message_length INT64,
  response_time_ms INT64,
  intent_detected STRING,
  sentiment_score FLOAT64,
  processed_at TIMESTAMP NOT NULL
)
PARTITION BY event_date
CLUSTER BY user_id, conversation_id
OPTIONS (
  description = 'AI chat interaction metrics'
);
```

### Table: `workout_metrics`

Workout completion metrics.

```sql
CREATE TABLE IF NOT EXISTS `fitness_analytics.workout_metrics` (
  event_id STRING NOT NULL,
  event_date DATE NOT NULL,
  timestamp TIMESTAMP NOT NULL,
  user_id STRING NOT NULL,
  workout_id STRING NOT NULL,
  workout_type STRING NOT NULL,
  duration_minutes INT64 NOT NULL,
  calories_burned INT64,
  exercises_completed INT64,
  difficulty_level STRING,
  completion_rate FLOAT64,
  processed_at TIMESTAMP NOT NULL
)
PARTITION BY event_date
CLUSTER BY user_id, workout_type
OPTIONS (
  description = 'Workout completion metrics'
);
```

### Table: `feature_metrics`

Feature usage metrics.

```sql
CREATE TABLE IF NOT EXISTS `fitness_analytics.feature_metrics` (
  event_id STRING NOT NULL,
  event_date DATE NOT NULL,
  timestamp TIMESTAMP NOT NULL,
  user_id STRING NOT NULL,
  session_id STRING,
  feature_name STRING NOT NULL,
  action STRING NOT NULL,
  duration_ms INT64,
  success BOOL,
  processed_at TIMESTAMP NOT NULL
)
PARTITION BY event_date
CLUSTER BY feature_name, user_id
OPTIONS (
  description = 'Feature usage metrics'
);
```

### Table: `daily_aggregates`

Daily rollup of key metrics.

```sql
CREATE TABLE IF NOT EXISTS `fitness_analytics.daily_aggregates` (
  aggregate_date DATE NOT NULL,
  metric_type STRING NOT NULL,
  metric_name STRING NOT NULL,
  metric_value FLOAT64 NOT NULL,
  dimension_name STRING,
  dimension_value STRING,
  calculated_at TIMESTAMP NOT NULL
)
PARTITION BY aggregate_date
CLUSTER BY metric_type, metric_name
OPTIONS (
  description = 'Daily aggregated metrics for reporting'
);
```

### Table: `error_events`

Failed event processing logs.

```sql
CREATE TABLE IF NOT EXISTS `fitness_analytics.error_events` (
  error_id STRING NOT NULL,
  timestamp TIMESTAMP NOT NULL,
  error_message STRING NOT NULL,
  raw_payload STRING,
  event_type STRING,
  user_id STRING
)
PARTITION BY DATE(timestamp)
OPTIONS (
  description = 'Failed event processing logs',
  partition_expiration_days = 30
);
```

## Views

### View: `v_daily_active_users`

```sql
CREATE OR REPLACE VIEW `fitness_analytics.v_daily_active_users` AS
SELECT
  event_date,
  COUNT(DISTINCT user_id) AS daily_active_users,
  COUNT(DISTINCT session_id) AS total_sessions,
  COUNT(*) AS total_events
FROM `fitness_analytics.user_sessions`
WHERE action = 'start'
GROUP BY event_date
ORDER BY event_date DESC;
```

### View: `v_chat_performance`

```sql
CREATE OR REPLACE VIEW `fitness_analytics.v_chat_performance` AS
SELECT
  event_date,
  COUNT(DISTINCT conversation_id) AS total_conversations,
  COUNT(DISTINCT user_id) AS users_with_chats,
  AVG(response_time_ms) AS avg_response_time_ms,
  AVG(sentiment_score) AS avg_sentiment_score,
  COUNT(*) AS total_interactions
FROM `fitness_analytics.chat_metrics`
GROUP BY event_date
ORDER BY event_date DESC;
```

### View: `v_workout_summary`

```sql
CREATE OR REPLACE VIEW `fitness_analytics.v_workout_summary` AS
SELECT
  event_date,
  workout_type,
  COUNT(*) AS workout_count,
  COUNT(DISTINCT user_id) AS unique_users,
  AVG(duration_minutes) AS avg_duration_minutes,
  SUM(calories_burned) AS total_calories_burned,
  AVG(completion_rate) AS avg_completion_rate
FROM `fitness_analytics.workout_metrics`
GROUP BY event_date, workout_type
ORDER BY event_date DESC, workout_count DESC;
```

### View: `v_feature_adoption`

```sql
CREATE OR REPLACE VIEW `fitness_analytics.v_feature_adoption` AS
SELECT
  event_date,
  feature_name,
  COUNT(DISTINCT user_id) AS unique_users,
  COUNT(*) AS total_interactions,
  COUNTIF(success = TRUE) AS successful_interactions,
  SAFE_DIVIDE(COUNTIF(success = TRUE), COUNT(*)) AS success_rate,
  AVG(duration_ms) AS avg_duration_ms
FROM `fitness_analytics.feature_metrics`
GROUP BY event_date, feature_name
ORDER BY event_date DESC, unique_users DESC;
```

## Setup Script

Run this script to create the dataset and all tables:

```bash
#!/bin/bash
PROJECT_ID="your-project-id"
DATASET="fitness_analytics"
LOCATION="US"

# Create dataset
bq --project_id=$PROJECT_ID mk \
  --dataset \
  --location=$LOCATION \
  --description="Analytics data for AI Fitness Coach" \
  $DATASET

# Create tables (run each CREATE TABLE statement above)
bq query --project_id=$PROJECT_ID --use_legacy_sql=false < create_tables.sql
```

## Data Retention Policies

| Table | Partition Expiration | Purpose |
|-------|---------------------|---------|
| raw_events | 90 days | Audit trail, reprocessing |
| user_sessions | None | Long-term user analysis |
| chat_metrics | None | AI performance tracking |
| workout_metrics | None | Fitness trend analysis |
| feature_metrics | None | Product analytics |
| daily_aggregates | None | Historical reporting |
| error_events | 30 days | Debugging |

## Cost Optimization

1. **Partitioning**: All tables are partitioned by date to reduce query costs
2. **Clustering**: Tables are clustered by frequently queried columns
3. **Expiration**: Raw events and errors have automatic expiration
4. **Views**: Pre-aggregated views reduce repeated complex queries
