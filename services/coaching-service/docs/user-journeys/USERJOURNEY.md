# User Journeys - Coaching Service

This document outlines the key user journeys for the Coaching Service, describing how users interact with the system to achieve their fitness goals.

---

## Journey 1: Getting a Personalized Workout Plan

### Overview
A user wants to receive a customized workout plan based on their fitness level, goals, and available equipment.

### Actors
- **User**: A registered user of the AI Fitness Coach platform
- **Coaching Service**: Backend service that generates and manages workout plans
- **AI Service**: ML service that generates personalized recommendations

### Preconditions
- User has completed their profile setup
- User has completed the initial fitness assessment
- User is authenticated

### User Journey Flow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    Getting a Personalized Workout Plan                       │
└─────────────────────────────────────────────────────────────────────────────┘

┌──────┐          ┌─────────────┐          ┌────────────┐          ┌──────────┐
│ User │          │   Mobile    │          │  Coaching  │          │    AI    │
│      │          │    App      │          │  Service   │          │ Service  │
└──┬───┘          └──────┬──────┘          └──────┬─────┘          └────┬─────┘
   │                     │                        │                      │
   │  1. Navigate to     │                        │                      │
   │     "Get Plan"      │                        │                      │
   │────────────────────>│                        │                      │
   │                     │                        │                      │
   │  2. Display plan    │                        │                      │
   │     preferences     │                        │                      │
   │<────────────────────│                        │                      │
   │                     │                        │                      │
   │  3. Select options: │                        │                      │
   │     - Goal (strength)                        │                      │
   │     - Duration (12 wks)                      │                      │
   │     - Days/week (4)  │                       │                      │
   │     - Equipment      │                       │                      │
   │────────────────────>│                        │                      │
   │                     │                        │                      │
   │                     │  4. POST /coaching/    │                      │
   │                     │     {user_id}/plan     │                      │
   │                     │───────────────────────>│                      │
   │                     │                        │                      │
   │                     │                        │  5. Request plan     │
   │                     │                        │     generation       │
   │                     │                        │─────────────────────>│
   │                     │                        │                      │
   │                     │                        │  6. AI generates     │
   │                     │                        │     personalized     │
   │                     │                        │     workout plan     │
   │                     │                        │<─────────────────────│
   │                     │                        │                      │
   │                     │  7. Return workout     │                      │
   │                     │     plan with all      │                      │
   │                     │     workouts           │                      │
   │                     │<───────────────────────│                      │
   │                     │                        │                      │
   │  8. Display plan    │                        │                      │
   │     overview with   │                        │                      │
   │     weekly schedule │                        │                      │
   │<────────────────────│                        │                      │
   │                     │                        │                      │
   │  9. User reviews    │                        │                      │
   │     and accepts     │                        │                      │
   │────────────────────>│                        │                      │
   │                     │                        │                      │
   │  10. Confirmation   │                        │                      │
   │      & first        │                        │                      │
   │      workout shown  │                        │                      │
   │<────────────────────│                        │                      │
   │                     │                        │                      │
```

### Step-by-Step Description

| Step | Actor | Action | System Response |
|------|-------|--------|-----------------|
| 1 | User | Taps "Get New Plan" button in the app | App navigates to plan creation screen |
| 2 | App | Displays plan preferences form | Shows options for goal, duration, frequency, equipment |
| 3 | User | Selects preferences and submits | App validates selections |
| 4 | App | Sends POST request to Coaching Service | Request includes user preferences and profile data |
| 5 | Coaching Service | Forwards request to AI Service | Includes user history and assessment data |
| 6 | AI Service | Generates personalized workout plan | Uses ML models to create optimal plan |
| 7 | Coaching Service | Stores plan and returns response | Includes full workout details |
| 8 | App | Displays plan overview | Shows weekly schedule and workout types |
| 9 | User | Reviews and accepts plan | Confirms plan activation |
| 10 | App | Shows first scheduled workout | Provides option to start immediately |

### Success Criteria
- User receives a plan within 5 seconds
- Plan matches user's stated preferences
- Plan includes clear instructions for each exercise
- User can view and modify the plan

### Error Handling

| Error Scenario | System Response |
|----------------|-----------------|
| User not authenticated | Redirect to login |
| Missing profile data | Prompt to complete profile |
| AI Service unavailable | Show cached/template plan option |
| Invalid preferences | Display validation errors |

---

## Journey 2: Logging a Completed Workout

### Overview
A user has completed a workout from their plan and wants to log their progress, including exercises performed and personal notes.

### Actors
- **User**: A registered user actively following a workout plan
- **Coaching Service**: Backend service that records workout completion
- **Progress Service**: Component that updates progress metrics

### Preconditions
- User has an active workout plan
- User has completed a workout session
- User is authenticated

### User Journey Flow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                       Logging a Completed Workout                            │
└─────────────────────────────────────────────────────────────────────────────┘

┌──────┐          ┌─────────────┐          ┌────────────┐          ┌──────────┐
│ User │          │   Mobile    │          │  Coaching  │          │ Progress │
│      │          │    App      │          │  Service   │          │ Service  │
└──┬───┘          └──────┬──────┘          └──────┬─────┘          └────┬─────┘
   │                     │                        │                      │
   │  1. Open today's    │                        │                      │
   │     workout         │                        │                      │
   │────────────────────>│                        │                      │
   │                     │                        │                      │
   │  2. Display         │                        │                      │
   │     workout         │                        │                      │
   │     details         │                        │                      │
   │<────────────────────│                        │                      │
   │                     │                        │                      │
   │  3. Complete        │                        │                      │
   │     exercises,      │                        │                      │
   │     track sets/reps │                        │                      │
   │────────────────────>│                        │                      │
   │                     │                        │                      │
   │  4. Display         │                        │                      │
   │     completion      │                        │                      │
   │     summary         │                        │                      │
   │<────────────────────│                        │                      │
   │                     │                        │                      │
   │  5. Add difficulty  │                        │                      │
   │     rating (7/10)   │                        │                      │
   │     and notes       │                        │                      │
   │────────────────────>│                        │                      │
   │                     │                        │                      │
   │  6. Tap "Complete   │                        │                      │
   │     Workout"        │                        │                      │
   │────────────────────>│                        │                      │
   │                     │                        │                      │
   │                     │  7. POST /coaching/    │                      │
   │                     │     {user_id}/workouts │                      │
   │                     │───────────────────────>│                      │
   │                     │                        │                      │
   │                     │                        │  8. Update progress  │
   │                     │                        │     metrics          │
   │                     │                        │─────────────────────>│
   │                     │                        │                      │
   │                     │                        │  9. Return updated   │
   │                     │                        │     stats            │
   │                     │                        │<─────────────────────│
   │                     │                        │                      │
   │                     │  10. Return success    │                      │
   │                     │      with progress     │                      │
   │                     │<───────────────────────│                      │
   │                     │                        │                      │
   │  11. Show success   │                        │                      │
   │      celebration    │                        │                      │
   │      & stats        │                        │                      │
   │<────────────────────│                        │                      │
   │                     │                        │                      │
   │  12. Display        │                        │                      │
   │      streak and     │                        │                      │
   │      achievements   │                        │                      │
   │<────────────────────│                        │                      │
   │                     │                        │                      │
```

### Step-by-Step Description

| Step | Actor | Action | System Response |
|------|-------|--------|-----------------|
| 1 | User | Opens today's scheduled workout | App displays workout screen |
| 2 | App | Shows workout details | Displays exercises, sets, reps, and instructions |
| 3 | User | Completes exercises, tracks progress | App updates in real-time during workout |
| 4 | App | Shows completion summary | Displays exercises completed vs planned |
| 5 | User | Rates difficulty and adds notes | Input captured for feedback loop |
| 6 | User | Taps "Complete Workout" | Triggers submission |
| 7 | App | Sends POST request with workout data | Includes all exercise details and feedback |
| 8 | Coaching Service | Updates progress metrics | Calculates new stats and streaks |
| 9 | Progress Service | Returns updated statistics | Includes achievements earned |
| 10 | Coaching Service | Returns success response | Includes progress update summary |
| 11 | App | Shows celebration animation | Motivational feedback for completion |
| 12 | App | Displays streak and achievements | Shows any new badges or milestones |

### Data Captured

```json
{
  "workout_id": "uuid",
  "completed_at": "2024-01-15T18:30:00Z",
  "difficulty_rating": 7,
  "notes": "Felt strong today, increased weight on squats",
  "exercises_completed": [
    {
      "exercise_id": "uuid",
      "sets_completed": 4,
      "reps_completed": [10, 10, 8, 8],
      "weight_used": 65.0
    }
  ]
}
```

### Success Criteria
- Workout logged within 2 seconds
- Progress metrics update immediately
- User receives positive feedback
- Streak counter updates correctly

### Error Handling

| Error Scenario | System Response |
|----------------|-----------------|
| Network error during submit | Queue locally, sync when online |
| Workout already logged | Show already completed message |
| Invalid data format | Display validation errors |
| Server timeout | Retry with exponential backoff |

---

## Journey 3: Setting a New Fitness Goal

### Overview
A user wants to set a new fitness goal (e.g., lose 10 kg) and track their progress toward achieving it.

### Actors
- **User**: A registered user wanting to set a measurable fitness goal
- **Coaching Service**: Backend service that manages goals
- **AI Service**: Provides recommendations for achieving the goal

### Preconditions
- User has completed their profile with current metrics
- User is authenticated
- User understands their current fitness baseline

### User Journey Flow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        Setting a New Fitness Goal                            │
└─────────────────────────────────────────────────────────────────────────────┘

┌──────┐          ┌─────────────┐          ┌────────────┐          ┌──────────┐
│ User │          │   Mobile    │          │  Coaching  │          │    AI    │
│      │          │    App      │          │  Service   │          │ Service  │
└──┬───┘          └──────┬──────┘          └──────┬─────┘          └────┬─────┘
   │                     │                        │                      │
   │  1. Navigate to     │                        │                      │
   │     "Goals"         │                        │                      │
   │────────────────────>│                        │                      │
   │                     │                        │                      │
   │  2. Display goals   │                        │                      │
   │     dashboard       │                        │                      │
   │<────────────────────│                        │                      │
   │                     │                        │                      │
   │  3. Tap "Add        │                        │                      │
   │     New Goal"       │                        │                      │
   │────────────────────>│                        │                      │
   │                     │                        │                      │
   │  4. Show goal       │                        │                      │
   │     type selection  │                        │                      │
   │<────────────────────│                        │                      │
   │                     │                        │                      │
   │  5. Select "Weight  │                        │                      │
   │     Loss" goal type │                        │                      │
   │────────────────────>│                        │                      │
   │                     │                        │                      │
   │  6. Display goal    │                        │                      │
   │     details form    │                        │                      │
   │<────────────────────│                        │                      │
   │                     │                        │                      │
   │  7. Enter details:  │                        │                      │
   │     - Target: 80kg  │                        │                      │
   │     - Current: 90kg │                        │                      │
   │     - Date: 6 months│                        │                      │
   │────────────────────>│                        │                      │
   │                     │                        │                      │
   │                     │  8. POST /coaching/    │                      │
   │                     │     {user_id}/goals    │                      │
   │                     │───────────────────────>│                      │
   │                     │                        │                      │
   │                     │                        │  9. Validate goal    │
   │                     │                        │     feasibility      │
   │                     │                        │─────────────────────>│
   │                     │                        │                      │
   │                     │                        │  10. Return          │
   │                     │                        │      milestones &    │
   │                     │                        │      recommendations │
   │                     │                        │<─────────────────────│
   │                     │                        │                      │
   │                     │  11. Create goal with  │                      │
   │                     │      auto-milestones   │                      │
   │                     │<───────────────────────│                      │
   │                     │                        │                      │
   │  12. Display goal   │                        │                      │
   │      confirmation   │                        │                      │
   │      with milestones│                        │                      │
   │<────────────────────│                        │                      │
   │                     │                        │                      │
   │  13. Show           │                        │                      │
   │      recommended    │                        │                      │
   │      plan changes   │                        │                      │
   │<────────────────────│                        │                      │
   │                     │                        │                      │
   │  14. User accepts   │                        │                      │
   │      recommendations│                        │                      │
   │────────────────────>│                        │                      │
   │                     │                        │                      │
   │  15. Confirmation   │                        │                      │
   │      & goal active  │                        │                      │
   │<────────────────────│                        │                      │
   │                     │                        │                      │
```

### Step-by-Step Description

| Step | Actor | Action | System Response |
|------|-------|--------|-----------------|
| 1 | User | Navigates to Goals section | App displays goals dashboard |
| 2 | App | Shows current goals and progress | Displays active and completed goals |
| 3 | User | Taps "Add New Goal" | Opens goal creation flow |
| 4 | App | Shows goal type options | Weight loss, muscle gain, endurance, etc. |
| 5 | User | Selects "Weight Loss" | Proceeds to details form |
| 6 | App | Displays goal details form | Shows relevant fields for goal type |
| 7 | User | Enters goal specifics | Target value, timeline, description |
| 8 | App | Sends POST request | Includes all goal details |
| 9 | Coaching Service | Validates with AI Service | Checks if goal is realistic |
| 10 | AI Service | Returns assessment | Milestones and recommendations |
| 11 | Coaching Service | Creates goal with milestones | Stores in database |
| 12 | App | Shows goal confirmation | Displays milestones on timeline |
| 13 | App | Suggests plan modifications | Workout and nutrition adjustments |
| 14 | User | Accepts recommendations | Updates plans accordingly |
| 15 | App | Confirms goal is active | Shows in goals dashboard |

### Goal Data Structure

```json
{
  "title": "Lose 10 kg by Summer",
  "description": "Reduce body weight from 90kg to 80kg through diet and exercise",
  "goal_type": "weight_loss",
  "target_value": 80,
  "target_unit": "kg",
  "current_value": 90,
  "start_date": "2024-01-15",
  "target_date": "2024-07-15",
  "milestones": [
    {
      "title": "Lose first 2.5 kg",
      "target_value": 87.5,
      "target_date": "2024-02-15"
    },
    {
      "title": "Halfway there - 85 kg",
      "target_value": 85,
      "target_date": "2024-04-15"
    },
    {
      "title": "Final stretch - 82.5 kg",
      "target_value": 82.5,
      "target_date": "2024-06-01"
    }
  ]
}
```

### Success Criteria
- Goal created within 3 seconds
- AI validates goal is realistic
- Milestones are auto-generated
- User receives actionable recommendations
- Goal appears in dashboard immediately

### Error Handling

| Error Scenario | System Response |
|----------------|-----------------|
| Unrealistic goal | AI suggests adjustment with explanation |
| Missing current metrics | Prompt user to update profile |
| Duplicate goal | Warn and offer to modify existing |
| Network error | Save draft locally |

### Post-Journey Behavior
- User receives weekly progress notifications
- System checks milestone progress automatically
- Adaptive recommendations based on actual progress
- Celebration notifications when milestones achieved

---

## Summary

These user journeys represent the core interactions with the Coaching Service:

| Journey | Primary Value | Key Metrics |
|---------|---------------|-------------|
| Get Workout Plan | Personalized fitness guidance | Plan generation time, user satisfaction |
| Log Workout | Track progress and habits | Logging completion rate, streak maintenance |
| Set Goal | Motivation and direction | Goal completion rate, milestone achievement |

All journeys are designed to be:
- **Intuitive**: Minimal steps to achieve the desired outcome
- **Responsive**: Fast feedback and confirmation
- **Motivating**: Positive reinforcement throughout
- **Flexible**: Accommodate different user preferences and situations
