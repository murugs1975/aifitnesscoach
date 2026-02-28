# Chat Service User Journeys

This document outlines the key user journeys supported by the Chat Service, detailing how users interact with the AI fitness coach through conversational interfaces.

## Table of Contents

1. [Asking for Workout Advice](#journey-1-asking-for-workout-advice)
2. [Getting Nutrition Recommendations](#journey-2-getting-nutrition-recommendations)
3. [Checking Daily Readiness](#journey-3-checking-daily-readiness)

---

## Journey 1: Asking for Workout Advice

### Overview

A user seeks personalized workout recommendations from the AI coach based on their current state, goals, and preferences.

### Actors

- **User**: Person seeking workout guidance
- **AI Coach**: The conversational AI fitness coach
- **System**: Background services (ML, Rules Engine, RAG)

### Preconditions

- User is authenticated
- User has a profile with fitness goals set
- User has some workout history (optional but enhances personalization)

### Main Flow

```
┌─────────┐         ┌──────────┐         ┌────────────────┐
│  User   │         │ AI Coach │         │  Orchestration │
└────┬────┘         └────┬─────┘         └───────┬────────┘
     │                   │                       │
     │ "What workout     │                       │
     │  should I do?"    │                       │
     │──────────────────>│                       │
     │                   │  Process request      │
     │                   │──────────────────────>│
     │                   │                       │
     │                   │  1. Rules: Intent=    │
     │                   │     workout_request   │
     │                   │                       │
     │                   │  2. ML: Readiness=78% │
     │                   │     Fatigue=Low       │
     │                   │                       │
     │                   │  3. RAG: User history │
     │                   │     + Guidelines      │
     │                   │                       │
     │                   │  4. LLM: Generate     │
     │                   │     personalized      │
     │                   │     response          │
     │                   │<──────────────────────│
     │                   │                       │
     │ Personalized      │                       │
     │ recommendation    │                       │
     │<──────────────────│                       │
     │                   │                       │
     │ "Can you make it  │                       │
     │  a 30-min version?│                       │
     │──────────────────>│                       │
     │                   │  Continue context     │
     │                   │──────────────────────>│
     │                   │                       │
     │ Modified workout  │                       │
     │<──────────────────│                       │
     │                   │                       │
```

### Step-by-Step Flow

#### Step 1: User Initiates Request
**User Action**: User opens chat and types "What workout should I do today?"

**System Response**:
- Message is received and conversation context is loaded
- Intent is classified as `workout_recommendation`

#### Step 2: AI Orchestration Pipeline

**Rules Engine**:
- Classifies intent: `workout_recommendation`
- Checks safety: No red flags
- Applies rules: User is allowed to request workouts
- Routing: Full pipeline (needs ML + RAG + LLM)

**ML Insights**:
- Fetches user's workout readiness score: 78%
- Fetches fatigue level: Low
- Fetches recommended intensity: Moderate-High
- Fetches any injury/recovery flags: None

**RAG Context**:
- Retrieves user's recent workout history (last 7 days)
- Retrieves user's fitness goals (muscle building)
- Retrieves user's preferences (morning workouts, gym access)
- Retrieves relevant fitness guidelines

**LLM Generation**:
- Constructs prompt with all context
- Generates personalized workout recommendation
- Includes reasoning based on readiness and goals
- Generates quick action suggestions

#### Step 3: AI Coach Responds

**AI Response**:
```
Based on your recovery status and fitness goals, I recommend a moderate-intensity
upper body workout today. Here's why:

📊 **Your Status Today**
- Readiness Score: 78% (Good for strength training)
- Fatigue Level: Low
- Last Workout: Legs (2 days ago)

💪 **Recommended: Upper Body Strength (45 min)**

**Warm-up (5 min)**
- Arm circles, shoulder rolls
- Light band work

**Main Workout (35 min)**
- Bench Press: 4 sets × 8 reps
- Bent-over Rows: 4 sets × 10 reps
- Overhead Press: 3 sets × 12 reps
- Bicep Curls: 3 sets × 15 reps
- Tricep Dips: 3 sets × 12 reps

**Cool-down (5 min)**
- Stretching routine

Would you like me to adjust the duration or intensity?
```

**Quick Suggestions**:
- "Make it a 30-minute workout"
- "Add more chest exercises"
- "Start this workout now"

#### Step 4: User Follows Up
**User Action**: "Can you make it a 30-minute version?"

**System Response**:
- Maintains conversation context
- Understands reference to previous workout
- Modifies recommendation accordingly

#### Step 5: AI Provides Modified Workout

**AI Response**:
```
Here's a condensed 30-minute version that keeps the key movements:

⏱️ **Quick Upper Body Blast (30 min)**

**Warm-up (3 min)**
- Dynamic arm movements

**Circuit (24 min)** - 3 rounds
- Push-ups: 12 reps
- Dumbbell Rows: 10 reps each arm
- Shoulder Press: 10 reps
- Bicep Curls: 12 reps

**Cool-down (3 min)**
- Quick stretches

This maintains the upper body focus while fitting your time. Ready to start?
```

### Postconditions

- Conversation is saved to history
- User received actionable workout recommendation
- Context is maintained for future follow-ups

### Alternative Flows

**A1: User has no workout history**
- System uses default recommendations based on goals
- Asks clarifying questions about fitness level

**A2: Low readiness score detected**
- System recommends recovery activities instead
- Explains why active rest is suggested

**A3: User mentions injury or pain**
- Safety rules trigger medical disclaimer
- Recommends consulting healthcare provider
- Offers modified, low-impact alternatives

---

## Journey 2: Getting Nutrition Recommendations

### Overview

A user asks the AI coach for nutrition advice, including meal suggestions, macro guidance, or food alternatives.

### Preconditions

- User is authenticated
- User has nutrition preferences set (dietary restrictions, allergies)
- User has fitness goals defined

### Main Flow

#### Step 1: User Asks for Nutrition Help
**User Action**: "I need help with my post-workout meal. What should I eat?"

#### Step 2: AI Orchestration Pipeline

**Rules Engine**:
- Intent: `nutrition_recommendation`
- Context: Post-workout timing
- Routing: Full pipeline

**ML Insights**:
- Today's calorie target: 2,400
- Remaining macros: 45g protein, 60g carbs, 20g fat
- Recent meal patterns

**RAG Context**:
- User's dietary restrictions: Lactose intolerant
- User's food preferences: Prefers chicken over fish
- Nutrition guidelines for post-workout
- User's typical post-workout meals

**LLM Generation**:
- Personalized meal suggestion
- Considers restrictions and preferences
- Provides macro breakdown

#### Step 3: AI Responds

**AI Response**:
```
Great question! Post-workout nutrition is crucial for recovery. Based on your
remaining macros and preferences, here are some ideal options:

🍽️ **Option 1: Quick & Easy**
- Grilled chicken breast (6 oz)
- Brown rice (1 cup)
- Steamed broccoli

*Macros: 45g protein, 55g carbs, 8g fat*

🍽️ **Option 2: Smoothie Bowl**
- Dairy-free protein shake
- Banana
- Oats
- Almond butter

*Macros: 35g protein, 65g carbs, 15g fat*

🍽️ **Option 3: If You're Short on Time**
- Protein bar (dairy-free)
- Apple with almond butter

*Macros: 25g protein, 40g carbs, 12g fat*

I noticed you're lactose intolerant, so all options are dairy-free!
Which sounds good?
```

#### Step 4: User Requests Alternative
**User Action**: "I don't have chicken. What can I substitute?"

#### Step 5: AI Provides Alternative

**AI Response**:
```
No problem! Here are protein alternatives that work just as well:

🔄 **Chicken Substitutes**
- **Turkey breast** (similar profile, 24g protein per 4oz)
- **Canned tuna** (20g protein per can, quick option)
- **Tofu** (plant-based, 10g protein per 4oz)
- **Eggs** (3 whole eggs = 18g protein)

For Option 1, I'd suggest turkey breast as the closest swap. Same cooking
method, very similar macros!

Would you like me to log this meal once you've eaten?
```

### Quick Suggestions

- "Log this meal"
- "Show me a recipe"
- "Find restaurants nearby"
- "What should I eat for dinner?"

---

## Journey 3: Checking Daily Readiness

### Overview

A user checks their daily readiness score to understand their body's state and get guidance on activity levels.

### Preconditions

- User is authenticated
- User has connected health data sources (sleep, HRV, etc.)
- Historical data available for comparison

### Main Flow

#### Step 1: User Checks Readiness
**User Action**: "How ready am I for a workout today?"

#### Step 2: AI Orchestration Pipeline

**Rules Engine**:
- Intent: `readiness_check`
- Routing: ML-heavy (needs fresh predictions)

**ML Insights**:
- Overall readiness score: 65%
- Sleep quality: 72%
- HRV status: Below baseline
- Recovery status: Moderate
- Stress indicators: Elevated

**RAG Context**:
- Yesterday's activities
- Recent sleep patterns
- Training load history

**LLM Generation**:
- Interpret readiness score
- Provide actionable guidance
- Suggest appropriate activity level

#### Step 3: AI Responds

**AI Response**:
```
Let me check your readiness metrics...

📊 **Your Readiness Today: 65%** (Moderate)

Here's the breakdown:

| Metric | Score | Status |
|--------|-------|--------|
| Sleep Quality | 72% | 🟡 Fair |
| HRV | -8% from baseline | 🟡 Below normal |
| Recovery | 68% | 🟡 Moderate |
| Stress | Elevated | 🔴 High |

**What this means:**
Your body is showing signs of accumulated stress, likely from the intense
leg day yesterday combined with less-than-optimal sleep (6.2 hours vs your
usual 7.5).

**My recommendation:**
Today isn't ideal for a high-intensity workout. Instead, I suggest:

✅ **Best Options Today:**
- Light yoga or stretching (20-30 min)
- Easy walk (30-45 min)
- Mobility work

❌ **Skip Today:**
- Heavy lifting
- HIIT sessions
- Long runs

Want me to suggest a recovery-focused routine?
```

#### Step 4: User Asks for More Detail
**User Action**: "Why is my HRV low?"

#### Step 5: AI Explains

**AI Response**:
```
Good question! Let me explain your HRV pattern:

📉 **Your HRV Analysis**

Your resting HRV this morning was 42ms, which is 8% below your 30-day
average of 46ms.

**Likely Contributing Factors:**

1. **Yesterday's Workout Intensity**
   - You did a heavy leg day (RPE 8)
   - High-intensity training temporarily suppresses HRV

2. **Sleep Duration**
   - 6.2 hours (vs. your 7.5hr average)
   - Less deep sleep = less recovery

3. **Possible External Stress**
   - Pattern suggests elevated sympathetic activity
   - Could be work stress, caffeine timing, or other factors

**The Good News:**
This is a normal response to training stress. Your HRV should bounce back
within 24-48 hours if you:
- Get 7+ hours of sleep tonight
- Stay hydrated
- Do light activity today

I'll check in tomorrow to see how you're recovering!
```

### Quick Suggestions

- "Show me a recovery routine"
- "Track my sleep tonight"
- "Compare to last week"
- "Set a reminder to sleep early"

---

## Cross-Journey Patterns

### Context Continuity

The Chat Service maintains context across related conversations:

```
Morning: "What workout should I do?" → Strength training suggested
Afternoon: "I did my workout" → Logs workout, updates suggestions
Evening: "What should I eat?" → Adjusts nutrition based on workout
```

### Proactive Suggestions

Based on user patterns, the system generates proactive suggestions:

- Morning: "Good morning! Ready to check your readiness score?"
- Post-workout window: "Don't forget your post-workout nutrition!"
- Evening: "Time to wind down for optimal recovery"

### Escalation Paths

When the AI cannot fully help:

1. **Medical concerns** → Recommends consulting healthcare provider
2. **Complex nutrition questions** → Offers to connect with nutritionist
3. **Technical issues** → Escalates to support team

---

## Metrics and Success Criteria

| Metric | Target |
|--------|--------|
| User satisfaction (post-chat survey) | > 4.2/5 |
| Task completion rate | > 85% |
| Average response time | < 3 seconds |
| Follow-up question rate | > 40% (engagement) |
| Conversation length | 3-7 messages (optimal) |
