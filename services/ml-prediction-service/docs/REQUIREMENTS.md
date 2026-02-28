# ML Prediction Service Requirements

## Feature Specifications

### F-020: Fatigue Prediction

**Description**: Predict user fatigue levels 24-48 hours in advance to enable proactive training adjustments.

**Prediction Algorithm**:
- Gradient Boosting Regressor with hyperparameter tuning
- Rolling window of 7-14 days for feature calculation
- Exponential weighted moving averages for trend detection

**Input Data Requirements**:
| Data Source | Metric | Required | Frequency |
|-------------|--------|----------|-----------|
| Training | Session RPE | Yes | Per workout |
| Training | Duration (minutes) | Yes | Per workout |
| Training | TRIMP score | Yes | Per workout |
| Sleep | Duration (hours) | Yes | Daily |
| Sleep | Quality score | Yes | Daily |
| HRV | Morning rMSSD | Recommended | Daily |
| Subjective | Perceived fatigue (1-10) | Recommended | Daily |

**Output Schema**:
```json
{
  "fatigue_score": 65,
  "confidence_interval": [58, 72],
  "trend": "increasing",
  "prediction_window_hours": 48,
  "contributing_factors": [
    {"factor": "high_training_load", "impact": 0.35},
    {"factor": "poor_sleep", "impact": 0.28}
  ]
}
```

**Performance Metrics**:
- MAE (Mean Absolute Error): < 8 points
- RMSE: < 12 points
- R-squared: > 0.75
- Prediction accuracy (within 10 points): > 80%

---

### F-021: Injury Risk Assessment

**Description**: Calculate injury risk scores based on training patterns, biomechanical data, and historical injury data.

**Prediction Algorithm**:
- Random Forest Classifier with class balancing
- Acute:Chronic Workload Ratio (ACWR) calculation
- Training monotony and strain metrics

**Input Data Requirements**:
| Data Source | Metric | Required | Frequency |
|-------------|--------|----------|-----------|
| Training | Weekly load (7-day) | Yes | Weekly |
| Training | Monthly load (28-day) | Yes | Weekly |
| Training | Load variability | Yes | Weekly |
| History | Previous injuries | Yes | Static |
| Fatigue | Current fatigue score | Recommended | Daily |
| Biomechanical | Movement asymmetries | Optional | Weekly |

**ACWR Calculation**:
```
ACWR = Acute Load (7-day) / Chronic Load (28-day rolling average)
Optimal range: 0.8 - 1.3
High risk: > 1.5 or < 0.8
```

**Output Schema**:
```json
{
  "risk_level": "medium",
  "risk_score": 0.62,
  "probability_scores": {
    "low": 0.25,
    "medium": 0.62,
    "high": 0.13
  },
  "acwr": 1.42,
  "risk_factors": [
    {"factor": "rapid_load_increase", "severity": "high"},
    {"factor": "previous_hamstring_injury", "severity": "medium"}
  ],
  "recommendations": [
    "Reduce training intensity by 20% this week",
    "Focus on hamstring flexibility and strengthening"
  ]
}
```

**Performance Metrics**:
- AUC-ROC: > 0.82
- Precision (high-risk class): > 0.70
- Recall (high-risk class): > 0.75
- F1-Score: > 0.72

---

### F-022: Overtraining Detection

**Description**: Detect early signs of overtraining syndrome through multi-metric analysis.

**Prediction Algorithm**:
- Isolation Forest for anomaly detection
- CUSUM (Cumulative Sum) for trend monitoring
- Multi-variate analysis of physiological markers

**Input Data Requirements**:
| Data Source | Metric | Required | Frequency |
|-------------|--------|----------|-----------|
| HRV | Morning rMSSD | Yes | Daily |
| HRV | HRV trend (7-day) | Yes | Daily |
| Training | Training monotony | Yes | Weekly |
| Training | Training strain | Yes | Weekly |
| Sleep | Sleep efficiency | Yes | Daily |
| Subjective | Mood score | Recommended | Daily |
| Performance | Performance trend | Recommended | Weekly |

**Overtraining Indicators**:
- HRV consistently below baseline (> 2 SD for 5+ days)
- Training monotony > 2.0
- Training strain > 6000 AU
- Sleep efficiency declining trend
- Persistent elevated resting heart rate

**Output Schema**:
```json
{
  "overtraining_risk": "elevated",
  "confidence": 0.78,
  "indicators": {
    "hrv_suppression": true,
    "elevated_monotony": true,
    "sleep_disruption": false,
    "performance_decline": true
  },
  "days_at_risk": 4,
  "recommendation": "Consider a deload week with 40-50% reduced volume"
}
```

**Performance Metrics**:
- Sensitivity: > 0.85
- Specificity: > 0.80
- False positive rate: < 0.15
- Early detection rate (before symptoms): > 70%

---

### F-023: Recovery Time Estimation

**Description**: Estimate optimal recovery time based on workout characteristics and individual recovery patterns.

**Prediction Algorithm**:
- Survival Analysis (Cox Proportional Hazards)
- Personalized recovery curves
- Muscle group-specific recovery modeling

**Input Data Requirements**:
| Data Source | Metric | Required | Frequency |
|-------------|--------|----------|-----------|
| Workout | Type (strength/cardio/HIIT) | Yes | Per workout |
| Workout | Intensity (% max HR or RPE) | Yes | Per workout |
| Workout | Duration | Yes | Per workout |
| Workout | Muscle groups targeted | Yes | Per workout |
| User | Age, fitness level | Yes | Static |
| Recovery | Historical recovery times | Recommended | Historical |
| Sleep | Post-workout sleep quality | Recommended | Daily |

**Recovery Time Factors**:
```
Base Recovery = f(workout_type, intensity, duration)
Modifiers:
  - Age factor: +5% per decade over 30
  - Fitness level: -10% for advanced athletes
  - Sleep quality: +/- 15% based on quality score
  - Nutrition: +/- 10% based on protein intake
```

**Output Schema**:
```json
{
  "estimated_recovery_hours": 36,
  "confidence_interval": [28, 44],
  "muscle_group_recovery": {
    "quadriceps": {"hours": 48, "status": "recovering"},
    "hamstrings": {"hours": 36, "status": "recovering"},
    "core": {"hours": 24, "status": "recovered"}
  },
  "ready_for_training": "2024-01-16T08:00:00Z",
  "factors_affecting_recovery": [
    {"factor": "high_intensity_session", "impact": "+8 hours"},
    {"factor": "good_sleep_quality", "impact": "-4 hours"}
  ]
}
```

**Performance Metrics**:
- MAE: < 4 hours
- Prediction accuracy (within 6 hours): > 75%
- Concordance index: > 0.72

---

### F-024: Daily Readiness Score

**Description**: Generate a comprehensive daily readiness score (1-100) indicating optimal training capacity.

**Prediction Algorithm**:
- Ensemble model (XGBoost + Neural Network)
- Weighted component scoring
- Personalized baseline calibration

**Input Data Requirements**:
| Data Source | Metric | Weight | Required |
|-------------|--------|--------|----------|
| HRV | Morning HRV vs baseline | 25% | Yes |
| Sleep | Sleep score | 25% | Yes |
| Recovery | Recovery status | 20% | Yes |
| Training | Previous day load | 15% | Yes |
| Subjective | Wellness questionnaire | 15% | Recommended |

**Readiness Score Calculation**:
```
Readiness = Σ(component_score × weight) × personalization_factor

Score Interpretation:
  90-100: Peak readiness - High intensity training recommended
  75-89:  Good readiness - Normal training recommended
  60-74:  Moderate readiness - Reduced intensity recommended
  40-59:  Low readiness - Light activity only
  1-39:   Rest day recommended
```

**Output Schema**:
```json
{
  "readiness_score": 78,
  "category": "good",
  "components": {
    "hrv_component": {"score": 82, "weight": 0.25},
    "sleep_component": {"score": 75, "weight": 0.25},
    "recovery_component": {"score": 80, "weight": 0.20},
    "training_load_component": {"score": 72, "weight": 0.15},
    "subjective_component": {"score": 78, "weight": 0.15}
  },
  "trend": "stable",
  "recommendation": "Good day for moderate-intensity training",
  "suggested_intensity": "moderate",
  "suggested_duration_minutes": 60
}
```

**Performance Metrics**:
- Correlation with actual performance: > 0.70
- User satisfaction rating: > 4.2/5
- Prediction stability (day-to-day variance): < 15 points

---

### F-025: Health Anomaly Detection

**Description**: Identify unusual patterns in health metrics that may indicate health issues, illness, or equipment malfunction.

**Prediction Algorithm**:
- Isolation Forest for point anomalies
- LSTM Autoencoder for temporal anomalies
- Statistical process control for trend anomalies

**Input Data Requirements**:
| Data Source | Metric | Monitored For |
|-------------|--------|---------------|
| Heart Rate | Resting HR | Elevated baseline |
| Heart Rate | HR variability | Sudden changes |
| HRV | Daily HRV | Suppression patterns |
| Sleep | Sleep patterns | Disruption |
| Activity | Daily steps | Unusual drops |
| Training | Performance metrics | Unexpected decline |

**Anomaly Types**:
1. **Point Anomaly**: Single unusual data point
2. **Contextual Anomaly**: Normal value in unusual context
3. **Collective Anomaly**: Sequence of values forming unusual pattern

**Output Schema**:
```json
{
  "anomalies_detected": true,
  "anomaly_count": 2,
  "anomalies": [
    {
      "id": "anom_001",
      "type": "contextual",
      "metric": "resting_heart_rate",
      "severity": "medium",
      "detected_value": 72,
      "expected_range": [58, 65],
      "confidence": 0.87,
      "possible_causes": [
        "Dehydration",
        "Early illness",
        "Accumulated fatigue"
      ],
      "recommended_action": "Monitor for 24-48 hours, ensure hydration"
    },
    {
      "id": "anom_002",
      "type": "collective",
      "metric": "hrv_trend",
      "severity": "low",
      "pattern": "declining_5_days",
      "confidence": 0.72,
      "possible_causes": [
        "Increasing training load",
        "Poor sleep quality"
      ],
      "recommended_action": "Consider reducing training intensity"
    }
  ],
  "overall_health_status": "attention_needed"
}
```

**Performance Metrics**:
- True positive rate: > 0.85
- False positive rate: < 0.10
- Detection latency: < 24 hours
- Anomaly classification accuracy: > 0.80

---

## Data Integration Requirements

### Required Service Connections

| Service | Purpose | Data Frequency |
|---------|---------|----------------|
| Health Data Service | HRV, heart rate, sleep data | Real-time |
| Workout Service | Training load, workout history | Per workout |
| User Profile Service | User baselines, preferences | On-demand |

### Data Freshness Requirements

| Prediction Type | Max Data Age | Refresh Interval |
|-----------------|--------------|------------------|
| Fatigue Prediction | 4 hours | 6 hours |
| Injury Risk | 24 hours | Daily |
| Readiness Score | 2 hours | 4 hours |
| Recovery Estimation | Real-time | Per workout |
| Anomaly Detection | 1 hour | Continuous |

---

## Model Training Requirements

### Training Data Volume

| Model | Minimum Samples | Recommended Samples |
|-------|-----------------|---------------------|
| Fatigue Prediction | 30 days | 90 days |
| Injury Risk | 90 days | 180 days |
| Readiness Score | 14 days | 60 days |
| Recovery Estimation | 20 workouts | 50 workouts |
| Anomaly Detection | 30 days | 90 days |

### Model Retraining Schedule

- **Fatigue Model**: Weekly incremental, monthly full retrain
- **Injury Risk Model**: Monthly full retrain
- **Readiness Model**: Weekly incremental, bi-weekly full retrain
- **Recovery Model**: Bi-weekly incremental
- **Anomaly Model**: Daily baseline update, weekly model update

---

## Non-Functional Requirements

### Performance

- Prediction latency: < 200ms (p95)
- Throughput: 100 predictions/second
- Model loading time: < 5 seconds

### Reliability

- Service availability: 99.9%
- Prediction accuracy degradation alert: < 5%
- Graceful degradation on data unavailability

### Scalability

- Horizontal scaling support
- Model versioning and A/B testing
- Feature store integration ready
