# Coaching Service Data Model

This document describes the PostgreSQL tables and data structures used by the Coaching Service.

## Overview

The Coaching Service manages workout plans, exercise sessions, nutrition logging, and goal tracking. It provides the core fitness coaching functionality with personalized plans and progress tracking.

---

## PostgreSQL Tables

### workout_plans/{planId}

Table storing workout plan templates and user-assigned plans.

#### Schema

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | `string` | Yes | Unique plan identifier |
| `name` | `string` | Yes | Plan name |
| `description` | `string` | No | Plan description |
| `type` | `string` | Yes | Plan type (`template`, `custom`, `ai_generated`) |
| `userId` | `string` | No | Owner user ID (null for templates) |
| `category` | `string` | Yes | Category (`strength`, `cardio`, `hiit`, `flexibility`, `mixed`) |
| `difficulty` | `string` | Yes | Difficulty level (`beginner`, `intermediate`, `advanced`) |
| `durationWeeks` | `number` | Yes | Plan duration in weeks |
| `daysPerWeek` | `number` | Yes | Recommended days per week |
| `schedule` | `array<object>` | Yes | Weekly schedule |
| `schedule[].dayOfWeek` | `number` | Yes | Day of week (0-6, Sunday=0) |
| `schedule[].workoutType` | `string` | Yes | Type of workout for this day |
| `schedule[].exercises` | `array<object>` | Yes | Exercises for this day |
| `exercises[].id` | `string` | Yes | Exercise identifier |
| `exercises[].name` | `string` | Yes | Exercise name |
| `exercises[].sets` | `number` | No | Number of sets |
| `exercises[].reps` | `string` | No | Reps (e.g., "8-12" or "15") |
| `exercises[].duration` | `number` | No | Duration in seconds |
| `exercises[].restSeconds` | `number` | No | Rest between sets |
| `exercises[].notes` | `string` | No | Exercise notes |
| `tags` | `array<string>` | No | Searchable tags |
| `isPublic` | `boolean` | Yes | Whether plan is publicly visible |
| `createdBy` | `string` | Yes | Creator user ID or "system" |
| `createdAt` | `timestamp` | Yes | Creation timestamp |
| `updatedAt` | `timestamp` | Yes | Last update timestamp |

#### Example Document

```json
{
  "id": "plan_strength_001",
  "name": "8-Week Strength Foundation",
  "description": "Build foundational strength with compound movements",
  "type": "template",
  "userId": null,
  "category": "strength",
  "difficulty": "beginner",
  "durationWeeks": 8,
  "daysPerWeek": 3,
  "schedule": [
    {
      "dayOfWeek": 1,
      "workoutType": "push",
      "exercises": [
        {
          "id": "ex_bench_press",
          "name": "Bench Press",
          "sets": 4,
          "reps": "8-10",
          "restSeconds": 90,
          "notes": "Keep shoulder blades retracted"
        },
        {
          "id": "ex_overhead_press",
          "name": "Overhead Press",
          "sets": 3,
          "reps": "8-12",
          "restSeconds": 60
        }
      ]
    },
    {
      "dayOfWeek": 3,
      "workoutType": "pull",
      "exercises": [
        {
          "id": "ex_deadlift",
          "name": "Deadlift",
          "sets": 4,
          "reps": "5",
          "restSeconds": 120,
          "notes": "Maintain neutral spine"
        }
      ]
    }
  ],
  "tags": ["strength", "beginner", "compound", "full-body"],
  "isPublic": true,
  "createdBy": "system",
  "createdAt": "2024-01-01T00:00:00Z",
  "updatedAt": "2024-01-15T10:00:00Z"
}
```

---

### workouts/{userId}/sessions/{sessionId}

Subcollection storing individual workout sessions (completed or planned).

#### Schema

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | `string` | Yes | Unique session identifier |
| `userId` | `string` | Yes | Reference to user |
| `planId` | `string` | No | Reference to workout plan |
| `status` | `string` | Yes | Session status (`scheduled`, `in_progress`, `completed`, `skipped`) |
| `scheduledDate` | `timestamp` | No | Planned date for workout |
| `startedAt` | `timestamp` | No | Actual start time |
| `completedAt` | `timestamp` | No | Completion time |
| `duration` | `number` | No | Total duration in minutes |
| `type` | `string` | Yes | Workout type (`strength`, `cardio`, `hiit`, `flexibility`, `custom`) |
| `exercises` | `array<object>` | Yes | Exercises performed |
| `exercises[].exerciseId` | `string` | Yes | Exercise identifier |
| `exercises[].name` | `string` | Yes | Exercise name |
| `exercises[].sets` | `array<object>` | No | Set details |
| `exercises[].sets[].reps` | `number` | No | Reps performed |
| `exercises[].sets[].weight` | `number` | No | Weight used (kg) |
| `exercises[].sets[].duration` | `number` | No | Duration in seconds |
| `exercises[].sets[].completed` | `boolean` | Yes | Whether set was completed |
| `exercises[].notes` | `string` | No | Notes for this exercise |
| `metrics` | `object` | No | Session metrics |
| `metrics.caloriesBurned` | `number` | No | Estimated calories |
| `metrics.averageHeartRate` | `number` | No | Average heart rate |
| `metrics.maxHeartRate` | `number` | No | Max heart rate |
| `metrics.totalVolume` | `number` | No | Total volume (kg) |
| `feedback` | `object` | No | User feedback |
| `feedback.difficulty` | `number` | No | Perceived difficulty (1-10) |
| `feedback.enjoyment` | `number` | No | Enjoyment rating (1-5) |
| `feedback.notes` | `string` | No | User notes |
| `createdAt` | `timestamp` | Yes | Creation timestamp |
| `updatedAt` | `timestamp` | Yes | Last update timestamp |

#### Example Document

```json
{
  "id": "session_abc123",
  "userId": "user_xyz789",
  "planId": "plan_strength_001",
  "status": "completed",
  "scheduledDate": "2024-02-01T00:00:00Z",
  "startedAt": "2024-02-01T07:00:00Z",
  "completedAt": "2024-02-01T08:15:00Z",
  "duration": 75,
  "type": "strength",
  "exercises": [
    {
      "exerciseId": "ex_bench_press",
      "name": "Bench Press",
      "sets": [
        {"reps": 10, "weight": 60, "completed": true},
        {"reps": 10, "weight": 60, "completed": true},
        {"reps": 8, "weight": 65, "completed": true},
        {"reps": 6, "weight": 65, "completed": true}
      ],
      "notes": "Felt strong today"
    },
    {
      "exerciseId": "ex_overhead_press",
      "name": "Overhead Press",
      "sets": [
        {"reps": 12, "weight": 30, "completed": true},
        {"reps": 10, "weight": 30, "completed": true},
        {"reps": 8, "weight": 32.5, "completed": true}
      ]
    }
  ],
  "metrics": {
    "caloriesBurned": 350,
    "averageHeartRate": 125,
    "maxHeartRate": 165,
    "totalVolume": 4250
  },
  "feedback": {
    "difficulty": 7,
    "enjoyment": 4,
    "notes": "Great workout, increased weight on bench"
  },
  "createdAt": "2024-01-28T10:00:00Z",
  "updatedAt": "2024-02-01T08:15:00Z"
}
```

---

### nutrition_logs/{userId}/entries/{entryId}

Subcollection storing food and nutrition entries.

#### Schema

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | `string` | Yes | Unique entry identifier |
| `userId` | `string` | Yes | Reference to user |
| `date` | `string` | Yes | Date in YYYY-MM-DD format |
| `mealType` | `string` | Yes | Meal type (`breakfast`, `lunch`, `dinner`, `snack`, `pre_workout`, `post_workout`) |
| `time` | `timestamp` | No | Time of meal |
| `foods` | `array<object>` | Yes | Food items |
| `foods[].name` | `string` | Yes | Food name |
| `foods[].servingSize` | `number` | Yes | Serving size |
| `foods[].servingUnit` | `string` | Yes | Unit (`g`, `ml`, `oz`, `cup`, `piece`) |
| `foods[].calories` | `number` | Yes | Calories |
| `foods[].protein` | `number` | No | Protein (grams) |
| `foods[].carbs` | `number` | No | Carbohydrates (grams) |
| `foods[].fat` | `number` | No | Fat (grams) |
| `foods[].fiber` | `number` | No | Fiber (grams) |
| `foods[].sugar` | `number` | No | Sugar (grams) |
| `foods[].sodium` | `number` | No | Sodium (mg) |
| `foods[].barcode` | `string` | No | Product barcode |
| `foods[].source` | `string` | No | Data source (`manual`, `barcode`, `ai_vision`, `database`) |
| `totals` | `object` | Yes | Aggregated totals |
| `totals.calories` | `number` | Yes | Total calories |
| `totals.protein` | `number` | Yes | Total protein |
| `totals.carbs` | `number` | Yes | Total carbs |
| `totals.fat` | `number` | Yes | Total fat |
| `imageUrl` | `string` | No | Photo of meal |
| `notes` | `string` | No | User notes |
| `createdAt` | `timestamp` | Yes | Creation timestamp |
| `updatedAt` | `timestamp` | Yes | Last update timestamp |

#### Example Document

```json
{
  "id": "entry_abc123",
  "userId": "user_xyz789",
  "date": "2024-02-01",
  "mealType": "breakfast",
  "time": "2024-02-01T07:30:00Z",
  "foods": [
    {
      "name": "Oatmeal",
      "servingSize": 100,
      "servingUnit": "g",
      "calories": 389,
      "protein": 16.9,
      "carbs": 66.3,
      "fat": 6.9,
      "fiber": 10.6,
      "source": "database"
    },
    {
      "name": "Banana",
      "servingSize": 1,
      "servingUnit": "piece",
      "calories": 105,
      "protein": 1.3,
      "carbs": 27,
      "fat": 0.4,
      "fiber": 3.1,
      "source": "database"
    },
    {
      "name": "Protein Shake",
      "servingSize": 300,
      "servingUnit": "ml",
      "calories": 200,
      "protein": 30,
      "carbs": 5,
      "fat": 3,
      "source": "barcode",
      "barcode": "5901234123457"
    }
  ],
  "totals": {
    "calories": 694,
    "protein": 48.2,
    "carbs": 98.3,
    "fat": 10.3
  },
  "imageUrl": "https://storage.googleapis.com/ai-fitness-coach/meals/entry_abc123.jpg",
  "notes": "Pre-workout breakfast",
  "createdAt": "2024-02-01T07:35:00Z",
  "updatedAt": "2024-02-01T07:35:00Z"
}
```

---

### goals/{userId}/goals/{goalId}

Subcollection storing user fitness goals.

#### Schema

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | `string` | Yes | Unique goal identifier |
| `userId` | `string` | Yes | Reference to user |
| `type` | `string` | Yes | Goal type (`weight`, `strength`, `endurance`, `habit`, `nutrition`, `custom`) |
| `title` | `string` | Yes | Goal title |
| `description` | `string` | No | Goal description |
| `category` | `string` | Yes | Category (`body`, `fitness`, `nutrition`, `lifestyle`) |
| `metric` | `object` | Yes | Goal metric details |
| `metric.name` | `string` | Yes | Metric name |
| `metric.startValue` | `number` | Yes | Starting value |
| `metric.targetValue` | `number` | Yes | Target value |
| `metric.currentValue` | `number` | Yes | Current value |
| `metric.unit` | `string` | Yes | Unit of measurement |
| `startDate` | `timestamp` | Yes | Goal start date |
| `targetDate` | `timestamp` | Yes | Target completion date |
| `completedDate` | `timestamp` | No | Actual completion date |
| `status` | `string` | Yes | Status (`active`, `completed`, `paused`, `abandoned`) |
| `progress` | `number` | Yes | Progress percentage (0-100) |
| `milestones` | `array<object>` | No | Intermediate milestones |
| `milestones[].value` | `number` | Yes | Milestone value |
| `milestones[].reachedAt` | `timestamp` | No | When milestone was reached |
| `checkIns` | `array<object>` | No | Progress check-ins |
| `checkIns[].date` | `timestamp` | Yes | Check-in date |
| `checkIns[].value` | `number` | Yes | Value at check-in |
| `checkIns[].notes` | `string` | No | Check-in notes |
| `aiGenerated` | `boolean` | Yes | Whether goal was AI-suggested |
| `createdAt` | `timestamp` | Yes | Creation timestamp |
| `updatedAt` | `timestamp` | Yes | Last update timestamp |

#### Example Document

```json
{
  "id": "goal_weight_001",
  "userId": "user_xyz789",
  "type": "weight",
  "title": "Lose 10 kg",
  "description": "Reach healthy BMI through diet and exercise",
  "category": "body",
  "metric": {
    "name": "body_weight",
    "startValue": 85,
    "targetValue": 75,
    "currentValue": 80,
    "unit": "kg"
  },
  "startDate": "2024-01-01T00:00:00Z",
  "targetDate": "2024-06-01T00:00:00Z",
  "completedDate": null,
  "status": "active",
  "progress": 50,
  "milestones": [
    {"value": 82.5, "reachedAt": "2024-01-20T00:00:00Z"},
    {"value": 80, "reachedAt": "2024-02-01T00:00:00Z"},
    {"value": 77.5, "reachedAt": null}
  ],
  "checkIns": [
    {"date": "2024-01-07T08:00:00Z", "value": 84.2, "notes": "First week progress"},
    {"date": "2024-01-14T08:00:00Z", "value": 83.1, "notes": "Steady progress"},
    {"date": "2024-01-21T08:00:00Z", "value": 82.3, "notes": "Hit first milestone!"},
    {"date": "2024-02-01T08:00:00Z", "value": 80.0, "notes": "Halfway there!"}
  ],
  "aiGenerated": false,
  "createdAt": "2024-01-01T10:00:00Z",
  "updatedAt": "2024-02-01T08:00:00Z"
}
```

---

## Indexes

### Composite Indexes

| Collection | Fields | Order | Purpose |
|------------|--------|-------|---------|
| `workout_plans` | `type`, `category`, `difficulty` | ASC, ASC, ASC | Filter plans by criteria |
| `workout_plans` | `isPublic`, `category`, `createdAt` | ASC, ASC, DESC | Browse public plans |
| `workouts/{userId}/sessions` | `status`, `scheduledDate` | ASC, ASC | Query upcoming workouts |
| `workouts/{userId}/sessions` | `type`, `completedAt` | ASC, DESC | Query completed by type |
| `nutrition_logs/{userId}/entries` | `date`, `mealType` | ASC, ASC | Daily meal queries |
| `goals/{userId}/goals` | `status`, `category` | ASC, ASC | Filter active goals |
| `goals/{userId}/goals` | `status`, `targetDate` | ASC, ASC | Goals by deadline |

### Single Field Indexes

| Collection | Field | Purpose |
|------------|-------|---------|
| `workout_plans` | `userId` | User's plans |
| `workout_plans` | `tags` | Tag-based search |
| `workouts/{userId}/sessions` | `completedAt` | History queries |
| `nutrition_logs/{userId}/entries` | `date` | Date queries |
| `goals/{userId}/goals` | `status` | Status filtering |

---

## Access Control

> **Note:** Access control is handled at the application level via FastAPI middleware and Firebase Auth JWT verification. Row-level security is enforced by the service layer, which validates that the authenticated user can only access their own workout plans, sessions, nutrition logs, and goals. Public workout plans are accessible to all authenticated users. Admin endpoints are restricted via Firebase custom claims checked in middleware.

---

## Data Validation Rules

### Workout Plans
- `durationWeeks` must be between 1 and 52
- `daysPerWeek` must be between 1 and 7
- `schedule` array length must match `daysPerWeek`
- Each exercise must have either `reps` or `duration`

### Workout Sessions
- `duration` must be positive
- `feedback.difficulty` must be between 1 and 10
- `feedback.enjoyment` must be between 1 and 5
- `completedAt` must be after `startedAt`

### Nutrition Entries
- `date` must be in YYYY-MM-DD format
- All nutritional values must be non-negative
- `servingSize` must be positive

### Goals
- `targetDate` must be after `startDate`
- `progress` must be between 0 and 100
- `metric.targetValue` must differ from `metric.startValue`

---

## Related Services

- **User Service**: Provides user profile and fitness preferences
- **Health Service**: Provides health metrics for workout recommendations
- **ML Prediction Service**: Uses workout history for predictions
- **Chat Service**: Accesses plans and progress for coaching conversations
