# Analytics Function Requirements

## Overview

This document outlines the detailed requirements for the Analytics Function, including event types, data schemas, and aggregation logic.

## Event Types

### 1. user_session

Tracks user session start and end events for engagement metrics.

**Event Schema:**
```json
{
  "event_type": "user_session",
  "event_id": "uuid",
  "timestamp": "ISO8601",
  "user_id": "string",
  "session_id": "string",
  "action": "start|end",
  "device_type": "mobile|web|tablet",
  "app_version": "string",
  "platform": "ios|android|web",
  "metadata": {
    "screen_resolution": "string",
    "timezone": "string",
    "locale": "string"
  }
}
```

**Metrics Derived:**
- Daily Active Users (DAU)
- Monthly Active Users (MAU)
- Session duration
- Sessions per user
- Device/platform distribution

### 2. chat_interaction

Tracks AI chat interactions for conversation analytics.

**Event Schema:**
```json
{
  "event_type": "chat_interaction",
  "event_id": "uuid",
  "timestamp": "ISO8601",
  "user_id": "string",
  "session_id": "string",
  "conversation_id": "string",
  "interaction_type": "user_message|ai_response|feedback",
  "message_length": "integer",
  "response_time_ms": "integer",
  "intent_detected": "string",
  "sentiment_score": "float",
  "metadata": {
    "model_version": "string",
    "tokens_used": "integer",
    "feedback_rating": "integer|null"
  }
}
```

**Metrics Derived:**
- Conversations per user
- Average response time
- Intent distribution
- User satisfaction scores
- Token usage

### 3. workout_logged

Tracks workout completion events for fitness engagement.

**Event Schema:**
```json
{
  "event_type": "workout_logged",
  "event_id": "uuid",
  "timestamp": "ISO8601",
  "user_id": "string",
  "workout_id": "string",
  "workout_type": "strength|cardio|flexibility|hiit|custom",
  "duration_minutes": "integer",
  "calories_burned": "integer",
  "exercises_completed": "integer",
  "difficulty_level": "beginner|intermediate|advanced",
  "completion_rate": "float",
  "metadata": {
    "source": "manual|ai_recommended|program",
    "heart_rate_avg": "integer|null",
    "equipment_used": ["string"]
  }
}
```

**Metrics Derived:**
- Workouts per user per week
- Popular workout types
- Average workout duration
- Completion rates
- Difficulty progression

### 4. feature_usage

Tracks feature interaction for product analytics.

**Event Schema:**
```json
{
  "event_type": "feature_usage",
  "event_id": "uuid",
  "timestamp": "ISO8601",
  "user_id": "string",
  "session_id": "string",
  "feature_name": "string",
  "action": "view|click|complete|error",
  "duration_ms": "integer|null",
  "success": "boolean",
  "metadata": {
    "feature_version": "string",
    "ab_test_group": "string|null",
    "error_code": "string|null"
  }
}
```

**Metrics Derived:**
- Feature adoption rates
- Feature engagement frequency
- Error rates by feature
- A/B test results

## BigQuery Table Schemas

### Dataset: `fitness_analytics`

#### Table: `raw_events`
Stores all raw incoming events for audit and reprocessing.

#### Table: `user_sessions`
Aggregated session data with calculated durations.

#### Table: `chat_metrics`
Aggregated chat interaction metrics.

#### Table: `workout_metrics`
Aggregated workout data and statistics.

#### Table: `feature_metrics`
Aggregated feature usage data.

#### Table: `daily_aggregates`
Daily rollup of key metrics across all event types.

See `bigquery-schemas.md` for detailed table definitions.

## Aggregation Logic

### Real-time Processing

1. **Event Validation**
   - Validate required fields exist
   - Validate data types match schema
   - Validate timestamp is within acceptable range (not future, not too old)
   - Reject invalid events with logging

2. **Event Transformation**
   - Normalize timestamps to UTC
   - Extract date partitions
   - Enrich with derived fields (day of week, hour of day, etc.)
   - Hash sensitive data if needed

3. **BigQuery Insertion**
   - Insert into raw_events table
   - Insert into appropriate metrics table based on event type
   - Use streaming inserts for real-time data

### Batch Aggregation (Scheduled)

Daily aggregation jobs compute:

1. **Session Aggregates**
   - Calculate session durations (match start/end events)
   - Compute DAU/WAU/MAU
   - Platform distribution percentages

2. **Chat Aggregates**
   - Average response times
   - Conversations per user
   - Intent frequency distribution
   - Satisfaction score averages

3. **Workout Aggregates**
   - Weekly workout counts per user
   - Popular workout types
   - Average completion rates
   - Calorie trends

4. **Feature Aggregates**
   - Feature adoption rates
   - Error rates
   - Usage trends

## Error Handling

- Invalid events logged to `error_events` table
- Dead letter queue for failed processing
- Retry logic with exponential backoff
- Alerting on error rate thresholds

## Data Retention

| Table | Retention |
|-------|-----------|
| raw_events | 90 days |
| *_metrics | 2 years |
| daily_aggregates | Indefinite |
| error_events | 30 days |

## Performance Requirements

- Process 1000 events/second sustained
- p99 latency < 500ms
- 99.9% availability
- Zero data loss (at-least-once delivery)
