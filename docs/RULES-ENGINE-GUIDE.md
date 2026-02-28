# AI Fitness Coach - Rules Engine Guide

## Overview

The Rules Engine is a core component of the AI Fitness Coach platform. It enforces safety guardrails, personalizes coaching, manages nutrition guidance, drives recovery recommendations, and keeps users engaged. The AI Coach evaluates rules **before every response** to ensure all advice is safe, appropriate, and tailored to each user.

**Total Active Rules: 69** across 9 categories.

---

## How the AI Coach Uses Rules

### Evaluation Flow

```
User asks AI Coach a question
        |
        v
  Coaching Service receives request
        |
        v
  Stage 1: Rules Engine evaluates ALL active rules
        |  - Fetches rules from rules-service (cached 5 min)
        |  - Builds evaluation context from user profile + health data
        |  - Evaluates conditions against context
        |  - Collects matched rules ordered by priority (1 = highest)
        |
        v
  Stage 2: ML predictions generated in parallel
        |  - Fatigue score, injury risk, sleep quality, adherence
        |
        v
  Stage 3: Re-evaluate ML-dependent rules with predictions
        |
        v
  Combine: Safety warnings + constraints + context
        |
        v
  LLM generates response with rule constraints applied
        |  - CRITICAL rules: block unsafe actions entirely
        |  - WARNING rules: add cautions, modify recommendations
        |  - INFO rules: enrich context for better personalization
        |
        v
  Response delivered to user
```

### Priority System

Rules are evaluated in priority order (1 = highest priority, 100 = lowest):

| Priority Range | Level    | Behavior |
|---------------|----------|----------|
| 1-30          | CRITICAL | **Blocks actions**, overrides AI responses, sends urgent notifications |
| 31-70         | WARNING  | **Modifies recommendations**, shows cautions, suggests alternatives |
| 71-100        | INFO     | **Adds context**, enriches personalization, logs for analytics |

### Severity Mapping

- **Priority 1-30** maps to `CRITICAL` severity in coaching service
- **Priority 31-60** maps to `WARNING` severity
- **Priority 61-100** maps to `INFO` severity

---

## Rule Categories & What They Cover

### 1. Safety Rules (20 rules)

**Purpose:** Prevent physical harm during exercise. These are the highest-priority rules and can block workout recommendations entirely.

**When triggered:** Whenever the AI Coach recommends exercise, adjusts intensity, or the user reports concerning health metrics.

| Rule | Priority | Trigger |
|------|----------|---------|
| Maximum Heart Rate Safety Alert | 100 | HR > 220 - age |
| Age-Based HR Warning Zones | 99 | Age-specific HR thresholds |
| Blood Pressure Safety | 97 | Systolic > 160 or Diastolic > 100 |
| Overtraining Syndrome Detection | 96 | Elevated resting HR + fatigue + performance decline |
| Injury-Aware Exercise Filter | 95 | User has injuries listed |
| Dehydration Risk | 94 | Elevated HR + low water intake |
| Medication Interactions | 93 | Beta-blockers, blood thinners, insulin, statins |
| Post-Illness Return Safety | 91 | Returning from illness |
| Beginner Exercise Complexity Limit | 90 | Fitness level = beginner |
| Beginner Intensity Ramp-Up | 88 | First 4 weeks of training |
| Fasting Exercise Safety | 86 | Exercising while fasting |
| Extended Consecutive Training (5+ days) | 84 | 5+ consecutive workout days |
| Rest Day Enforcement | 80 | 3+ consecutive workout days |
| Warm-Up/Cool-Down Enforcement | 75 | Every workout session |
| Exercise Form Fatigue Alert | 72 | Late-set form degradation |
| Maximum Session Duration | 70 | Beginner: 45min, Intermediate: 75min, Advanced: 120min |
| Late-Night Exercise Warning | 68 | Exercise after 9 PM |
| Weather/Temperature Safety | 85 | Heat > 95F, Cold < 20F, AQI > 150 |
| Senior Exercise Protocol | varies | Age >= 65 |
| Pregnancy/Postpartum Safety | varies | Pregnancy or postpartum status |

### 2. Health Constraints (10 rules)

**Purpose:** Modify exercise and nutrition recommendations based on medical conditions. These rules ensure the AI Coach never recommends anything contraindicated for a user's health conditions.

**When triggered:** Automatically when a user has medical conditions, injuries, or health readings outside normal ranges in their profile.

| Rule | Priority | Condition |
|------|----------|-----------|
| Cardiac Condition Protocol | 99 | Heart disease, arrhythmia, heart failure |
| Diabetes Management | 96 | Diabetes (Type 1 or Type 2) |
| Chronic Fatigue Syndrome | 95 | CFS/ME diagnosis |
| Hypertension Limits | 94 | Hypertension diagnosis |
| Back Problems Modifications | 93 | Herniated disc, sciatica, spondylosis |
| Asthma/Respiratory Safety | 92 | Asthma, COPD |
| Arthritis/Joint Modifications | 90 | Osteoarthritis, rheumatoid arthritis |
| Obesity Modifications | 89 | BMI >= 35 |
| Deload Week Enforcement | varies | Every 4-6 weeks for progressive training |
| Personalized Hydration | varies | Weight-based hydration calculation |

### 3. Nutrition Rules (11 rules)

**Purpose:** Guide daily nutrition, meal timing, hydration, and macronutrient balance. Rules adapt based on user goals (muscle building, weight loss, endurance).

**When triggered:** During meal planning, when the AI Coach discusses nutrition, or when tracking shows intake imbalances.

| Rule | Priority | Focus |
|------|----------|-------|
| Calorie Deficit Safety Limit | 91 | Max 500 cal deficit; never below BMR |
| Minimum Fat Intake | 64 | At least 20% calories from fat |
| Goal-Based Protein Targets | 62 | 0.7-1.0 g/lb based on goal |
| Post-Workout Recovery Nutrition | 58 | 20-40g protein + carbs within 30-60 min |
| Carbohydrate Cycling | 56 | Training/moderate/rest day carb adjustment |
| Pre-Workout Nutrition Timing | 55 | 3hr/2hr/1hr pre-workout windows |
| Added Sugar Limit | 52 | AHA guidelines: 25g women, 36g men |
| Daily Fiber Intake | 48 | 25-38g daily target |
| Daily Hydration Target | 45 | Weight-based + activity adjustment |
| Meal Timing Optimization | 38 | 3-5 meals, evenly spaced |
| Daily Protein Reminder | 60 | Evening check if below 0.8g/lb target |

### 4. Wellness & Recovery (10 rules)

**Purpose:** Prevent overtraining, optimize recovery, and support overall wellbeing including sleep, stress management, and mobility.

**When triggered:** Based on workout frequency, sleep data, HRV readings, stress levels, and recovery status.

| Rule | Priority | Focus |
|------|----------|-------|
| Extended Consecutive Training | 84 | 5+ days without rest |
| HRV-Based Recovery Monitoring | 74 | HRV drop > 15% from baseline |
| Sleep Duration Recommendations | 73 | 7-9 hrs; more on heavy training days |
| Muscle Group Recovery Time | 71 | 48-hour minimum between same muscles |
| Stress-Based Workout Adjustment | 66 | RPE 7+/10 stress level |
| Active Recovery Suggestions | 44 | Yoga, walking, swimming on rest days |
| Hydration Reminders | 40 | Pre/during/post workout hydration |
| Mobility/Stretching Reminders | 36 | Daily 10-min mobility routines |
| Foam Rolling Protocol | 35 | Post-training myofascial release |
| Workout Difficulty Auto-Adjust | 70 | Avg difficulty feedback < 2.5 or > 4.5 |

### 5. Personalization Rules (10 rules)

**Purpose:** Tailor workout plans and recommendations to individual preferences, equipment access, experience level, age, and goals.

**When triggered:** During workout plan generation, exercise selection, and when adapting to user feedback.

| Rule | Priority | Adaptation |
|------|----------|------------|
| Goal-Based Workout Architecture | 60 | Sets/reps/rest/split based on goal |
| Body Composition Adjustments | 58 | Cut/bulk/recomp programming |
| Experience-Level Scaling | 54 | Beginner/intermediate/advanced scaling |
| Workout Frequency Optimization | 53 | Adherence-based frequency |
| Age-Appropriate Modifications | 52 | Age-group specific adjustments |
| Equipment Availability | 50 | None/home/gym adaptations |
| Workout Variety/Plateau Prevention | 49 | Change stimuli every 4-6 weeks |
| Time Preference Optimization | 46 | Morning/afternoon/evening optimization |
| Personalized Hydration Guidance | 42 | Weight-based + exercise-adjusted |
| Workout Difficulty Auto-Adjust | 70 | Based on RPE feedback trends |

### 6. Engagement Rules (7 rules)

**Purpose:** Keep users motivated, celebrate achievements, and bring back inactive users. These rules drive notifications and coach messaging tone.

**When triggered:** Based on activity patterns, streaks, milestones, and inactivity detection.

| Rule | Priority | Mechanism |
|------|----------|-----------|
| Re-Engagement Plan (30+ day break) | 34 | 4-week graduated ramp-up |
| Inactivity Nudge | 32 | Progressive: 3/7/14+ day nudges |
| Weekly Progress Summary | 30 | Sunday evening email + push |
| Workout Streak Maintenance | 28 | Streak tracking + encouragement |
| Consistency Rewards | 25 | Badges, triple crown recognition |
| Milestone Celebrations | 22 | 1st/10th/50th/100th workout, PRs |
| Daily Motivational Check-In | 20 | Context-aware daily messages |

---

## Rule Condition Examples

### Simple Condition
```json
{
  "type": "threshold",
  "metric": "blood_pressure_systolic",
  "operator": "greater_than",
  "value": 160
}
```

### Compound Condition (AND/OR)
```json
{
  "type": "compound",
  "operator": "AND",
  "conditions": [
    {"type": "user_attribute", "attribute": "fitness_level", "operator": "equals", "value": "beginner"},
    {"type": "threshold", "metric": "workout_duration_minutes", "operator": "greater_than", "value": 45}
  ]
}
```

### User Attribute Condition
```json
{
  "type": "user_attribute",
  "attribute": "medical_conditions",
  "operator": "contains",
  "value": "diabetes"
}
```

---

## Rule Action Types

| Action Type | Description | Example |
|-------------|-------------|---------|
| `coaching_override` | Replace/constrain AI response | "Do NOT recommend HIIT for this user" |
| `coaching_context` | Add context for AI to consider | "User has arthritis - prefer low-impact" |
| `exercise_filter` | Include/exclude specific exercises | Exclude deadlifts for back injuries |
| `plan_constraint` | Constrain workout plan parameters | Max 3 sets, 30-min sessions for beginners |
| `plan_adjustment` | Adjust plan parameters | Reduce intensity by 10% |
| `notification` | Send push/email notification | "Time for hydration!" |
| `recommend` | Suggest actions | "Consider a rest day tomorrow" |
| `warning` | Show warning message | "Your heart rate is elevated" |
| `block` | Block an action entirely | Prevent HIIT with blood pressure issue |
| `schedule_suggestion` | Suggest timing | "Rest day recommended tomorrow" |
| `generate_summary` | Create summary report | Weekly progress email |
| `log` | Log for analytics | Track rule triggers for insights |
| `multi_action` | Execute multiple actions | Combine notification + filter + context |
| `conditional_action` | Conditional sub-actions | Different actions based on sub-conditions |

---

## How Rules Interact with Each Other

### Priority Ordering
When multiple rules match, they are applied in priority order (lowest number first). Higher-priority rules can override lower-priority ones:

1. **Safety rules** (priority 68-100) are evaluated first and can BLOCK actions
2. **Health constraints** (priority 89-99) add medical restrictions
3. **Nutrition rules** (priority 38-91) guide dietary advice
4. **Wellness rules** (priority 35-84) add recovery recommendations
5. **Personalization rules** (priority 46-60) tailor the experience
6. **Engagement rules** (priority 20-34) add motivational elements

### Conflict Resolution
- If a safety rule blocks an exercise, personalization rules cannot override it
- If multiple rules modify the same parameter, the highest-priority rule wins
- `coaching_override` actions take precedence over `coaching_context`
- `block` actions are absolute and cannot be overridden

### Example Scenario

**User Profile:** 45 years old, beginner, has hypertension, goal is weight loss

**Rules that would trigger:**
1. **Hypertension Limits** (P94) - Caps intensity at 60-70% max HR, excludes heavy lifting
2. **Beginner Complexity Limit** (P90) - Limits to bodyweight/light weights, max 30 min
3. **Calorie Deficit Safety** (P91) - Ensures no more than 500 cal deficit
4. **Goal-Based Protein** (P62) - Sets protein at 0.8-1.0 g/lb for weight loss
5. **Age Modifications** (P52) - Adds 5-min warm-up, extra rest between sets
6. **Equipment Availability** (P50) - Adapts to available equipment

**Resulting AI Coach behavior:**
- Recommends walking, light bodyweight exercises, swimming
- Caps sessions at 30 minutes
- Avoids heavy weights, sprints, high-impact movements
- Suggests moderate calorie deficit with adequate protein
- Includes extended warm-up and cool-down
- Sends hydration reminders during workouts

---

## Managing Rules

### Admin Panel
Navigate to **Rules Engine** in the admin panel to:
- View all rules with filters (category, status, search)
- Create new rules via the Rule Builder (6-step wizard)
- Test rules against sample data
- Toggle rules active/inactive
- View version history and rollback

### API Endpoints

| Method | Endpoint | Role Required |
|--------|----------|--------------|
| GET | `/rules` | Admin |
| GET | `/rules/{id}` | Admin |
| GET | `/rules/categories` | Admin |
| POST | `/rules` | Super Admin |
| PUT | `/rules/{id}` | Super Admin |
| DELETE | `/rules/{id}` | Super Admin |
| POST | `/rules/{id}/toggle` | Super Admin |
| POST | `/rules/{id}/test` | Super Admin |
| GET | `/rules/{id}/history` | Admin |
| POST | `/rules/{id}/rollback` | Super Admin |
| POST | `/rules/evaluate` | Internal (service-to-service) |

### Fallback Behavior
If the rules-service is unavailable, the coaching service falls back to a default set of hardcoded safety rules to ensure user safety is never compromised.

---

## Data Sources for Rule Evaluation

The rules engine evaluates conditions against a merged context object:

```
{
  "user": {
    "age": 35,
    "fitness_level": "intermediate",
    "weight": 80,
    "height": 175,
    "bmi": 26.1,
    "medical_conditions": ["hypertension"],
    "injuries": [],
    "allergies": ["peanuts"],
    "dietary_restrictions": ["gluten_free"],
    "health": {
      "heart_rate": 72,
      "blood_pressure_systolic": 135,
      "sleep_hours": 7.2,
      "steps_daily": 8003,
      "resting_heart_rate": 68,
      "hrv": 45
    }
  },
  "workout": {
    "type": "strength",
    "intensity": 0.7,
    "duration_minutes": 45,
    "consecutive_days": 3
  },
  "nutrition": {
    "daily_calories": 2200,
    "protein_g": 120,
    "carbs_g": 250,
    "fat_g": 70,
    "water_intake_oz": 64
  }
}
```

---

## Seed Data Files

| File | Rules | Description |
|------|-------|-------------|
| `seed-data.sql` | 8 | Base safety, nutrition, personalization, engagement rules |
| `seed-rules-prompts-extended.sql` | 10 | Extended safety, wellness, and advanced rules |
| `seed-rules-comprehensive.sql` | 50 | Comprehensive rules covering all categories |
| **Total** | **68 + 1 coaching** | Full production rule set |
