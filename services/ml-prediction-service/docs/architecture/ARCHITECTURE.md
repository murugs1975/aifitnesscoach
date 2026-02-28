# ML Prediction Service Architecture

## Overview

The ML Prediction Service provides machine learning-powered predictions and assessments for the AI Fitness Coach platform. It analyzes health and fitness data to generate actionable insights including fatigue predictions, injury risk assessments, and personalized workout recommendations.

### Key Responsibilities
- Fatigue level prediction based on health metrics
- Injury risk assessment and prevention alerts
- Workout readiness scoring
- Personalized workout recommendations
- Feature engineering from raw health data
- Model serving and inference

## Component Diagram

```
+-------------------------------------------------------------------------+
|                        ML Prediction Service                             |
+-------------------------------------------------------------------------+
|                                                                          |
|  +---------------------------+    +--------------------------------+    |
|  |        API Layer          |    |         Middleware             |    |
|  +---------------------------+    +--------------------------------+    |
|  | - /predictions/*          |    | - Auth Middleware              |    |
|  | - /risk-assessment/*      |    | - Request Validation           |    |
|  | - /recommendations/*      |    | - Rate Limiting                |    |
|  | - /readiness/*            |    | - Model Version Header         |    |
|  +-----------+---------------+    +--------------------------------+    |
|              |                                                           |
|              v                                                           |
|  +---------------------------------------------------------------------+|
|  |                        Service Layer                                 ||
|  +---------------------------------------------------------------------+|
|  | +--------------------+ +--------------------+ +-------------------+ ||
|  | | PredictionService  | | RiskAssessmentSvc  | | RecommendationSvc | ||
|  | +--------------------+ +--------------------+ +-------------------+ ||
|  | | - predictFatigue() | | - assessInjuryRisk | | - getWorkout()    | ||
|  | | - predictRecovery()| | - getRiskFactors() | | - getExercises()  | ||
|  | | - predictReadiness | | - getPreventionTip | | - personalize()   | ||
|  | +--------------------+ +--------------------+ +-------------------+ ||
|  |                                                                      ||
|  | +--------------------+ +--------------------+                        ||
|  | | ReadinessService   | | InsightService     |                        ||
|  | +--------------------+ +--------------------+                        ||
|  | | - calculateScore() | | - generateInsights |                        ||
|  | | - getFactors()     | | - explainPrediction|                        ||
|  | | - getTrend()       | | - getConfidence()  |                        ||
|  | +--------------------+ +--------------------+                        ||
|  +---------------------------+------------------------------------------+|
|                              |                                           |
|                              v                                           |
|  +---------------------------------------------------------------------+|
|  |                   Feature Engineering Layer                          ||
|  +---------------------------------------------------------------------+|
|  | +--------------------+ +--------------------+ +-------------------+ ||
|  | | HealthFeatures     | | ActivityFeatures   | | SleepFeatures     | ||
|  | +--------------------+ +--------------------+ +-------------------+ ||
|  | | - hrvMetrics()     | | - trainingLoad()   | | - sleepQuality()  | ||
|  | | - restingHR()      | | - volumeMetrics()  | | - sleepDebt()     | ||
|  | | - hrVariability()  | | - intensityDist()  | | - circadianPhase()| ||
|  | +--------------------+ +--------------------+ +-------------------+ ||
|  |                                                                      ||
|  | +--------------------+ +--------------------+                        ||
|  | | HistoricalFeatures | | ContextualFeatures |                        ||
|  | +--------------------+ +--------------------+                        ||
|  | | - rollingAverages()| | - timeOfDay()      |                        ||
|  | | - trendAnalysis()  | | - dayOfWeek()      |                        ||
|  | | - anomalyDetect()  | | - seasonality()    |                        ||
|  | +--------------------+ +--------------------+                        ||
|  +---------------------------+------------------------------------------+|
|                              |                                           |
|                              v                                           |
|  +---------------------------------------------------------------------+|
|  |                     Model Serving Layer                              ||
|  +---------------------------------------------------------------------+|
|  | +---------------------+ +---------------------+ +-----------------+ ||
|  | | ModelRegistry       | | InferenceEngine     | | ModelLoader     | ||
|  | +---------------------+ +---------------------+ +-----------------+ ||
|  | | - getModel()        | | - predict()         | | - loadFromGCS() | ||
|  | | - listVersions()    | | - batchPredict()    | | - warmUp()      | ||
|  | | - getMetadata()     | | - getLatency()      | | - validate()    | ||
|  | +---------------------+ +---------------------+ +-----------------+ ||
|  +---------------------------+------------------------------------------+|
|                              |                                           |
+-------------------------------------------------------------------------+
                               |
                               v
+-------------------------------------------------------------------------+
|                       External Services                                  |
+-------------------------------------------------------------------------+
|  +---------------------------+    +---------------------------+         |
|  | Vertex AI                 |    | PostgreSQL                |         |
|  +---------------------------+    +---------------------------+         |
|  | - Model Registry          |    | - predictions             |         |
|  | - Online Prediction       |    | - risk_assessments        |         |
|  | - Batch Prediction        |    | - recommendations         |         |
|  | - Feature Store           |    | - model_metadata          |         |
|  +---------------------------+    +---------------------------+         |
|                                                                          |
|  +---------------------------+    +---------------------------+         |
|  | Health Service            |    | Cloud Storage             |         |
|  +---------------------------+    +---------------------------+         |
|  | - Health metrics source   |    | - Model artifacts         |         |
|  | - Historical data         |    | - Training data           |         |
|  +---------------------------+    +---------------------------+         |
+-------------------------------------------------------------------------+
```

## Key Components

### API Layer
RESTful endpoints for ML predictions and recommendations:

| Endpoint Group | Description |
|----------------|-------------|
| `/predictions/*` | Fatigue, recovery, and general predictions |
| `/risk-assessment/*` | Injury risk and health risk evaluations |
| `/recommendations/*` | Personalized workout and exercise suggestions |
| `/readiness/*` | Workout readiness scores and factors |

### Service Layer
Core prediction and recommendation logic:

- **PredictionService**: Core prediction operations
- **RiskAssessmentService**: Injury and health risk analysis
- **RecommendationService**: Workout and exercise recommendations
- **ReadinessService**: Daily readiness scoring
- **InsightService**: Prediction explanations and insights

### Feature Engineering Layer
Transforms raw data into ML features:

- **HealthFeatures**: HRV, heart rate variability metrics
- **ActivityFeatures**: Training load, volume calculations
- **SleepFeatures**: Sleep quality and debt metrics
- **HistoricalFeatures**: Trend analysis and rolling statistics
- **ContextualFeatures**: Time and calendar-based features

### Model Serving Layer
Manages model lifecycle and inference:

- **ModelRegistry**: Model version management
- **InferenceEngine**: Prediction execution
- **ModelLoader**: Model artifact loading and caching

## ML Models

### Fatigue Prediction Model
```
+------------------+     +------------------+     +------------------+
| Input Features   | --> | Fatigue Model    | --> | Output           |
+------------------+     +------------------+     +------------------+
| - HRV metrics    |     | XGBoost          |     | - fatigue_score  |
| - Sleep quality  |     | Ensemble         |     |   (0-100)        |
| - Training load  |     |                  |     | - confidence     |
| - Recovery time  |     | Features: 45     |     | - factors[]      |
| - Stress markers |     | Trees: 200       |     |                  |
+------------------+     +------------------+     +------------------+
```

**Model Details:**
| Attribute | Value |
|-----------|-------|
| Algorithm | XGBoost Regressor |
| Features | 45 engineered features |
| Target | Fatigue score (0-100) |
| Training Data | 500K+ samples |
| Update Frequency | Weekly retraining |
| Accuracy (MAE) | 5.2 points |

### Injury Risk Model
```
+------------------+     +------------------+     +------------------+
| Input Features   | --> | Risk Model       | --> | Output           |
+------------------+     +------------------+     +------------------+
| - Training volume|     | Neural Network   |     | - risk_level     |
| - Load increase  |     | (MLP)            |     |   (low/med/high) |
| - Muscle fatigue |     |                  |     | - risk_score     |
| - Previous injury|     | Layers: 4        |     |   (0-1)          |
| - Age/fitness    |     | Units: 128-64-32 |     | - risk_factors[] |
+------------------+     +------------------+     +------------------+
```

**Model Details:**
| Attribute | Value |
|-----------|-------|
| Algorithm | Multi-layer Perceptron |
| Features | 32 engineered features |
| Target | Risk probability (0-1) |
| Classes | Low (<0.3), Medium (0.3-0.7), High (>0.7) |
| Precision | 0.89 (High risk class) |
| Recall | 0.82 (High risk class) |

### Workout Recommendation Model
```
+------------------+     +------------------+     +------------------+
| Input Features   | --> | Recommendation   | --> | Output           |
+------------------+     | Model            |     +------------------+
| - User profile   |     +------------------+     | - workout_type   |
| - Fitness goals  |     | Collaborative    |     | - intensity      |
| - Current state  |     | Filtering +      |     | - duration       |
| - Preferences    |     | Content-based    |     | - exercises[]    |
| - History        |     | Hybrid           |     | - alternatives[] |
+------------------+     +------------------+     +------------------+
```

**Model Details:**
| Attribute | Value |
|-----------|-------|
| Algorithm | Hybrid Recommender |
| User Features | 28 features |
| Item Features | 15 exercise attributes |
| Personalization | User embedding (dim=64) |
| Diversity | MMR-based re-ranking |

## Feature Engineering from Health Data

### Feature Categories

#### Cardiovascular Features
```python
cardiovascular_features = {
    "resting_hr_7d_avg": rolling_mean(resting_hr, 7),
    "resting_hr_trend": linear_trend(resting_hr, 14),
    "hrv_rmssd_current": current_hrv_rmssd,
    "hrv_rmssd_baseline": baseline_hrv_rmssd,
    "hrv_deviation": (current - baseline) / baseline,
    "hr_recovery_1min": hr_at_peak - hr_at_1min,
    "hr_zones_distribution": calculate_zone_distribution(hr_data),
}
```

#### Training Load Features
```python
training_load_features = {
    "acute_load_7d": sum(training_impulse, 7),
    "chronic_load_28d": rolling_mean(daily_load, 28),
    "acwr": acute_load_7d / chronic_load_28d,  # Acute:Chronic Workload Ratio
    "load_spike": acute_load_7d / previous_week_load,
    "monotony": mean(daily_load) / std(daily_load),
    "strain": acute_load_7d * monotony,
    "weekly_volume_trend": calculate_trend(weekly_volumes, 4),
}
```

#### Sleep Features
```python
sleep_features = {
    "sleep_duration_7d_avg": rolling_mean(sleep_duration, 7),
    "sleep_efficiency": time_asleep / time_in_bed,
    "deep_sleep_ratio": deep_sleep / total_sleep,
    "rem_sleep_ratio": rem_sleep / total_sleep,
    "sleep_debt": optimal_sleep - actual_sleep_7d,
    "sleep_consistency": std(bedtime_7d),
    "sleep_quality_score": weighted_sleep_metrics(),
}
```

#### Recovery Features
```python
recovery_features = {
    "days_since_last_workout": calculate_rest_days(),
    "recovery_score": composite_recovery_metric(),
    "muscle_group_recovery": per_muscle_group_status(),
    "subjective_recovery": user_reported_recovery,
    "recovery_trend": recovery_score_trend(7),
}
```

### Feature Pipeline
```
+-------------+     +-------------+     +-------------+     +-------------+
| Raw Health  | --> | Cleaning    | --> | Transform   | --> | Feature     |
| Data        |     | & Impute    |     | & Normalize |     | Vector      |
+-------------+     +-------------+     +-------------+     +-------------+
                          |                   |                   |
                    +-----v-----+       +-----v-----+       +-----v-----+
                    | Handle    |       | Scaling   |       | Combine   |
                    | Missing   |       | (StandardS|       | All       |
                    | Values    |       | caler)    |       | Features  |
                    +-----------+       +-----------+       +-----------+
```

## Model Serving Architecture

### Serving Flow
```
+--------+     +--------------+     +---------------+     +-------------+
| Client | --> | ML Service   | --> | Feature Eng   | --> | Model Serve |
+--------+     +--------------+     +---------------+     +-------------+
    |               |                      |                    |
    | 1. Request    |                      |                    |
    |   Prediction  |                      |                    |
    |-------------->|                      |                    |
    |               | 2. Fetch Health Data |                    |
    |               |    (from cache/DB)   |                    |
    |               |---------------------->                    |
    |               |                      |                    |
    |               | 3. Health Data       |                    |
    |               |<---------------------|                    |
    |               |                      |                    |
    |               | 4. Extract Features  |                    |
    |               |--------------------->|                    |
    |               |                      |                    |
    |               | 5. Feature Vector    |                    |
    |               |<---------------------|                    |
    |               |                      |                    |
    |               | 6. Run Inference     |                    |
    |               |------------------------------------------>|
    |               |                      |                    |
    |               | 7. Prediction        |                    |
    |               |<------------------------------------------|
    |               |                      |                    |
    | 8. Response   |                      |                    |
    |   + Insights  |                      |                    |
    |<--------------|                      |                    |
```

### Model Registry
```
+------------------+     +------------------+     +------------------+
| Model Artifact   | --> | Model Registry   | --> | Serving Endpoint |
+------------------+     +------------------+     +------------------+
| - model.joblib   |     | - Version mgmt   |     | - Load balancing |
| - config.yaml    |     | - A/B testing    |     | - Auto-scaling   |
| - features.json  |     | - Rollback       |     | - Monitoring     |
+------------------+     +------------------+     +------------------+
```

### Caching Strategy
| Cache Level | TTL | Data |
|-------------|-----|------|
| Feature Cache | 5 min | Computed features |
| Prediction Cache | 15 min | Recent predictions |
| Model Cache | Until new version | Loaded model artifacts |

## Vertex AI Integration

### Model Deployment
```
+------------------+     +------------------+     +------------------+
| Training         | --> | Model Registry   | --> | Online Endpoint  |
| Pipeline         |     | (Vertex AI)      |     |                  |
+------------------+     +------------------+     +------------------+
| - Data prep      |     | - Versioning     |     | - Auto-scaling   |
| - Training       |     | - Metadata       |     | - Low latency    |
| - Evaluation     |     | - Lineage        |     | - Monitoring     |
| - Validation     |     |                  |     |                  |
+------------------+     +------------------+     +------------------+
```

### Vertex AI Components Used
| Component | Purpose |
|-----------|---------|
| Vertex AI Workbench | Model development and experimentation |
| Vertex AI Training | Custom model training jobs |
| Vertex AI Model Registry | Model versioning and management |
| Vertex AI Endpoints | Online prediction serving |
| Vertex AI Feature Store | Feature storage and serving |
| Vertex AI Pipelines | ML pipeline orchestration |
| Vertex AI Monitoring | Model performance tracking |

### Online Prediction Flow
```python
# Example Vertex AI integration
from google.cloud import aiplatform

endpoint = aiplatform.Endpoint(endpoint_name)
prediction = endpoint.predict(
    instances=[feature_vector],
    parameters={
        "confidence_threshold": 0.8,
        "explain": True
    }
)
```

## Data Model

### PostgreSQL Tables

#### `predictions` Collection
```
predictions/{predictionId}
{
  "id": string,
  "userId": string,
  "type": "fatigue" | "recovery" | "readiness",
  "modelVersion": string,
  "input": {
    "featureVector": number[],
    "featureNames": string[],
    "dataTimestamp": timestamp
  },
  "output": {
    "score": number,
    "confidence": number,
    "category": string,
    "factors": [
      {
        "name": string,
        "impact": number,
        "direction": "positive" | "negative"
      }
    ]
  },
  "explanation": {
    "summary": string,
    "topFactors": string[],
    "recommendations": string[]
  },
  "createdAt": timestamp,
  "expiresAt": timestamp
}
```

#### `risk_assessments` Collection
```
risk_assessments/{assessmentId}
{
  "id": string,
  "userId": string,
  "assessmentType": "injury" | "overtraining" | "burnout",
  "modelVersion": string,
  "riskLevel": "low" | "medium" | "high" | "critical",
  "riskScore": number,
  "riskFactors": [
    {
      "factor": string,
      "contribution": number,
      "currentValue": number,
      "thresholdValue": number,
      "recommendation": string
    }
  ],
  "bodyRegions": [
    {
      "region": string,
      "riskLevel": string,
      "factors": string[]
    }
  ],
  "preventionTips": string[],
  "validUntil": timestamp,
  "createdAt": timestamp
}
```

#### `recommendations` Collection
```
recommendations/{recommendationId}
{
  "id": string,
  "userId": string,
  "type": "workout" | "exercise" | "recovery",
  "modelVersion": string,
  "recommendation": {
    "workoutType": string,
    "intensity": "low" | "moderate" | "high",
    "duration": number,
    "targetHeartRateZone": string,
    "exercises": [
      {
        "exerciseId": string,
        "name": string,
        "sets": number,
        "reps": string,
        "restSeconds": number,
        "alternatives": string[]
      }
    ]
  },
  "reasoning": {
    "basedOn": string[],
    "userFactors": object,
    "confidence": number
  },
  "feedback": {
    "completed": boolean,
    "rating": number,
    "difficulty": string,
    "notes": string
  },
  "createdAt": timestamp,
  "scheduledFor": timestamp
}
```

#### `model_metadata` Collection
```
model_metadata/{modelId}
{
  "modelId": string,
  "modelName": string,
  "version": string,
  "type": "fatigue" | "injury_risk" | "recommendation",
  "status": "active" | "deprecated" | "testing",
  "metrics": {
    "accuracy": number,
    "precision": number,
    "recall": number,
    "f1Score": number,
    "mae": number,
    "rmse": number
  },
  "features": {
    "count": number,
    "names": string[],
    "importance": object
  },
  "training": {
    "datasetSize": number,
    "trainedAt": timestamp,
    "trainingDuration": number,
    "hyperparameters": object
  },
  "deployment": {
    "endpoint": string,
    "instances": number,
    "machineType": string,
    "deployedAt": timestamp
  },
  "createdAt": timestamp,
  "updatedAt": timestamp
}
```

## External Integrations

| Integration | Purpose | Protocol |
|-------------|---------|----------|
| Vertex AI | Model training and serving | gRPC/REST |
| PostgreSQL | Prediction storage | asyncpg |
| Health Service | Health data source | gRPC |
| Cloud Storage | Model artifacts | REST |
| Pub/Sub | Event publishing | gRPC |

## Error Handling

### Error Categories
| Code | Category | Description |
|------|----------|-------------|
| `INSUFFICIENT_DATA` | Data | Not enough data for prediction |
| `FEATURE_EXTRACTION_FAILED` | Processing | Feature engineering error |
| `MODEL_NOT_FOUND` | Model | Requested model not available |
| `INFERENCE_FAILED` | Model | Model inference error |
| `LOW_CONFIDENCE` | Quality | Prediction confidence too low |
| `MODEL_VERSION_MISMATCH` | Version | Incompatible model version |

### Fallback Strategies
| Scenario | Fallback |
|----------|----------|
| Insufficient recent data | Use historical baseline |
| Model inference timeout | Return cached prediction |
| Low confidence prediction | Add uncertainty warning |
| Model unavailable | Use backup model version |

### Error Response Format
```json
{
  "error": {
    "code": "INSUFFICIENT_DATA",
    "message": "Not enough health data for accurate prediction",
    "details": {
      "requiredDays": 7,
      "availableDays": 3,
      "missingMetrics": ["hrv", "sleep_stages"]
    },
    "suggestions": [
      "Sync your health device",
      "Wait for more data to accumulate"
    ]
  }
}
```

## Performance Considerations

### Latency Targets
| Operation | Target | P99 |
|-----------|--------|-----|
| Feature extraction | 50ms | 100ms |
| Model inference | 100ms | 200ms |
| Full prediction | 200ms | 400ms |
| Batch prediction | 2s/100 items | 5s/100 items |

### Optimization Techniques
- Feature caching to avoid recomputation
- Model warmup on service startup
- Batch prediction for multiple users
- Async prediction for non-blocking requests
- Model quantization for faster inference

## Security Considerations

### Data Privacy
- Health data processed in-memory only
- No raw health data stored in predictions
- Feature vectors anonymized
- Model explanations sanitized

### Model Security
- Model artifacts signed and verified
- Access control on model registry
- Audit logging for all predictions
- Rate limiting per user
