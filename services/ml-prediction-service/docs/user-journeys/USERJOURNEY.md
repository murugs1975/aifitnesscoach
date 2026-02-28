# ML Prediction Service - User Journeys

This document describes the key user journeys that interact with the ML Prediction Service.

## Table of Contents

1. [Checking Morning Readiness](#journey-1-checking-morning-readiness)
2. [Getting Injury Risk Warning](#journey-2-getting-injury-risk-warning)

---

## Journey 1: Checking Morning Readiness

### Overview

A user wakes up and wants to understand their body's readiness for training before planning their day's workout.

### Actors

- **Primary**: Athlete/User
- **System**: Mobile App, ML Prediction Service, Health Data Service

### Preconditions

- User has synced their wearable device (sleep data, HRV available)
- User has at least 7 days of historical data
- User is authenticated in the mobile app

### User Story

> As an athlete, I want to check my morning readiness score so that I can decide whether to do a hard training session or take it easy today.

### Journey Flow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        MORNING READINESS CHECK                               │
└─────────────────────────────────────────────────────────────────────────────┘

  User                    Mobile App                ML Service              Health Service
   │                          │                          │                        │
   │  1. Opens app            │                          │                        │
   │  ─────────────────────>  │                          │                        │
   │                          │                          │                        │
   │                          │  2. Request latest       │                        │
   │                          │     health data          │                        │
   │                          │  ─────────────────────────────────────────────>   │
   │                          │                          │                        │
   │                          │  3. Returns HRV, sleep   │                        │
   │                          │     data                 │                        │
   │                          │  <─────────────────────────────────────────────   │
   │                          │                          │                        │
   │                          │  4. GET /predict/        │                        │
   │                          │     {user_id}/readiness  │                        │
   │                          │  ───────────────────────>│                        │
   │                          │                          │                        │
   │                          │                          │ 5. Fetch user baselines│
   │                          │                          │ ─────────────────────> │
   │                          │                          │ <───────────────────── │
   │                          │                          │                        │
   │                          │                          │ 6. Run ML model        │
   │                          │                          │ ┌─────────────────┐    │
   │                          │                          │ │ Calculate:      │    │
   │                          │                          │ │ - HRV component │    │
   │                          │                          │ │ - Sleep score   │    │
   │                          │                          │ │ - Recovery stat │    │
   │                          │                          │ │ - Load factor   │    │
   │                          │                          │ └─────────────────┘    │
   │                          │                          │                        │
   │                          │  7. Return ReadinessScore│                        │
   │                          │  <───────────────────────│                        │
   │                          │                          │                        │
   │  8. Display readiness    │                          │                        │
   │     dashboard            │                          │                        │
   │  <─────────────────────  │                          │                        │
   │                          │                          │                        │
   │  9. User views score     │                          │                        │
   │     and recommendations  │                          │                        │
   │                          │                          │                        │
```

### Detailed Steps

#### Step 1: User Opens App
- User opens the AI Fitness Coach mobile app
- App displays loading indicator while fetching data

#### Step 2-3: Health Data Sync
- App requests latest health data from Health Data Service
- Returns morning HRV reading, last night's sleep data, resting heart rate

#### Step 4: Request Readiness Prediction
```http
GET /predict/123e4567-e89b-12d3-a456-426614174000/readiness?include_components=true&include_suggestions=true
Authorization: Bearer <jwt_token>
```

#### Step 5-6: ML Model Processing
- Service fetches user's baseline metrics for personalization
- Ensemble model processes:
  - HRV vs personal baseline (25% weight)
  - Sleep score (25% weight)
  - Recovery status from previous workout (20% weight)
  - Training load trends (15% weight)
  - Historical patterns (15% weight)

#### Step 7: Response
```json
{
  "user_id": "123e4567-e89b-12d3-a456-426614174000",
  "readiness": {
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
  },
  "timestamp": "2024-01-15T07:30:00Z"
}
```

#### Step 8-9: Display to User
- App displays visual readiness dashboard:
  - Large readiness score (78) with color indicator (green)
  - Component breakdown chart
  - Today's recommendation: "Good day for moderate-intensity training"
  - Suggested workout duration: 60 minutes

### User Interface Mockup

```
┌────────────────────────────────────────┐
│  Good Morning, Alex!                   │
│                                        │
│  ┌──────────────────────────────────┐  │
│  │     YOUR READINESS TODAY         │  │
│  │                                  │  │
│  │           ┌─────┐               │  │
│  │           │ 78  │               │  │
│  │           └─────┘               │  │
│  │            GOOD                  │  │
│  │                                  │  │
│  │   "Good day for moderate-       │  │
│  │    intensity training"          │  │
│  └──────────────────────────────────┘  │
│                                        │
│  Component Breakdown:                  │
│  ├─ HRV ████████░░ 82                 │
│  ├─ Sleep ███████░░░ 75               │
│  ├─ Recovery ████████░░ 80            │
│  ├─ Load ███████░░░ 72                │
│  └─ Wellness ████████░░ 78            │
│                                        │
│  [Start Suggested Workout (60 min)]   │
│                                        │
└────────────────────────────────────────┘
```

### Postconditions

- User has seen their readiness score
- User can make informed decision about training intensity
- Readiness data is logged for trend analysis

### Error Scenarios

| Scenario | Response | User Experience |
|----------|----------|-----------------|
| Missing HRV data | 422 Insufficient Data | "Sync your wearable to get your readiness score" |
| Service unavailable | 503 Service Error | "Unable to calculate readiness. Showing last known score." |
| New user (<7 days data) | 422 Insufficient Data | "Keep tracking! We need 7 days of data for personalized readiness scores." |

---

## Journey 2: Getting Injury Risk Warning

### Overview

During a period of increased training, the system detects elevated injury risk and proactively warns the user before a planned workout.

### Actors

- **Primary**: Athlete/User
- **System**: Mobile App, ML Prediction Service, Workout Service, Notification Service

### Preconditions

- User has consistent training history (30+ days)
- User has a workout scheduled or is about to start a workout
- Acute:Chronic Workload Ratio (ACWR) has exceeded safe thresholds

### User Story

> As an athlete, I want to be warned when my injury risk is elevated so that I can modify my training and prevent getting injured.

### Journey Flow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        INJURY RISK WARNING                                   │
└─────────────────────────────────────────────────────────────────────────────┘

  Background               ML Service              Notification            User
  Job (Daily)                  │                     Service                 │
       │                       │                        │                    │
       │  1. Trigger daily     │                        │                    │
       │     risk assessment   │                        │                    │
       │  ────────────────────>│                        │                    │
       │                       │                        │                    │
       │                       │  2. Calculate ACWR     │                    │
       │                       │  ┌─────────────────┐   │                    │
       │                       │  │ Acute (7d): 450 │   │                    │
       │                       │  │ Chronic: 300    │   │                    │
       │                       │  │ ACWR: 1.50     │   │                    │
       │                       │  │ Risk: HIGH      │   │                    │
       │                       │  └─────────────────┘   │                    │
       │                       │                        │                    │
       │                       │  3. Risk > threshold   │                    │
       │                       │     Send alert         │                    │
       │                       │  ─────────────────────>│                    │
       │                       │                        │                    │
       │                       │                        │  4. Push           │
       │                       │                        │  notification      │
       │                       │                        │  ───────────────>  │
       │                       │                        │                    │
       │                       │                        │  5. User taps      │
       │                       │                        │  notification      │
       │                       │                        │  <───────────────  │
       │                       │                        │                    │
       │                       │                        │                    │

  User                    Mobile App                ML Service
   │                          │                          │
   │  6. Opens injury         │                          │
   │     risk details         │                          │
   │  ─────────────────────>  │                          │
   │                          │                          │
   │                          │  7. GET /predict/        │
   │                          │     {user_id}/injury-risk│
   │                          │  ───────────────────────>│
   │                          │                          │
   │                          │  8. Full risk assessment │
   │                          │  <───────────────────────│
   │                          │                          │
   │  9. Display detailed     │                          │
   │     risk breakdown       │                          │
   │  <─────────────────────  │                          │
   │                          │                          │
   │  10. User reviews and    │                          │
   │      modifies workout    │                          │
   │                          │                          │
```

### Detailed Steps

#### Steps 1-2: Background Risk Calculation
- Daily background job triggers injury risk assessment for all active users
- ML model calculates:
  - 7-day acute load: 450 AU (arbitrary units)
  - 28-day chronic load average: 300 AU
  - ACWR = 450/300 = 1.50 (HIGH RISK: >1.5)

#### Step 3: Risk Threshold Exceeded
- ACWR of 1.50 exceeds high-risk threshold (1.3)
- System generates alert payload

#### Step 4: Push Notification
```json
{
  "title": "Injury Risk Alert",
  "body": "Your training load has increased rapidly. Tap to see recommendations.",
  "data": {
    "type": "injury_risk_alert",
    "risk_level": "high",
    "user_id": "123e4567-e89b-12d3-a456-426614174000"
  }
}
```

#### Step 5-6: User Engages with Alert
- User receives push notification
- User taps to open app and view details

#### Step 7: Request Full Risk Assessment
```http
GET /predict/123e4567-e89b-12d3-a456-426614174000/injury-risk?include_recommendations=true
Authorization: Bearer <jwt_token>
```

#### Step 8: Detailed Response
```json
{
  "user_id": "123e4567-e89b-12d3-a456-426614174000",
  "assessment": {
    "risk_level": "high",
    "risk_score": 0.78,
    "probability_scores": {
      "low": 0.12,
      "medium": 0.10,
      "high": 0.78
    },
    "acwr": 1.50,
    "risk_factors": [
      {
        "factor": "rapid_load_increase",
        "severity": "high"
      },
      {
        "factor": "insufficient_recovery",
        "severity": "medium"
      },
      {
        "factor": "consecutive_high_intensity_days",
        "severity": "medium"
      }
    ],
    "recommendations": [
      "Reduce training volume by 30% this week",
      "Replace tomorrow's HIIT session with low-intensity cardio",
      "Prioritize sleep (aim for 8+ hours)",
      "Consider active recovery: yoga or swimming",
      "Avoid introducing new exercises this week"
    ]
  },
  "timestamp": "2024-01-15T06:00:00Z"
}
```

#### Step 9-10: User Reviews and Acts
- App displays comprehensive injury risk dashboard
- User reviews risk factors and recommendations
- User modifies scheduled workout accordingly

### User Interface Mockup

```
┌────────────────────────────────────────┐
│  ⚠️ INJURY RISK ALERT                  │
│                                        │
│  ┌──────────────────────────────────┐  │
│  │     RISK LEVEL: HIGH             │  │
│  │                                  │  │
│  │     Risk Score: 78%              │  │
│  │     ████████████████░░░░        │  │
│  │                                  │  │
│  │     ACWR: 1.50                   │  │
│  │     (Safe range: 0.8 - 1.3)     │  │
│  └──────────────────────────────────┘  │
│                                        │
│  What's causing this?                  │
│  ┌──────────────────────────────────┐  │
│  │ ⚠️ Rapid load increase    HIGH   │  │
│  │ ⚡ Insufficient recovery  MEDIUM │  │
│  │ 🔥 3 consecutive hard days MEDIUM│  │
│  └──────────────────────────────────┘  │
│                                        │
│  Recommendations:                      │
│  ┌──────────────────────────────────┐  │
│  │ 1. Reduce volume by 30% this week│  │
│  │ 2. Swap HIIT for low-intensity   │  │
│  │ 3. Prioritize 8+ hours sleep     │  │
│  │ 4. Try yoga or swimming          │  │
│  └──────────────────────────────────┘  │
│                                        │
│  [Modify Today's Workout]             │
│  [View Training Load History]          │
│                                        │
└────────────────────────────────────────┘
```

### Postconditions

- User is aware of elevated injury risk
- User has actionable recommendations to reduce risk
- User can modify workout plan accordingly
- Alert is logged for risk tracking over time

### Risk Mitigation Actions

| User Action | Expected Outcome |
|-------------|------------------|
| Reduces training volume | ACWR decreases toward safe range |
| Adds rest day | Allows recovery, reduces acute load |
| Switches to low-intensity | Maintains activity while reducing stress |
| Follows sleep recommendation | Improves recovery capacity |

### Error Scenarios

| Scenario | Response | User Experience |
|----------|----------|-----------------|
| Insufficient training history | Risk not calculated | No alert sent; default recommendations shown |
| Missing recent workouts | Partial calculation | "Limited data. Last assessment from X days ago." |
| Service unavailable | Cached data used | "Showing last known risk assessment" |

---

## Journey Metrics

### Key Performance Indicators (KPIs)

| Metric | Target | Description |
|--------|--------|-------------|
| Readiness check adoption | 70% DAU | % of daily active users checking readiness |
| Alert engagement rate | 85% | % of injury alerts that are viewed |
| Recommendation follow-through | 60% | % of recommendations acted upon |
| Injury rate reduction | 30% | Reduction in reported injuries after using service |
| User satisfaction | 4.5/5 | Rating for prediction accuracy |

### Analytics Events

| Event | Trigger | Data Captured |
|-------|---------|---------------|
| `readiness_viewed` | User views readiness score | score, category, timestamp |
| `recommendation_seen` | User sees training recommendation | recommendation_type, readiness |
| `workout_modified` | User changes workout after alert | original_plan, modified_plan, risk_level |
| `alert_dismissed` | User dismisses injury alert | alert_type, time_to_dismiss |
| `feedback_submitted` | User rates prediction accuracy | prediction_type, rating, comment |
