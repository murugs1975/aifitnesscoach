# User Journeys

This document describes the key user journeys within the AI Fitness Coach mobile application, organized around the app's two primary data input modes.

---

## Data Input Modes

The AI Fitness Coach mobile app operates in two distinct data input modes that shape the user experience across every journey.

### Default Mode (Device-Driven) — PRIMARY USAGE PATTERN

The predominant way users interact with the app. Users connect wearable devices (Fitbit, Apple Watch, Garmin) and health platforms (Apple HealthKit, Google Fit). Data flows automatically into the app without manual intervention.

**Characteristics:**
- Automatic data collection from connected devices
- Real-time or near-real-time synchronization (15-min background refresh)
- Minimal user input required for daily tracking
- High data accuracy and completeness (sensor-based)
- Seamless background operation

**Typical User Profile:**
- Owns and regularly wears a fitness tracker or smartwatch
- Prefers automated tracking over manual logging
- Values comprehensive, continuous health monitoring

### Manual Mode — SECONDARY USAGE

Used when device data isn't available or for metrics that devices can't capture. Users actively input workouts, body measurements, mood, nutrition, and other health data through app forms.

**Characteristics:**
- User actively inputs data via app forms
- On-demand data entry as needed
- Used to supplement device data or as a standalone method
- Flexible for capturing custom metrics (blood pressure, body measurements, mood)

**Typical User Profile:**
- Doesn't own a wearable device
- Wants to log metrics devices can't capture
- Prefers conscious engagement with tracking

### Mode Selection and Switching

Users establish their primary mode during onboarding but can:
- Start with Manual Mode and add devices later
- Use both modes simultaneously (device data + manual supplements)
- Fall back to Manual Mode temporarily (device battery dead, forgot to wear it)

---

## 1. Onboarding Flow

### Overview
New users complete an onboarding process to set up their profile, define fitness goals, and establish their primary data collection mode.

### Journey Steps

#### Step 1: Welcome Screen
- User opens app for the first time
- Welcome animation and value proposition displayed
- Options: "Get Started" or "I already have an account"
- System shows app capabilities highlights

#### Step 2: Account Creation
- User enters email address
- User creates password (or chooses social login)
- Email verification sent
- User verifies email (in-app deep link)
- Account created with `registrationStatus: "pending"`

#### Step 2a: Registration Approval Wait

After account creation, the user's registration must be approved by an admin before they can proceed with onboarding.

**Pending State:**
- User sees "Registration Pending" screen:
  - "Your registration is being reviewed by our team"
  - "You will receive a notification once your account is approved"
  - "This typically takes less than 24 hours"
- User cannot access onboarding, workouts, chat, or any app features
- App listens for registration status change via push notification
- User can:
  - Close the app and wait for notification
  - Contact support via a support link on the pending screen
  - Log out and re-check later

**Approved Path:**
- User receives push notification: "Your registration has been approved!"
- User receives email with welcome message (may include admin welcome note)
- On next app open (or immediately if app is open), user is redirected to Step 3 (Personal Information)
- Onboarding flow continues normally from Step 3

**Declined Path:**
- User receives email notification with decline reason
- On next app open, user sees "Registration Declined" screen:
  - Decline reason displayed (e.g., "Incomplete information", "Duplicate account")
  - "Contact support if you believe this is an error"
  - Option to re-register with updated information
  - Support contact link/email
- User can tap "Re-register" to start a new registration attempt

#### Step 3: Personal Information
- User enters name
- User provides date of birth
- User selects gender (optional)
- User enters height and current weight

#### Step 4: Fitness Assessment
- User answers activity level question (sedentary to very active)
- User selects current fitness experience (beginner, intermediate, advanced)
- User indicates any injuries or limitations
- User specifies available equipment (none, basic home, full gym)

#### Step 5: Goal Setting
- User selects primary goal:
  - Lose weight
  - Build muscle
  - Improve endurance
  - General fitness
  - Sport-specific training
- User sets target timeline
- User specifies workout frequency preference (days per week)
- User indicates preferred workout duration

#### Step 6: Data Collection Mode Setup

This step determines the user's primary mode for health data collection.

##### Path A: Connect Device (Default Mode)
- **Screen title:** "Connect Your Devices for Automatic Tracking"
- **Value proposition displayed:**
  - "Effortless tracking — your device does the work"
  - "24/7 monitoring of steps, heart rate, sleep, and workouts"
  - "More accurate data for better AI recommendations"
- **Device options presented:**
  - Apple HealthKit (iOS) / Google Fit (Android) — recommended first
  - Fitbit
  - Garmin
  - Samsung Galaxy Watch
  - "I'll set this up later"
- **Connection flow (if user selects a device):**
  1. Permissions explanation screen
  2. OAuth flow for third-party services (Fitbit, Garmin)
  3. Platform permissions dialog (HealthKit / Google Fit)
  4. Data types selection:
     - Steps & Activity (recommended)
     - Heart Rate (recommended)
     - Sleep (recommended)
     - Workouts (recommended)
     - Body Measurements (optional)
  5. Initial sync begins (background process)
  6. Success confirmation with preview of incoming data
- **Result:** User established in Default Mode

##### Path B: Manual Tracking (Manual Mode)
- **Triggered when:** User selects "I don't have a wearable device" or "Set up manual tracking"
- **Screen title:** "Track Manually"
- **Explanation displayed:**
  - "No device? No problem — log your workouts, weight, and health metrics manually"
  - "You can connect a device later anytime from Settings"
- **Setup:**
  1. User acknowledges manual entry approach
  2. Brief tutorial on where to log data ("+" button, daily check-in)
  3. Optional: Set reminders for daily logging
- **Result:** User established in Manual Mode

##### Path C: Hybrid Approach
- User connects a device but is also shown manual entry options
- Common scenario: Device captures steps/HR/sleep, user manually logs specific strength exercises, mood, body measurements

#### Step 7: Notification Preferences
- User selects desired notifications:
  - Workout reminders
  - Daily check-in prompts
  - Progress updates
  - Motivational messages
- User sets preferred notification times
- **Manual Mode addition:** Logging reminder notifications enabled by default

#### Step 8: Personalization Complete
- AI generates initial workout plan
- User sees personalized dashboard for first time
- Quick tour highlights key features
- **Default Mode:** Dashboard shows incoming device data
- **Manual Mode:** Dashboard shows entry points for manual logging
- User begins using the app

### Success Criteria
- User completes account creation successfully
- Registration approved by admin (user notified via push notification and email)
- User completes all onboarding steps after approval
- Data collection mode established (device connected or manual acknowledged)
- First workout plan generated
- User understands core app navigation and how to input data

---

## 2. Daily Check-In

### Overview
Users complete a brief daily check-in to help the AI adjust recommendations based on current state. The experience differs significantly by mode.

### Default Mode: Device-Driven Check-In (~30 seconds)

#### Step 1: Check-In Prompt
- User receives morning notification
- Opening app shows check-in card with pre-populated device data
- Estimated time: 30 seconds

#### Step 2: Review Sleep Data (Auto-Populated)
- Device data displayed automatically:
  - Sleep duration (e.g., 7h 15m from Fitbit)
  - Sleep quality score
  - Sleep stages breakdown (deep, REM, light, awake)
- User action: Confirm or manually adjust if data seems incorrect
- Optional: Add note about subjective sleep quality

#### Step 3: Review Activity Summary (Auto-Populated)
- Previous day's activity shown from device:
  - Steps count
  - Active minutes
  - Calories burned
- User simply reviews — no input needed

#### Step 4: Energy Level (Manual Input — devices can't measure this)
- User selects current energy level:
  - Low energy
  - Moderate energy
  - High energy
  - Peak energy
- AI correlates with device sleep/activity data

#### Step 5: Soreness/Recovery (Manual Input)
- Body map for specific sore areas
- Intensity scale (none, mild, moderate, severe)
- AI notes areas to avoid in today's workout

#### Step 6: Mood Check (Manual Input)
- User selects current mood
- Options: Stressed, Tired, Neutral, Good, Great
- AI adjusts workout intensity and type accordingly

#### Step 7: Today's Plan
- AI presents adjusted daily recommendation based on:
  - Device-captured sleep and recovery metrics
  - Manual subjective inputs (energy, soreness, mood)
  - Historical device data trends
- Shows scheduled workout (modified if needed)
- Nutrition focus for the day
- Hydration goal
- User confirms or modifies plan

### Manual Mode: Comprehensive Check-In (~2 minutes)

#### Step 1: Check-In Prompt
- User receives morning notification
- Opening app shows check-in card with empty fields to fill
- Estimated time: 2 minutes

#### Step 2: Sleep Quality (Manual Entry Required)
- User enters:
  - Approximate sleep duration (bedtime + wake time)
  - Sleep quality rating (1-5 stars)
  - Optional: Sleep disturbances note
- Smart defaults: App remembers typical bed/wake times

#### Step 3: Previous Day Activity (Manual Entry Required)
- User estimates activity level:
  - Sedentary / Light / Moderate / Very Active
- Shortcut buttons: "Typical day", "Rest day", "Very active day"
- Optional: Specific activities done

#### Step 4: Energy Level (Manual Input)
- Same as Default Mode
- User selects current energy level

#### Step 5: Soreness/Recovery (Manual Input)
- Same as Default Mode
- Body map and intensity scale

#### Step 6: Mood Check (Manual Input)
- Same as Default Mode
- Current mood selection

#### Step 7: Today's Plan
- AI presents adjusted plan based on manual inputs
- Recommendations may be more conservative without device data
- Shows scheduled workout, nutrition focus, hydration goal
- User confirms or modifies plan
- Tip shown: "Connect a wearable device to make check-ins faster"

### Success Criteria
- Check-in completed (Default: under 60 seconds; Manual: under 3 minutes)
- AI has sufficient data to personalize today's experience
- User has clear understanding of daily plan

---

## 3. Chat with AI Coach

### Overview
Users engage in natural conversation with the AI coach to get fitness advice, ask questions, and receive guidance. The chat experience is mostly mode-agnostic, but the AI's responses reflect awareness of the user's data source.

### Journey Steps

#### Step 1: Access Chat
- User taps Chat tab in navigation
- Previous conversation history loads
- Input field ready for new message
- Quick suggestion chips displayed

#### Step 2: Send Message
- User types or speaks message
- Examples:
  - "What should I eat before my workout?"
  - "My shoulder hurts, what exercises should I avoid?"
  - "Can you explain proper squat form?"
  - "How did I sleep last night?"
- Message sent with typing indicator

#### Step 3: AI Response (Mode-Aware Context)
- AI processes context (user profile, recent activity, health data)
- Response appears with typing animation
- Rich content included when relevant:
  - Exercise demonstration images/videos
  - Nutrition charts
  - Relevant health data visualizations

**Default Mode example:**
> User: "How did I sleep last night?"
> AI: "Based on your Fitbit data, you slept 7 hours 15 minutes with a sleep score of 82/100. You got 1h 25m of deep sleep and 1h 35m of REM sleep, which is great. You were restless for about 30 minutes. How are you feeling this morning?"

**Manual Mode example:**
> User: "How did I sleep last night?"
> AI: "Based on your check-in, you logged 7 hours of sleep with a 4-star quality rating and mentioned feeling fairly rested. Would you like tips for improving your sleep further? For more detailed sleep tracking, you could connect a wearable device."

#### Step 4: Follow-Up Interaction
- User asks follow-up questions
- AI maintains conversation context
- Related suggestions appear
- User can react to messages (helpful/not helpful)

#### Step 5: Action Items
- AI may suggest actions:
  - "Would you like me to add this to your meal plan?"
  - "Should I modify today's workout?"
  - "Do you want a reminder for this?"
- User confirms or declines actions
- Changes applied automatically

#### Step 6: End Conversation
- User navigates away or closes chat
- Conversation auto-saved
- Key insights logged to profile
- Follow-up reminders scheduled if applicable

### Success Criteria
- User receives helpful, contextual response
- Response time under 3 seconds
- AI references appropriate data source (device metrics vs manual entries)
- Actions taken reflect in app state
- User feels coached, not just informed

---

## 4. View Workout Plan

### Overview
Users browse their personalized workout plan, view upcoming sessions, and access workout details. This journey is largely the same across both modes.

### Journey Steps

#### Step 1: Access Workout Plan
- User taps Workouts tab
- Current week's plan displayed
- Today's workout highlighted
- Quick access to start today's workout

#### Step 2: Browse Weekly Schedule
- User views 7-day workout calendar
- Each day shows:
  - Workout type (strength, cardio, flexibility)
  - Duration estimate
  - Focus area
  - Rest days clearly marked
- Swipe to view future weeks

#### Step 3: View Workout Details
- User taps specific workout
- Detailed view shows:
  - Warm-up routine
  - Main exercises with sets/reps
  - Cool-down stretches
  - Total estimated time
  - Equipment needed
  - Calories estimate

#### Step 4: Exercise Preview
- User taps individual exercise
- Exercise detail screen shows:
  - Video demonstration
  - Step-by-step instructions
  - Target muscles (visual)
  - Common mistakes to avoid
  - Modification options (easier/harder)

#### Step 5: Customize Workout
- User can swap exercises
- Alternative exercises suggested
- User adjusts sets/reps
- User adds or removes exercises
- Changes saved to plan

#### Step 6: Schedule Adjustments
- User can reschedule workouts
- Drag-and-drop day swapping
- Skip workout with reason
- AI offers to regenerate plan if needed

### Mode Note
- **Default Mode:** Workout intensity is tuned more precisely using device recovery data (resting HR trends, sleep quality, HRV)
- **Manual Mode:** Workout intensity relies on self-reported energy, soreness, and mood — recommendations may be slightly more conservative

### Success Criteria
- User understands upcoming workouts
- Exercise instructions are clear
- Customization is intuitive
- Plan feels personalized and achievable

---

## 5. Workout Logging

### Overview
Workout logging has the most significant difference between modes. Default Mode users confirm device-captured data; Manual Mode users enter all workout details from scratch.

### Default Mode: Device-Captured Workout (~30 seconds)

#### Step 1: Automatic Workout Detection
- User wears device during workout
- Device automatically detects and tracks workout (or user starts workout on device)
- No app interaction needed during exercise

#### Step 2: Post-Workout Sync
- User opens app after workout (or app syncs in background)
- Device data syncs automatically
- Workout appears as an "unconfirmed" entry on Home screen

#### Step 3: Workout Confirmation Screen
- User sees pre-populated workout card with device data:
  - Activity type detected (e.g., Running)
  - Duration (e.g., 35 minutes)
  - Average heart rate (e.g., 145 bpm)
  - Max heart rate (e.g., 167 bpm)
  - Calories burned (e.g., 320 kcal)
  - Distance (e.g., 5.2 km)
  - Pace (e.g., 6:45 min/km)
  - Heart rate zones chart

#### Step 4: Enrich Workout Data (Optional)
- User can add details the device didn't capture:
  - Workout notes (e.g., "Felt strong, new route")
  - Perceived exertion (1-10 RPE scale)
  - Specific exercises (if device missed details, e.g., strength sets)
  - Photos
  - Location (if not auto-captured)

#### Step 5: Confirm or Edit
- User confirms: Tap "Looks Good"
- User edits: Modify any auto-detected field (duration, type, etc.)
- User dismisses: "This wasn't a workout" (removes false detection)

#### Step 6: Workout Saved
- Data saved to workout history
- Health platform synced (HealthKit / Google Fit write-back)
- Progress metrics updated
- Personal records highlighted if achieved

#### Step 7: Post-Workout Guidance
- AI provides recovery tips based on workout intensity (heart rate data)
- Nutrition recommendation (protein/carbs timing)
- Hydration reminder
- Next workout preview
- Rest day advice if applicable

### Manual Mode: Full Manual Logging (~2-5 minutes)

#### Step 1: Initiate Logging
- User taps "+" button on Home or Workouts tab
- Selects "Log Workout"

#### Step 2: Select Workout Type
- Choose from categories:
  - Strength Training
  - Cardio (Running, Cycling, Swimming, etc.)
  - Yoga / Stretching
  - Sports (specific sport selection)
  - Other

#### Step 3: Enter Basic Details
- **Required fields:**
  - Date/Time (defaults to now, adjustable)
  - Duration in minutes (or start/end time)

#### Step 4: Enter Workout-Specific Details

**For Strength Training:**
- Add exercises from searchable library
- For each exercise: Sets x Reps x Weight
  - Example: Bench Press — 3 sets x 10 reps @ 135 lbs
  - Example: Squats — 4 sets x 8 reps @ 185 lbs
- Muscle groups targeted (auto-tagged from exercises)

**For Cardio:**
- Distance (optional)
- Average pace or speed (optional)
- Elevation gain (optional)
- Route notes (optional)

**For all types:**
- Perceived exertion: 1-10 scale
  - 1 = Very easy / 10 = Maximum effort

#### Step 5: Optional Details
- Notes: Free text ("Felt strong today, increased weight on squats")
- Photos: Workout selfie or form check
- Location: Gym name or outdoor location

#### Step 6: Submit Workout
- App validates data:
  - Duration is reasonable (1-480 minutes)
  - Date is not in the future
  - Values within valid ranges
- App calculates estimated calories based on:
  - Workout type and duration
  - User's weight and profile
  - Perceived exertion

#### Step 7: Workout Summary
- Success confirmation with:
  - Workout summary card
  - Estimated calories burned
  - Workout streak information
  - Badge awarded if milestone reached

#### Step 8: Post-Workout Guidance
- AI provides general recovery tips
- Nutrition recommendation
- Next workout preview

### Mode Comparison

| Feature | Default Mode (Device) | Manual Mode |
|---------|----------------------|-------------|
| **During workout** | Automatic tracking | No tracking unless manual timer |
| **Heart rate** | Real-time, continuous | Not captured |
| **Duration** | Automatic, precise | User-entered estimate |
| **Calories** | Calculated from HR + profile | Estimated from type + duration |
| **Post-workout input** | ~30 sec (confirm/enrich) | ~2-5 min (full entry) |
| **Data accuracy** | High (device sensors) | Medium (user estimates) |
| **User effort** | Minimal | Significant |

### Success Criteria
- Workout accurately logged (auto-captured or manually entered)
- User feels accomplished
- Data synced successfully
- AI has data for plan optimization

---

## 6. Health Data & Metrics

### Overview
Users view and interact with their health data on the dashboard. The richness of this experience depends heavily on mode.

### Default Mode: Device Data Dashboard

#### Step 1: Access Dashboard
- User taps Home tab
- Today's data auto-loads from connected devices
- Last sync time shown

#### Step 2: View Activity Summary (Auto-Populated)
- Steps: progress ring showing current vs goal (source badge: "Fitbit")
- Active minutes: chart showing hourly activity
- Calories burned: active + basal
- Distance traveled

#### Step 3: View Heart Rate
- Current heart rate (live or last reading)
- Resting heart rate (from sleep period)
- Today's range (min–max)
- Heart rate zones time chart
- Trend comparison to previous week

#### Step 4: View Sleep Analysis
- Duration and sleep score
- Sleep stages graph (awake, light, deep, REM)
- Comparison to user's average
- Sleep consistency trend

#### Step 5: View Workout History
- List of recent workouts with device-captured metrics
- Each entry shows HR, duration, calories, distance
- Trends and personal records highlighted

#### Step 6: Data Source Management
- Source priority when multiple devices connected:
  - Steps: Fitbit > Apple Watch > Google Fit > Manual
  - Heart Rate: Fitbit > Apple Watch
  - Sleep: Fitbit > Apple Watch
  - Workouts: All sources merged, deduplicated
- User can adjust source priority in Settings
- Pull-to-refresh triggers device sync

### Manual Mode: Manual Entry Dashboard

#### Step 1: Access Dashboard
- User taps Home tab
- Shows last manually entered data
- Prompts for missing daily entries

#### Step 2: View Activity Summary
- Activity level entered in check-in (e.g., "Moderate")
- Estimated calories based on activity level and profile
- Prompt: "Log today's activity" if not yet entered

#### Step 3: Add Manual Metrics
- Quick entry cards for common metrics:
  - Weight: "Last logged 3 days ago" — tap to update
  - Mood: Select scale
  - Energy: Low / Medium / High / Peak
  - Custom metrics if configured

#### Step 4: View Workout Log
- List of manually logged workouts
- Shows exercises, sets/reps, duration, estimated calories
- Less detailed than device workouts (no HR or pace data)

#### Step 5: View Trends
- Trends shown for manually entered data over time
- May have gaps if user didn't log certain days
- Charts indicate data source ("Manual entry" vs "Device data" periods)

#### Step 6: Device Connection Prompt
- Non-intrusive banner (shown periodically, dismissible):
  - "Want automatic tracking? Connect a device"
  - Links to device connection flow

### Success Criteria
- Dashboard loads in under 2 seconds
- Data is current (Default: synced within last hour; Manual: reflects latest entries)
- User understands what data is available and where it comes from

---

## 7. Manual-Specific Journeys

These journeys apply to Manual Mode users or any user entering data that devices can't capture.

### 7a. Log Body Metrics

#### Step 1: Access Entry Point
- Tap "+" button on Home or Progress tab
- Select "Body Metrics"

#### Step 2: Select Metric Type
- Weight
- Body Fat %
- Blood Pressure (systolic/diastolic)
- Blood Glucose
- Body Measurements (waist, chest, arms, legs)

#### Step 3: Enter Value
- Input field with appropriate unit selection (kg/lbs, mmHg, mg/dL, cm/in)
- Date/time picker (defaults to now)
- Optional: Add note

#### Step 4: Save and View Trend
- Metric saved
- Trend chart displayed with historical entries
- Comparison to goal if set (e.g., "Down 2 lbs from last week")
- Milestone notification if applicable

### 7b. Log Nutrition / Meal

#### Step 1: Initiate Meal Log
- Tap "+" button
- Select "Log Meal"

#### Step 2: Meal Details
- Meal type: Breakfast / Lunch / Dinner / Snack
- Time: Auto-populated based on meal type and time of day
- Photo: Optional meal photo

#### Step 3: Add Foods
- Search food database
- Scan barcode
- Quick add from recent or favorite foods
- Manual entry: food name, calories, macros

#### Step 4: Review Macros
- Auto-calculated from added foods:
  - Calories
  - Protein (g)
  - Carbs (g)
  - Fat (g)

#### Step 5: Save Meal
- Added to daily nutrition log
- Updates daily macro totals and progress toward nutrition goals
- AI may adjust next meal recommendation

### Success Criteria
- Data saved correctly with validation (reasonable ranges)
- Entry form completion time under 3 minutes
- Trends and progress visible immediately after saving
- Can edit or delete entries later

---

## 8. Connect Wearable Device

### Overview
Users connect a wearable fitness device to enable Default Mode. This journey can happen during onboarding or anytime from Settings, and represents a transition from Manual Mode to Default Mode for existing users.

### Journey Steps

#### Step 1: Access Device Settings
- User navigates to Profile > Connected Devices
- List of supported devices displayed
- Currently connected devices shown
- "Add New Device" button prominent

#### Step 2: Select Device Type
- User chooses device category:
  - Smartwatch (Apple Watch, Wear OS, Samsung)
  - Fitness Tracker (Fitbit, Garmin, Whoop)
  - Smart Scale
  - Heart Rate Monitor
- Brand-specific instructions shown

#### Step 3: Connection Method
- Based on device, user guided through:
  - Direct Bluetooth pairing
  - Third-party app OAuth (Fitbit, Garmin)
  - Health platform connection (HealthKit, Google Fit)
- Clear step-by-step instructions

#### Step 4: Authorize Access
- User logs into device manufacturer account (if required)
- Permission screen explains data access:
  - What data will be read
  - What data will be written
  - How data will be used
- User grants permissions

#### Step 5: Initial Sync
- Device connection established
- Historical data import begins (up to 90 days)
- Progress indicator shows sync status
- Estimated time displayed

#### Step 6: Data Verification
- Sample synced data displayed:
  - Recent steps
  - Heart rate samples
  - Sleep data
  - Recent workouts
- User confirms data looks correct

#### Step 7: Configure Sync Settings
- User sets preferences:
  - Auto-sync frequency
  - Which metrics to sync
  - Notification preferences for device
  - Workout auto-start from watch

#### Step 8: Connection Complete (Mode Transition)
- Success confirmation displayed
- Dashboard now shows device data
- Tips for getting the most from the device
- Troubleshooting help available
- **For users transitioning from Manual Mode:**
  - "You're now set up for automatic tracking!"
  - Explanation of what changes: daily check-in is faster, workouts auto-detected, sleep tracked automatically
  - Manual entries preserved in history
  - User can still add manual entries to supplement device data

### Success Criteria
- Device successfully connected
- Data flowing into app
- User understands what's being tracked
- Recommendations now incorporate device data
- Existing manual data preserved

---

## Journey Dependencies

```
Onboarding Flow
     │
     ├──[Step 2: Account Creation]
     │         │
     │         └── [Step 2a: Registration Approval Wait]
     │                   │
     │                   ├─── [Approved] ──→ Continue to Step 3
     │                   │
     │                   └─── [Declined] ──→ "Declined" screen ──→ Re-register option
     │
     ├──[Step 6: Mode Decision]
     │         │
     │         ├─── DEFAULT MODE JOURNEYS
     │         │      │
     │         │      ├── Connect Wearable Device
     │         │      │        └── Enhances all subsequent journeys
     │         │      │
     │         │      ├── Device-Driven Daily Check-In (recurring)
     │         │      │        └── Auto-populated sleep/activity + subjective input
     │         │      │
     │         │      ├── Device Data Dashboard
     │         │      │        └── Rich metrics: HR, sleep stages, steps, activity
     │         │      │
     │         │      └── Device-Captured Workout Logging
     │         │               └── Auto-detection + confirmation
     │         │
     │         └─── MANUAL MODE JOURNEYS
     │                │
     │                ├── Manual Daily Check-In (recurring)
     │                │        └── Full manual entry for sleep, activity, subjective
     │                │
     │                ├── Manual Workout Logging
     │                │        └── Full workout details entry
     │                │
     │                ├── Manual Body Metrics Entry
     │                │        └── Weight, BP, blood glucose, measurements
     │                │
     │                ├── Manual Nutrition Logging
     │                │        └── Meal and food entry
     │                │
     │                └── Manual Entry Dashboard
     │                         └── Data limited to entered entries
     │
     ├── MODE-AGNOSTIC JOURNEYS
     │    │
     │    ├── Chat with AI Coach (anytime, mode-aware responses)
     │    │
     │    └── View Workout Plan (same for all users)
     │
     └── MODE TRANSITION
          │
          └── Connect Device (Manual → Default)
                   └── Enables automatic tracking, preserves manual history
```

---

## Mode Comparison Summary

| Aspect | Default Mode (Device-Driven) | Manual Mode |
|--------|------------------------------|-------------|
| **User profile** | Owns wearable, wants automation | No device or prefers manual control |
| **Daily time investment** | ~1 min (quick review + subjective input) | ~5-10 min (full data entry) |
| **Data accuracy** | High (sensor-based) | Medium (user-estimated) |
| **Data completeness** | Comprehensive (24/7 tracking) | Depends on user discipline |
| **Setup effort** | Medium (device connection + permissions) | Low (just start logging) |
| **AI recommendation quality** | High (rich data inputs) | Good (limited data) |
| **Heart rate tracking** | Yes, continuous | No |
| **Sleep tracking** | Automatic with sleep stages | Manual duration and quality rating |
| **Workout tracking** | Auto-detection + enrichment | Full manual entry |
| **Cost barrier** | Requires device purchase | Free (app only) |

### Mode Switching Scenarios
- **Manual to Default:** User purchases a device and connects it — transitions to automatic tracking
- **Hybrid:** Device captures most data, user supplements with manual entries (mood, specific body measurements)
- **Temporary fallback:** Device battery dies or user forgets to wear it — falls back to manual entry for that period
- **Multiple devices:** User connects multiple devices in Default Mode (automatic deduplication with source priority)

---

## Error Handling

### Default Mode Errors

| Error | User Message | Recovery |
|-------|--------------|----------|
| Device not syncing | "Your [device] hasn't synced in 24 hours. Check connection." | Reconnect device; manual entry available as fallback |
| Token expired | "Please reconnect your [device] to continue automatic tracking." | Re-authenticate via Settings > Connected Devices |
| Sync failure | "Couldn't sync with your device. Using last known data." | Retry on pull-to-refresh; auto-retry on next sync cycle |
| Device battery dead | *(No error — detected on next sync)* | User can add manual entries in the meantime |

### Manual Mode Errors

| Error | User Message | Recovery |
|-------|--------------|----------|
| Invalid data entry | "Please enter a valid [metric] ([valid range])." | Fix input value |
| Future date | "Entry date cannot be in the future." | Adjust date |
| Missing required field | "Please enter [field name] to save." | Complete required fields |
| Network error | "Couldn't save. Your entry is saved locally and will sync when online." | Auto-retry when connectivity restored |

### Mode Transition Errors

| Error | User Message | Recovery |
|-------|--------------|----------|
| Device connection fails | "Couldn't connect to [device]. Try again or continue with manual tracking." | Retry or remain in Manual Mode |
| OAuth cancelled | "Connection cancelled. Tap to try again when ready." | Restart connection flow |
| Partial permissions | "Some data won't sync without additional permissions. Grant in Settings." | Grant permissions or proceed with limited data |
| Historical sync fails | "Connected! Some historical data may be missing." | Manual sync available; new data will sync going forward |

### All Journeys
Users always receive:
- Clear error messages with actionable guidance
- Option to retry
- Offline fallback when available (local storage with background sync)
- Support contact for unresolved issues
