# ML Prediction Service Data Model

This document describes the PostgreSQL tables and data structures used by the ML Prediction Service.

## Overview

The ML Prediction Service generates and stores personalized predictions for users, including workout recommendations, health forecasts, and goal progress predictions. It also maintains model metadata for versioning and performance tracking.

---

## PostgreSQL Tables

### predictions/{userId}/daily/{date}

Subcollection storing daily predictions for each user.

#### Schema

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `date` | `string` | Yes | Date in YYYY-MM-DD format |
| `userId` | `string` | Yes | Reference to user |
| `generatedAt` | `timestamp` | Yes | When predictions were generated |
| `modelVersion` | `string` | Yes | Model version used |
| `readiness` | `object` | Yes | Readiness prediction |
| `readiness.score` | `number` | Yes | Readiness score (0-100) |
| `readiness.confidence` | `number` | Yes | Confidence level (0-1) |
| `readiness.factors` | `array<object>` | Yes | Contributing factors |
| `readiness.factors[].name` | `string` | Yes | Factor name |
| `readiness.factors[].impact` | `number` | Yes | Impact score (-1 to 1) |
| `readiness.factors[].value` | `number` | No | Factor value |
| `readiness.recommendation` | `string` | Yes | Readiness recommendation |
| `workout` | `object` | Yes | Workout prediction |
| `workout.recommendedType` | `string` | Yes | Recommended workout type |
| `workout.recommendedIntensity` | `string` | Yes | Recommended intensity (`low`, `moderate`, `high`) |
| `workout.recommendedDuration` | `number` | Yes | Recommended duration (minutes) |
| `workout.optimalTimeSlots` | `array<string>` | No | Optimal times for workout |
| `workout.avoidExercises` | `array<string>` | No | Exercises to avoid today |
| `workout.focusAreas` | `array<string>` | No | Muscle groups to focus on |
| `nutrition` | `object` | Yes | Nutrition predictions |
| `nutrition.targetCalories` | `number` | Yes | Recommended calorie intake |
| `nutrition.targetProtein` | `number` | Yes | Recommended protein (grams) |
| `nutrition.targetCarbs` | `number` | Yes | Recommended carbs (grams) |
| `nutrition.targetFat` | `number` | Yes | Recommended fat (grams) |
| `nutrition.hydrationTarget` | `number` | Yes | Water intake target (ml) |
| `nutrition.mealTimingSuggestions` | `array<object>` | No | Suggested meal times |
| `recovery` | `object` | Yes | Recovery prediction |
| `recovery.estimatedRecoveryHours` | `number` | Yes | Hours until full recovery |
| `recovery.muscleGroupStatus` | `object` | No | Recovery status by muscle group |
| `recovery.sleepRecommendation` | `number` | Yes | Recommended sleep (hours) |
| `goalProgress` | `array<object>` | No | Goal progress predictions |
| `goalProgress[].goalId` | `string` | Yes | Reference to goal |
| `goalProgress[].currentProgress` | `number` | Yes | Current progress (0-100) |
| `goalProgress[].predictedCompletion` | `timestamp` | No | Predicted completion date |
| `goalProgress[].onTrack` | `boolean` | Yes | Whether on track |
| `goalProgress[].adjustmentSuggestion` | `string` | No | Suggested adjustment |
| `healthRisks` | `array<object>` | No | Potential health risks |
| `healthRisks[].type` | `string` | Yes | Risk type |
| `healthRisks[].severity` | `string` | Yes | Severity (`low`, `medium`, `high`) |
| `healthRisks[].description` | `string` | Yes | Risk description |
| `healthRisks[].recommendation` | `string` | Yes | Recommendation |
| `expiresAt` | `timestamp` | Yes | When prediction expires |

#### Example Document

```json
{
  "date": "2024-02-01",
  "userId": "user_xyz789",
  "generatedAt": "2024-02-01T05:00:00Z",
  "modelVersion": "v2.3.1",
  "readiness": {
    "score": 78,
    "confidence": 0.85,
    "factors": [
      {"name": "sleep_quality", "impact": 0.3, "value": 82},
      {"name": "hrv", "impact": 0.25, "value": 45},
      {"name": "recent_activity", "impact": -0.1, "value": 2},
      {"name": "stress_level", "impact": -0.15, "value": 35}
    ],
    "recommendation": "Good readiness for moderate to high intensity training"
  },
  "workout": {
    "recommendedType": "strength",
    "recommendedIntensity": "moderate",
    "recommendedDuration": 60,
    "optimalTimeSlots": ["07:00-09:00", "17:00-19:00"],
    "avoidExercises": ["heavy deadlifts"],
    "focusAreas": ["upper_body", "core"]
  },
  "nutrition": {
    "targetCalories": 2400,
    "targetProtein": 150,
    "targetCarbs": 280,
    "targetFat": 75,
    "hydrationTarget": 3000,
    "mealTimingSuggestions": [
      {"meal": "pre_workout", "time": "06:00", "focus": "carbs"},
      {"meal": "post_workout", "time": "09:30", "focus": "protein"}
    ]
  },
  "recovery": {
    "estimatedRecoveryHours": 18,
    "muscleGroupStatus": {
      "chest": {"status": "recovered", "percentage": 100},
      "back": {"status": "recovering", "percentage": 85},
      "legs": {"status": "fatigued", "percentage": 60}
    },
    "sleepRecommendation": 7.5
  },
  "goalProgress": [
    {
      "goalId": "goal_weight_001",
      "currentProgress": 50,
      "predictedCompletion": "2024-05-15T00:00:00Z",
      "onTrack": true,
      "adjustmentSuggestion": null
    },
    {
      "goalId": "goal_strength_001",
      "currentProgress": 35,
      "predictedCompletion": "2024-07-01T00:00:00Z",
      "onTrack": false,
      "adjustmentSuggestion": "Increase training frequency to 4 days/week"
    }
  ],
  "healthRisks": [
    {
      "type": "overtraining",
      "severity": "low",
      "description": "Elevated training volume detected over past 2 weeks",
      "recommendation": "Consider a deload week within the next 7 days"
    }
  ],
  "expiresAt": "2024-02-02T05:00:00Z"
}
```

---

### model_metadata

Root collection storing ML model information, versions, and performance metrics.

#### Schema

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | `string` | Yes | Unique model identifier |
| `name` | `string` | Yes | Model name |
| `type` | `string` | Yes | Model type (`readiness`, `workout`, `nutrition`, `recovery`, `goal_progress`) |
| `version` | `string` | Yes | Semantic version |
| `status` | `string` | Yes | Status (`development`, `staging`, `production`, `deprecated`) |
| `description` | `string` | No | Model description |
| `architecture` | `object` | Yes | Model architecture details |
| `architecture.framework` | `string` | Yes | ML framework (`tensorflow`, `pytorch`, `sklearn`, `vertex_ai`) |
| `architecture.type` | `string` | Yes | Algorithm type (`neural_network`, `gradient_boosting`, `ensemble`) |
| `architecture.inputFeatures` | `array<string>` | Yes | Input feature names |
| `architecture.outputFeatures` | `array<string>` | Yes | Output feature names |
| `training` | `object` | Yes | Training information |
| `training.datasetSize` | `number` | Yes | Training dataset size |
| `training.trainedAt` | `timestamp` | Yes | Training timestamp |
| `training.trainingDuration` | `number` | Yes | Training duration (seconds) |
| `training.hyperparameters` | `object` | No | Model hyperparameters |
| `performance` | `object` | Yes | Performance metrics |
| `performance.accuracy` | `number` | No | Accuracy score |
| `performance.precision` | `number` | No | Precision score |
| `performance.recall` | `number` | No | Recall score |
| `performance.f1Score` | `number` | No | F1 score |
| `performance.mae` | `number` | No | Mean absolute error |
| `performance.rmse` | `number` | No | Root mean square error |
| `performance.r2` | `number` | No | R-squared score |
| `deployment` | `object` | No | Deployment information |
| `deployment.endpoint` | `string` | No | Model endpoint URL |
| `deployment.region` | `string` | No | Deployment region |
| `deployment.instances` | `number` | No | Number of instances |
| `deployment.deployedAt` | `timestamp` | No | Deployment timestamp |
| `monitoring` | `object` | No | Model monitoring stats |
| `monitoring.predictionCount` | `number` | No | Total predictions made |
| `monitoring.avgLatencyMs` | `number` | No | Average prediction latency |
| `monitoring.errorRate` | `number` | No | Error rate |
| `monitoring.lastPredictionAt` | `timestamp` | No | Last prediction timestamp |
| `monitoring.driftScore` | `number` | No | Data drift score |
| `createdAt` | `timestamp` | Yes | Creation timestamp |
| `updatedAt` | `timestamp` | Yes | Last update timestamp |

#### Example Document

```json
{
  "id": "model_readiness_v2",
  "name": "Readiness Predictor",
  "type": "readiness",
  "version": "2.3.1",
  "status": "production",
  "description": "Predicts user's physical and mental readiness for training based on sleep, HRV, activity, and stress data",
  "architecture": {
    "framework": "tensorflow",
    "type": "neural_network",
    "inputFeatures": [
      "sleep_duration",
      "sleep_quality",
      "hrv_avg",
      "resting_hr",
      "steps_7day_avg",
      "workout_intensity_3day",
      "stress_level",
      "age",
      "fitness_level"
    ],
    "outputFeatures": [
      "readiness_score",
      "confidence"
    ]
  },
  "training": {
    "datasetSize": 150000,
    "trainedAt": "2024-01-15T10:00:00Z",
    "trainingDuration": 7200,
    "hyperparameters": {
      "epochs": 100,
      "batchSize": 64,
      "learningRate": 0.001,
      "layers": [128, 64, 32],
      "dropout": 0.2
    }
  },
  "performance": {
    "accuracy": 0.87,
    "mae": 5.2,
    "rmse": 7.8,
    "r2": 0.82
  },
  "deployment": {
    "endpoint": "https://us-central1-ai-fitness-coach.cloudfunctions.net/predict-readiness",
    "region": "us-central1",
    "instances": 3,
    "deployedAt": "2024-01-20T14:00:00Z"
  },
  "monitoring": {
    "predictionCount": 2500000,
    "avgLatencyMs": 45,
    "errorRate": 0.001,
    "lastPredictionAt": "2024-02-01T08:30:00Z",
    "driftScore": 0.05
  },
  "createdAt": "2024-01-10T09:00:00Z",
  "updatedAt": "2024-02-01T00:00:00Z"
}
```

---

### feature_store/{featureSetId}

Collection storing precomputed features for efficient prediction.

#### Schema

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | `string` | Yes | Feature set identifier |
| `userId` | `string` | Yes | Reference to user |
| `featureType` | `string` | Yes | Feature set type (`daily`, `weekly`, `monthly`) |
| `date` | `string` | Yes | Date in YYYY-MM-DD format |
| `features` | `object` | Yes | Computed features |
| `features.sleep` | `object` | No | Sleep-related features |
| `features.activity` | `object` | No | Activity-related features |
| `features.heart` | `object` | No | Heart rate features |
| `features.workout` | `object` | No | Workout history features |
| `features.nutrition` | `object` | No | Nutrition features |
| `computedAt` | `timestamp` | Yes | When features were computed |
| `expiresAt` | `timestamp` | Yes | Feature expiration |

#### Example Document

```json
{
  "id": "features_user_xyz789_2024-02-01",
  "userId": "user_xyz789",
  "featureType": "daily",
  "date": "2024-02-01",
  "features": {
    "sleep": {
      "duration_last_night": 420,
      "quality_last_night": 82,
      "avg_duration_7day": 435,
      "avg_quality_7day": 78,
      "consistency_score": 0.85
    },
    "activity": {
      "steps_yesterday": 8500,
      "steps_7day_avg": 9200,
      "active_minutes_7day_avg": 45,
      "sedentary_hours_yesterday": 8
    },
    "heart": {
      "resting_hr": 58,
      "hrv_avg_7day": 48,
      "hrv_trend": 0.05,
      "max_hr_last_workout": 165
    },
    "workout": {
      "sessions_7day": 4,
      "total_volume_7day": 15000,
      "avg_intensity_7day": 0.72,
      "days_since_rest": 2
    },
    "nutrition": {
      "avg_calories_7day": 2200,
      "avg_protein_7day": 140,
      "hydration_avg_7day": 2800
    }
  },
  "computedAt": "2024-02-01T04:00:00Z",
  "expiresAt": "2024-02-02T04:00:00Z"
}
```

---

## Indexes

### Composite Indexes

| Collection | Fields | Order | Purpose |
|------------|--------|-------|---------|
| `predictions/{userId}/daily` | `date`, `generatedAt` | DESC, DESC | Recent predictions |
| `model_metadata` | `type`, `status`, `version` | ASC, ASC, DESC | Find active models by type |
| `model_metadata` | `status`, `updatedAt` | ASC, DESC | Recently updated models |
| `feature_store` | `userId`, `featureType`, `date` | ASC, ASC, DESC | User features lookup |

### Single Field Indexes

| Collection | Field | Purpose |
|------------|-------|---------|
| `predictions/{userId}/daily` | `date` | Date-based queries |
| `predictions/{userId}/daily` | `expiresAt` | Cleanup expired predictions |
| `model_metadata` | `type` | Filter by model type |
| `model_metadata` | `status` | Filter by status |
| `feature_store` | `userId` | User feature lookups |
| `feature_store` | `expiresAt` | Feature cleanup |

---

## Access Control Summary

> **Note**: Access control is handled at the application level via Firebase Auth JWT verification + FastAPI middleware. There are no Firestore security rules — PostgreSQL row-level access is enforced by the service layer.

- **predictions**: Users can read their own predictions. Only service accounts can write predictions.
- **model_metadata**: Any authenticated user can read. Only ML engineers/admins can write.
- **feature_store**: Users can read their own features. Only service accounts can write features.

---

## Data Validation Rules

### Predictions
- `readiness.score` must be between 0 and 100
- `readiness.confidence` must be between 0 and 1
- `workout.recommendedDuration` must be between 10 and 180
- `nutrition.targetCalories` must be between 1000 and 6000
- `recovery.sleepRecommendation` must be between 4 and 12
- `date` must be in YYYY-MM-DD format

### Model Metadata
- `version` must follow semantic versioning (X.Y.Z)
- `status` must be one of: `development`, `staging`, `production`, `deprecated`
- `performance` metrics must be between 0 and 1 (for accuracy-based metrics)
- `monitoring.errorRate` must be between 0 and 1

### Feature Store
- Feature values must be numeric or null
- `date` must be in YYYY-MM-DD format
- `featureType` must be one of: `daily`, `weekly`, `monthly`

---

## Data Retention

| Collection | Retention Period | Notes |
|------------|------------------|-------|
| `predictions/*/daily` | 90 days | Rolling daily predictions |
| `model_metadata` | Indefinite | All versions kept for audit |
| `feature_store` | 7 days | Short-term feature cache |

---

## Prediction Pipeline

```
┌─────────────────┐
│ Feature Compute │ ──► Aggregate data from Health/Coaching services
│    (4 AM UTC)   │
└─────────────────┘
         │
         ▼
┌─────────────────┐
│  Feature Store  │ ──► Store computed features
└─────────────────┘
         │
         ▼
┌─────────────────┐
│ Model Inference │ ──► Run predictions using active models
│    (5 AM UTC)   │
└─────────────────┘
         │
         ▼
┌─────────────────┐
│Store Predictions│ ──► Save to predictions collection
└─────────────────┘
         │
         ▼
┌─────────────────┐
│  Notify Users   │ ──► Send daily insights notification
└─────────────────┘
```

---

## Related Services

- **Health Service**: Provides health metrics for feature computation
- **Coaching Service**: Provides workout/nutrition data for features
- **User Service**: Provides user profile for personalization
- **Chat Service**: Consumes predictions for proactive coaching
- **Admin Service**: Manages model deployments and monitoring
