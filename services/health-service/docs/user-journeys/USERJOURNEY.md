# Health Data Service - User Journeys

This document describes the key user journeys supported by the Health Data Service.

---

## Journey 1: Initial Fitbit Connection

### Overview
A new user wants to connect their Fitbit device to automatically sync their health data with the AI Fitness Coach app.

### Actors
- **User**: Person with a Fitbit device and Fitbit account
- **Mobile App**: AI Fitness Coach iOS/Android app
- **Health Service**: This service
- **Fitbit API**: Fitbit's OAuth and data APIs

### Preconditions
- User has created an AI Fitness Coach account
- User has a Fitbit account with an active device
- User is logged into the mobile app

### User Journey

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        INITIAL FITBIT CONNECTION                            │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌──────────┐    ┌──────────┐    ┌──────────────┐    ┌──────────────┐      │
│  │   User   │    │   App    │    │Health Service│    │  Fitbit API  │      │
│  └────┬─────┘    └────┬─────┘    └──────┬───────┘    └──────┬───────┘      │
│       │               │                  │                   │              │
│       │ 1. Tap        │                  │                   │              │
│       │ "Connect      │                  │                   │              │
│       │  Fitbit"      │                  │                   │              │
│       │──────────────>│                  │                   │              │
│       │               │                  │                   │              │
│       │               │ 2. Request       │                   │              │
│       │               │    OAuth URL     │                   │              │
│       │               │─────────────────>│                   │              │
│       │               │                  │                   │              │
│       │               │ 3. Return        │                   │              │
│       │               │    Auth URL      │                   │              │
│       │               │<─────────────────│                   │              │
│       │               │                  │                   │              │
│       │ 4. Open       │                  │                   │              │
│       │    browser    │                  │                   │              │
│       │<──────────────│                  │                   │              │
│       │               │                  │                   │              │
│       │ 5. Login to Fitbit & grant permissions              │              │
│       │─────────────────────────────────────────────────────>│              │
│       │               │                  │                   │              │
│       │               │                  │ 6. Callback with  │              │
│       │               │                  │    auth code      │              │
│       │               │                  │<──────────────────│              │
│       │               │                  │                   │              │
│       │               │                  │ 7. Exchange code  │              │
│       │               │                  │    for tokens     │              │
│       │               │                  │──────────────────>│              │
│       │               │                  │                   │              │
│       │               │                  │ 8. Access &       │              │
│       │               │                  │    refresh tokens │              │
│       │               │                  │<──────────────────│              │
│       │               │                  │                   │              │
│       │               │                  │ 9. Store tokens   │              │
│       │               │                  │    (encrypted)    │              │
│       │               │                  │────┐              │              │
│       │               │                  │    │              │              │
│       │               │                  │<───┘              │              │
│       │               │                  │                   │              │
│       │ 10. Redirect  │                  │                   │              │
│       │     to app    │                  │                   │              │
│       │<─────────────────────────────────│                   │              │
│       │               │                  │                   │              │
│       │               │ 11. Confirm      │                   │              │
│       │               │     connection   │                   │              │
│       │               │<─────────────────│                   │              │
│       │               │                  │                   │              │
│       │ 12. Show      │                  │                   │              │
│       │     success   │                  │                   │              │
│       │<──────────────│                  │                   │              │
│       │               │                  │                   │              │
│       │               │ 13. Trigger      │                   │              │
│       │               │     initial sync │                   │              │
│       │               │─────────────────>│                   │              │
│       │               │                  │                   │              │
│       │               │                  │ 14. Fetch         │              │
│       │               │                  │     historical    │              │
│       │               │                  │     data          │              │
│       │               │                  │──────────────────>│              │
│       │               │                  │                   │              │
│       │ 15. Notify    │                  │                   │              │
│       │     when done │                  │                   │              │
│       │<─────────────────────────────────│                   │              │
│       │               │                  │                   │              │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Step-by-Step Flow

1. **User initiates connection**
   - User navigates to Settings > Connected Devices
   - User taps "Connect Fitbit"

2. **App requests OAuth URL**
   - App calls Health Service to get Fitbit OAuth authorization URL
   - Health Service generates state token for CSRF protection

3. **User authorizes in browser**
   - App opens system browser with Fitbit OAuth URL
   - User logs into Fitbit (if not already logged in)
   - User reviews and grants requested permissions:
     - Activity & Exercise
     - Heart Rate
     - Sleep
     - Profile

4. **OAuth callback**
   - Fitbit redirects to Health Service callback URL
   - Health Service validates state token
   - Health Service exchanges authorization code for tokens

5. **Token storage**
   - Access token and refresh token encrypted with AES-256
   - Stored in secure database
   - Webhook subscription created for real-time updates

6. **Initial sync**
   - Background job triggered to import historical data
   - Up to 1 year of historical data imported
   - User notified when sync completes

### Success Criteria
- User sees "Fitbit Connected" in their device list
- Historical data appears in the app within 5 minutes
- Real-time sync begins working for new data

### Error Scenarios

| Error | User Message | Recovery |
|-------|--------------|----------|
| User denies permission | "Connection cancelled. Tap to try again." | Restart flow |
| OAuth timeout | "Connection timed out. Please try again." | Restart flow |
| Token exchange fails | "Unable to connect. Please try again later." | Retry or contact support |
| Historical sync fails | "Connected! Some historical data may be missing." | Manual sync available |

---

## Journey 2: Viewing Daily Health Summary

### Overview
A user opens the app to view their health summary for the day, including steps, calories, sleep, and heart rate data.

### Actors
- **User**: App user with connected devices
- **Mobile App**: AI Fitness Coach iOS/Android app
- **Health Service**: This service

### Preconditions
- User is logged into the app
- User has at least one connected device or manual entries
- Data has been synced within the last 24 hours

### User Journey

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        VIEWING DAILY HEALTH SUMMARY                         │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌──────────┐    ┌──────────┐    ┌──────────────┐    ┌──────────────┐      │
│  │   User   │    │   App    │    │Health Service│    │    Cache     │      │
│  └────┬─────┘    └────┬─────┘    └──────┬───────┘    └──────┬───────┘      │
│       │               │                  │                   │              │
│       │ 1. Open app   │                  │                   │              │
│       │    (Home tab) │                  │                   │              │
│       │──────────────>│                  │                   │              │
│       │               │                  │                   │              │
│       │               │ 2. GET           │                   │              │
│       │               │    /summary      │                   │              │
│       │               │    ?period=daily │                   │              │
│       │               │─────────────────>│                   │              │
│       │               │                  │                   │              │
│       │               │                  │ 3. Check cache    │              │
│       │               │                  │──────────────────>│              │
│       │               │                  │                   │              │
│       │               │                  │ 4. Cache miss     │              │
│       │               │                  │<──────────────────│              │
│       │               │                  │                   │              │
│       │               │                  │ 5. Aggregate      │              │
│       │               │                  │    metrics from   │              │
│       │               │                  │    database       │              │
│       │               │                  │────┐              │              │
│       │               │                  │    │              │              │
│       │               │                  │<───┘              │              │
│       │               │                  │                   │              │
│       │               │                  │ 6. Store in       │              │
│       │               │                  │    cache (5 min)  │              │
│       │               │                  │──────────────────>│              │
│       │               │                  │                   │              │
│       │               │ 7. Return        │                   │              │
│       │               │    summary       │                   │              │
│       │               │<─────────────────│                   │              │
│       │               │                  │                   │              │
│       │ 8. Display    │                  │                   │              │
│       │    dashboard  │                  │                   │              │
│       │<──────────────│                  │                   │              │
│       │               │                  │                   │              │
│       │ 9. Pull to    │                  │                   │              │
│       │    refresh    │                  │                   │              │
│       │──────────────>│                  │                   │              │
│       │               │                  │                   │              │
│       │               │ 10. Trigger      │                   │              │
│       │               │     sync + fetch │                   │              │
│       │               │─────────────────>│                   │              │
│       │               │                  │                   │              │
│       │ 11. Updated   │                  │                   │              │
│       │     data      │                  │                   │              │
│       │<──────────────│                  │                   │              │
│       │               │                  │                   │              │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Step-by-Step Flow

1. **User opens app**
   - App launches to Home tab
   - Shows loading skeleton while fetching data

2. **Fetch summary**
   - App requests daily summary from Health Service
   - Service checks cache for recent summary

3. **Data aggregation**
   - If cache miss, aggregate data from all sources:
     - Steps from all devices (deduplicated)
     - Heart rate average, resting, and max
     - Sleep duration and quality score
     - Active and total calories
     - Completed workouts

4. **Display dashboard**
   - Show summary cards:
     - Steps progress ring (current vs goal)
     - Heart rate card with zones
     - Sleep card with duration and quality
     - Calories burned
     - Workout list

5. **Pull to refresh**
   - User can pull down to force refresh
   - Triggers device sync if stale (>15 min)
   - Fetches latest data

### Data Displayed

| Metric | Display Format | Source Priority |
|--------|----------------|-----------------|
| Steps | Number + progress ring | Fitbit > Apple Watch > Google Fit > Manual |
| Heart Rate | BPM + mini chart | Fitbit > Apple Watch |
| Sleep | Hours + quality bar | Fitbit > Apple Watch |
| Calories | Active / Total | Calculated from all sources |
| Workouts | List with icons | All sources merged |

### Success Criteria
- Dashboard loads in < 2 seconds
- Data is current (synced within last hour)
- All connected sources are represented

---

## Journey 3: Manual Workout Logging

### Overview
A user manually logs a workout that wasn't captured by their wearable device (e.g., strength training at the gym).

### Actors
- **User**: App user
- **Mobile App**: AI Fitness Coach iOS/Android app
- **Health Service**: This service

### Preconditions
- User is logged into the app
- User completed a workout they want to log

### User Journey

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         MANUAL WORKOUT LOGGING                              │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌──────────┐    ┌──────────┐    ┌──────────────┐                          │
│  │   User   │    │   App    │    │Health Service│                          │
│  └────┬─────┘    └────┬─────┘    └──────┬───────┘                          │
│       │               │                  │                                  │
│       │ 1. Tap "+"    │                  │                                  │
│       │    button     │                  │                                  │
│       │──────────────>│                  │                                  │
│       │               │                  │                                  │
│       │ 2. Show       │                  │                                  │
│       │    workout    │                  │                                  │
│       │    types      │                  │                                  │
│       │<──────────────│                  │                                  │
│       │               │                  │                                  │
│       │ 3. Select     │                  │                                  │
│       │    "Strength  │                  │                                  │
│       │     Training" │                  │                                  │
│       │──────────────>│                  │                                  │
│       │               │                  │                                  │
│       │ 4. Show       │                  │                                  │
│       │    entry form │                  │                                  │
│       │<──────────────│                  │                                  │
│       │               │                  │                                  │
│       │ 5. Enter      │                  │                                  │
│       │    details:   │                  │                                  │
│       │    - Duration │                  │                                  │
│       │    - Exercises│                  │                                  │
│       │    - Notes    │                  │                                  │
│       │──────────────>│                  │                                  │
│       │               │                  │                                  │
│       │               │ 6. POST          │                                  │
│       │               │    /metrics      │                                  │
│       │               │─────────────────>│                                  │
│       │               │                  │                                  │
│       │               │                  │ 7. Validate      │               │
│       │               │                  │    & store       │               │
│       │               │                  │────┐             │               │
│       │               │                  │    │             │               │
│       │               │                  │<───┘             │               │
│       │               │                  │                                  │
│       │               │                  │ 8. Calculate     │               │
│       │               │                  │    calories      │               │
│       │               │                  │    burned        │               │
│       │               │                  │────┐             │               │
│       │               │                  │    │             │               │
│       │               │                  │<───┘             │               │
│       │               │                  │                                  │
│       │               │ 9. Return        │                                  │
│       │               │    saved metric  │                                  │
│       │               │<─────────────────│                                  │
│       │               │                  │                                  │
│       │ 10. Show      │                  │                                  │
│       │     success + │                  │                                  │
│       │     summary   │                  │                                  │
│       │<──────────────│                  │                                  │
│       │               │                  │                                  │
│       │ 11. Offer to  │                  │                                  │
│       │     log       │                  │                                  │
│       │     exercises │                  │                                  │
│       │<──────────────│                  │                                  │
│       │               │                  │                                  │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Step-by-Step Flow

1. **Initiate logging**
   - User taps "+" button on Home or Activity tab
   - Selects "Log Workout" from action sheet

2. **Select workout type**
   - Choose from categories:
     - Strength Training
     - Cardio
     - Yoga/Stretching
     - Sports
     - Other

3. **Enter workout details**
   - **Required fields:**
     - Duration (minutes)
     - Date/time (defaults to now)
   - **Optional fields:**
     - Exercises performed
     - Sets and reps
     - Weight used
     - Notes
     - Perceived exertion (1-10)
     - Photos

4. **Submit workout**
   - App sends POST request to Health Service
   - Service validates data:
     - Duration is reasonable (1-480 minutes)
     - Date is not in the future
     - Values are within valid ranges

5. **Calorie calculation**
   - Service estimates calories burned based on:
     - Workout type
     - Duration
     - User's weight and profile
     - Perceived exertion

6. **Confirmation**
   - Show success message with:
     - Workout summary
     - Estimated calories burned
     - Streak information (if applicable)

### Workout Entry Form

```
┌─────────────────────────────────────────┐
│         Log Strength Training           │
├─────────────────────────────────────────┤
│                                         │
│  Date & Time                            │
│  ┌─────────────────────────────────┐   │
│  │ Today, 2:30 PM            [📅]  │   │
│  └─────────────────────────────────┘   │
│                                         │
│  Duration *                             │
│  ┌─────────────────────────────────┐   │
│  │ 45                      minutes │   │
│  └─────────────────────────────────┘   │
│                                         │
│  Exercises (optional)                   │
│  ┌─────────────────────────────────┐   │
│  │ + Add Exercise                   │   │
│  │                                  │   │
│  │ ├─ Bench Press                   │   │
│  │ │  3 sets × 10 reps @ 135 lbs   │   │
│  │                                  │   │
│  │ ├─ Squats                        │   │
│  │ │  4 sets × 8 reps @ 185 lbs    │   │
│  └─────────────────────────────────┘   │
│                                         │
│  How hard was it?                       │
│  ○ ○ ○ ○ ○ ● ○ ○ ○ ○                   │
│  1         6         10                 │
│  Easy            Very Hard              │
│                                         │
│  Notes                                  │
│  ┌─────────────────────────────────┐   │
│  │ Felt strong today, increased    │   │
│  │ weight on squats.               │   │
│  └─────────────────────────────────┘   │
│                                         │
│  ┌─────────────────────────────────┐   │
│  │         Save Workout            │   │
│  └─────────────────────────────────┘   │
│                                         │
└─────────────────────────────────────────┘
```

### API Request Example

```json
POST /health/{user_id}/metrics
{
  "metric_type": "WORKOUT",
  "value": 45,
  "unit": "minutes",
  "timestamp": "2024-01-15T14:30:00Z",
  "metadata": {
    "workout_type": "strength_training",
    "perceived_exertion": 6,
    "exercises": [
      {
        "name": "Bench Press",
        "sets": 3,
        "reps": 10,
        "weight": 135,
        "weight_unit": "lbs"
      },
      {
        "name": "Squats",
        "sets": 4,
        "reps": 8,
        "weight": 185,
        "weight_unit": "lbs"
      }
    ],
    "notes": "Felt strong today, increased weight on squats."
  }
}
```

### Success Criteria
- Workout saved successfully
- Appears in daily summary
- Calories accurately estimated
- Can be edited or deleted later

### Error Scenarios

| Error | User Message | Recovery |
|-------|--------------|----------|
| Invalid duration | "Please enter a valid duration (1-480 minutes)" | Fix input |
| Future date | "Workout date cannot be in the future" | Adjust date |
| Network error | "Couldn't save. Tap to retry." | Retry button |
| Server error | "Something went wrong. Please try again." | Retry later |

---

## Appendix: API Endpoints Used

| Journey | Endpoints |
|---------|-----------|
| Fitbit Connection | `GET /auth/fitbit`, `GET /callback/fitbit` |
| Daily Summary | `GET /health/{user_id}/summary` |
| Manual Workout | `POST /health/{user_id}/metrics` |
