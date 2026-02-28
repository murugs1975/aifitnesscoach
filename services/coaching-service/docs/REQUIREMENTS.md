# Coaching Service Requirements

## Overview

This document outlines the functional requirements, data models, and API specifications for the Coaching Service component of the AI Fitness Coach platform.

---

## Features

### F-010: Personalized Workout Plans

**Description**: Generate and manage personalized workout plans based on user fitness level, goals, available equipment, and preferences.

**Requirements**:
- System shall generate workout plans tailored to user's fitness assessment results
- System shall support multiple workout types (strength, cardio, flexibility, HIIT)
- System shall adjust plan difficulty based on user's progress
- System shall accommodate equipment availability constraints
- System shall respect user's time availability and scheduling preferences

**Acceptance Criteria**:
- Workout plans are generated within 5 seconds of request
- Plans include detailed exercise instructions and sets/reps
- Users can view, modify, and regenerate their plans

---

### F-011: Nutrition Recommendations

**Description**: Provide personalized nutrition guidance including meal plans and dietary recommendations.

**Requirements**:
- System shall calculate daily caloric needs based on user metrics and goals
- System shall generate meal plans matching dietary preferences and restrictions
- System shall provide macronutrient breakdown for each meal
- System shall suggest healthy alternatives for logged meals
- System shall track nutritional intake against goals

**Acceptance Criteria**:
- Nutrition plans align with user's caloric and macro targets
- Meal suggestions respect dietary restrictions (vegetarian, vegan, gluten-free, etc.)
- Users can log meals and receive real-time nutritional feedback

---

### F-012: Recovery Guidance

**Description**: Provide recommendations for rest, recovery, and injury prevention.

**Requirements**:
- System shall recommend rest days based on workout intensity and frequency
- System shall provide stretching and mobility routines
- System shall detect potential overtraining patterns
- System shall suggest recovery activities (sleep, hydration, foam rolling)
- System shall adapt recommendations based on user feedback

**Acceptance Criteria**:
- Recovery recommendations are personalized to user's activity level
- System alerts users when overtraining indicators are detected
- Recovery guidance includes actionable steps and timelines

---

### F-013: Goal Setting

**Description**: Enable users to set, track, and manage fitness goals.

**Requirements**:
- System shall support multiple goal types (weight loss, muscle gain, endurance, etc.)
- System shall help users set SMART goals (Specific, Measurable, Achievable, Relevant, Time-bound)
- System shall break down long-term goals into actionable milestones
- System shall track progress toward goals automatically
- System shall send reminders and motivational notifications

**Acceptance Criteria**:
- Users can create, edit, and delete goals
- Progress toward goals is calculated and displayed accurately
- Users receive notifications for milestones and goal deadlines

---

### F-014: Progress Tracking

**Description**: Comprehensive tracking and visualization of user fitness progress.

**Requirements**:
- System shall track workout completion rates
- System shall monitor strength and endurance improvements
- System shall track body composition changes over time
- System shall generate progress reports and insights
- System shall compare progress against goals and benchmarks

**Acceptance Criteria**:
- Progress data is updated in real-time after workout logging
- Users can view progress through charts and summaries
- Progress reports are exportable

---

### F-015: Adaptive Plans

**Description**: Dynamically adjust workout and nutrition plans based on user progress and feedback.

**Requirements**:
- System shall analyze user performance data to identify trends
- System shall automatically adjust workout difficulty
- System shall modify nutrition recommendations based on progress
- System shall incorporate user feedback into plan adjustments
- System shall explain reasoning behind adaptations

**Acceptance Criteria**:
- Plans are reviewed and adapted at least weekly
- Users are notified of plan changes with explanations
- Adaptation logic considers multiple factors (progress, feedback, goals)

---

## Data Models

### WorkoutPlan

| Field | Type | Description |
|-------|------|-------------|
| id | string (UUID) | Unique identifier for the workout plan |
| user_id | string | Reference to the user |
| name | string | Plan name |
| description | string | Plan description and objectives |
| difficulty_level | enum | beginner, intermediate, advanced |
| duration_weeks | integer | Total plan duration in weeks |
| workouts_per_week | integer | Number of workouts per week |
| focus_areas | array[string] | Target muscle groups or fitness aspects |
| equipment_required | array[string] | List of required equipment |
| workouts | array[Workout] | List of workouts in the plan |
| created_at | datetime | Plan creation timestamp |
| updated_at | datetime | Last modification timestamp |
| status | enum | active, paused, completed, archived |

### Workout

| Field | Type | Description |
|-------|------|-------------|
| id | string (UUID) | Unique identifier for the workout |
| plan_id | string | Reference to parent workout plan |
| name | string | Workout name |
| type | enum | strength, cardio, flexibility, hiit, recovery |
| duration_minutes | integer | Estimated workout duration |
| exercises | array[Exercise] | List of exercises in the workout |
| scheduled_date | date | Planned date for the workout |
| completed_at | datetime | Actual completion timestamp |
| notes | string | User or coach notes |
| difficulty_rating | integer (1-10) | Perceived difficulty |

### Exercise

| Field | Type | Description |
|-------|------|-------------|
| id | string (UUID) | Unique identifier |
| name | string | Exercise name |
| description | string | Exercise instructions |
| muscle_groups | array[string] | Target muscle groups |
| sets | integer | Number of sets |
| reps | integer | Repetitions per set |
| duration_seconds | integer | Duration for timed exercises |
| rest_seconds | integer | Rest period between sets |
| weight | float | Weight in kg (if applicable) |
| video_url | string | Instructional video link |

### NutritionPlan

| Field | Type | Description |
|-------|------|-------------|
| id | string (UUID) | Unique identifier |
| user_id | string | Reference to the user |
| name | string | Plan name |
| daily_calories | integer | Target daily caloric intake |
| protein_grams | integer | Daily protein target |
| carbs_grams | integer | Daily carbohydrate target |
| fat_grams | integer | Daily fat target |
| dietary_restrictions | array[string] | User dietary restrictions |
| meals_per_day | integer | Number of meals |
| meal_suggestions | array[MealSuggestion] | Suggested meals |
| created_at | datetime | Plan creation timestamp |
| updated_at | datetime | Last modification timestamp |
| status | enum | active, paused, archived |

### Meal

| Field | Type | Description |
|-------|------|-------------|
| id | string (UUID) | Unique identifier |
| user_id | string | Reference to the user |
| name | string | Meal name/description |
| meal_type | enum | breakfast, lunch, dinner, snack |
| foods | array[FoodItem] | List of food items |
| total_calories | integer | Total caloric content |
| protein_grams | float | Total protein |
| carbs_grams | float | Total carbohydrates |
| fat_grams | float | Total fat |
| logged_at | datetime | When the meal was logged |
| photo_url | string | Meal photo (optional) |

### FoodItem

| Field | Type | Description |
|-------|------|-------------|
| id | string (UUID) | Unique identifier |
| name | string | Food name |
| quantity | float | Amount consumed |
| unit | string | Measurement unit |
| calories | integer | Caloric content |
| protein_grams | float | Protein content |
| carbs_grams | float | Carbohydrate content |
| fat_grams | float | Fat content |

### Goal

| Field | Type | Description |
|-------|------|-------------|
| id | string (UUID) | Unique identifier |
| user_id | string | Reference to the user |
| title | string | Goal title |
| description | string | Detailed goal description |
| goal_type | enum | weight_loss, muscle_gain, endurance, strength, flexibility, general |
| target_value | float | Target metric value |
| target_unit | string | Unit of measurement |
| current_value | float | Current metric value |
| start_date | date | Goal start date |
| target_date | date | Target completion date |
| milestones | array[Milestone] | Intermediate milestones |
| status | enum | active, completed, abandoned |
| created_at | datetime | Goal creation timestamp |
| updated_at | datetime | Last modification timestamp |

### Milestone

| Field | Type | Description |
|-------|------|-------------|
| id | string (UUID) | Unique identifier |
| goal_id | string | Reference to parent goal |
| title | string | Milestone title |
| target_value | float | Target value for milestone |
| target_date | date | Target date for milestone |
| achieved_at | datetime | Actual achievement timestamp |
| status | enum | pending, achieved, missed |

### Progress

| Field | Type | Description |
|-------|------|-------------|
| id | string (UUID) | Unique identifier |
| user_id | string | Reference to the user |
| date | date | Progress record date |
| metrics | ProgressMetrics | Various progress metrics |
| workout_summary | WorkoutSummary | Workout statistics |
| nutrition_summary | NutritionSummary | Nutrition statistics |
| notes | string | User notes |

### ProgressMetrics

| Field | Type | Description |
|-------|------|-------------|
| weight_kg | float | Body weight |
| body_fat_percentage | float | Body fat percentage |
| muscle_mass_kg | float | Muscle mass |
| bmi | float | Body Mass Index |
| resting_heart_rate | integer | Resting heart rate (bpm) |
| vo2_max | float | VO2 max estimate |

---

## API Endpoints

### Workout Plans

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /coaching/{user_id}/plan | Get user's current workout plan |
| POST | /coaching/{user_id}/plan | Create a new workout plan |
| PUT | /coaching/{user_id}/plan | Update existing workout plan |

### Workouts

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /coaching/{user_id}/workouts | Get workout history |
| POST | /coaching/{user_id}/workouts | Log a completed workout |

### Nutrition

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /coaching/{user_id}/nutrition | Get nutrition plan |
| POST | /coaching/{user_id}/meals | Log a meal |

### Goals

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /coaching/{user_id}/goals | Get user's goals |
| POST | /coaching/{user_id}/goals | Create a new goal |

### Progress

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | /coaching/{user_id}/progress | Get progress metrics |

---

## Non-Functional Requirements

### Performance
- API response time < 200ms for read operations
- API response time < 500ms for write operations
- Plan generation < 5 seconds

### Scalability
- Support up to 10,000 concurrent users
- Handle 1,000 requests per second

### Availability
- 99.9% uptime SLA
- Graceful degradation during partial outages

### Security
- All endpoints require authentication
- Data encrypted at rest and in transit
- GDPR compliant data handling
