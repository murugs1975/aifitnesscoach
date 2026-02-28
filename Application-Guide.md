# AI Fitness Coach - Application Guide

## Table of Contents

1. [Platform Overview](#1-platform-overview)
2. [Getting Started](#2-getting-started)
3. [User Guide (Regular User)](#3-user-guide-regular-user)
4. [Super Admin Guide](#4-super-admin-guide)
5. [Mobile App Guide](#5-mobile-app-guide)
6. [API Reference Quick Start](#6-api-reference-quick-start)
7. [Troubleshooting](#7-troubleshooting)

---

## 1. Platform Overview

AI Fitness Coach is a comprehensive fitness management platform powered by a hybrid AI pipeline that combines a Rules Engine, ML Predictions, RAG (Retrieval-Augmented Generation) from a knowledge base, and LLM-based coaching. The platform consists of:

- **Web App** (React) — Admin dashboard and AI coaching chat at `https://ai-fitness-coach-prod.web.app`
- **Mobile App** (Flutter) — End-user app for iOS and Android
- **Backend** — 9 microservices running on Google Cloud Run
- **Database** — PostgreSQL 16 with pgvector on Cloud SQL

### Architecture at a Glance

```
Users / Admins
      |
  [Firebase Auth]
      |
  [API Gateway - nginx]
      |
  ┌───┴───────────────────────────────────────┐
  │  user-service        (profiles, prefs)     │
  │  health-service      (device data, sync)   │
  │  coaching-service    (AI orchestrator)      │
  │  chat-service        (conversations)        │
  │  voice-service       (STT / TTS)           │
  │  ml-prediction       (fatigue, risk, etc.) │
  │  knowledge-service   (RAG, embeddings)     │
  │  rules-service       (business rules)      │
  │  admin-service       (management, audit)   │
  └────────────────────────────────────────────┘
      |
  [Cloud SQL - PostgreSQL + pgvector]
```

### User Roles

| Role | Access |
|------|--------|
| **user** | AI coaching chat, health data, workout/nutrition plans, progress tracking |
| **admin** | User management, view analytics, moderate content |
| **super_admin** | Full access: rules engine, AI prompts, knowledge base, system settings, audit logs |

---

## 2. Getting Started

### 2.1 Local Development Setup

**Prerequisites:** Docker, Docker Compose, Node.js 18+, Python 3.11+

```bash
# Clone the repository
git clone <repository-url>
cd ai-fitness-coach

# Start all services with Docker Compose
cd infrastructure/docker
docker compose up --build
```

This starts:
- All 9 backend services + API gateway
- PostgreSQL database (localhost:5432, user: `postgres`, password: `postgres`)
- Firebase Auth Emulator (localhost:9099)
- pgAdmin (localhost:5050, login: `admin@fitness.local` / `admin`)

**Start the web app:**

```bash
cd apps/ai-fitness-coach
npm install
npm run dev
```

The web app opens at `http://localhost:3001`.

**Default local development accounts:**

| Email | Password | Role |
|-------|----------|------|
| admin@fitness.coach | FitCoach!Dev2026 | super_admin |
| smurughanandam@gmail.com | FitCoach!Dev2026 | super_admin |
| moderator@fitness.coach | FitCoach!Dev2026 | admin |
| john@example.com | FitCoach!Dev2026 | user |
| jane@example.com | FitCoach!Dev2026 | user |

### 2.2 Production Setup (First Time)

**Step 1 — Create the first admin user using the bootstrap script:**

```bash
# Start Cloud SQL Proxy (in a separate terminal)
cloud-sql-proxy "ai-fitness-coach-prod:us-central1:ai-fitness-coach-prod-postgres" --port=5433

# Set the database password
export DATABASE_PASSWORD=$(gcloud secrets versions access latest \
  --secret=database-password --project=ai-fitness-coach-prod)

# Create the first super_admin from scratch
python infrastructure/scripts/bootstrap-admin.py \
  --email admin@yourdomain.com \
  --create \
  --password "YourSecurePassword123!" \
  --display-name "Admin User"
```

**Expected output:**

```
Initializing Firebase Admin SDK...
Firebase Admin SDK initialized with default credentials.
Creating Firebase Auth user: admin@yourdomain.com ...
Firebase user created: uid=abc123xyz
Inserting user record into PostgreSQL...
User record inserted with role=super_admin, status=active.
Setting Firebase custom claims: {role: super_admin}
Custom claims set successfully.

Bootstrap complete! You can now sign in at:
  https://ai-fitness-coach-prod.web.app
```

**Step 2 — Sign in** at `https://ai-fitness-coach-prod.web.app` with the email and password you provided. You will have full super_admin access immediately.

---

## 3. User Guide (Regular User)

### 3.1 Registration and Approval

1. Open the app (web or mobile) and click **Register**.
2. Fill in your email, password, and display name.
3. After registration, you'll see a **"Registration Pending"** screen.
4. A super_admin must approve your registration before you can access the platform.
5. Once approved, sign out and sign back in to access the full application.

### 3.2 Dashboard

After signing in, the dashboard shows:

- **Total Users** — number of registered users on the platform
- **Active Users** — users active in the last 7 days
- **AI Interactions** — total coaching queries in the past week
- **User Growth Chart** — bar chart of new signups per day
- **Recent Activity** — feed of latest platform actions

### 3.3 AI Coaching Chat

The AI Coach is the core feature. Navigate to **AI Coach** in the sidebar.

**Starting a conversation:**

1. Type a message in the input box or click the microphone icon for voice input.
2. The AI processes your message through the full pipeline: Rules Engine → ML Predictions → Knowledge Base (RAG) → LLM.
3. The response appears as a chat bubble with optional recommendation cards.

**Example conversation:**

```
You: I want to start a strength training program. I'm a beginner
     and can work out 3 days a week.

AI Coach: Great choice! Here's a beginner-friendly 3-day strength
          program I'd recommend:

          Day 1 — Upper Body (Push)
          • Bench Press: 3×10
          • Overhead Press: 3×10
          • Tricep Pushdowns: 3×12

          Day 2 — Lower Body
          • Squats: 3×10
          • Romanian Deadlifts: 3×10
          • Leg Press: 3×12

          Day 3 — Upper Body (Pull)
          • Barbell Rows: 3×10
          • Lat Pulldowns: 3×10
          • Bicep Curls: 3×12

          [Save as Workout Plan]  [Modify]
```

**Voice input:**

1. Click the microphone button — recording begins (indicator shows duration).
2. Speak your message naturally.
3. Click stop — the audio is transcribed to text via the Voice Service.
4. Review the transcription and send.

**Voice output:**

- AI responses can be read aloud via text-to-speech.
- Click the speaker icon on any AI message to hear it.

**AI Context and Explainability:**

Each AI response includes a confidence badge. Click it to see:

- **Overview** — Input query, pipeline timing, confidence score
- **Rules Engine** — Which rules were triggered, safety warnings
- **ML Insights** — Fatigue score, injury risk, readiness assessment
- **RAG Sources** — Knowledge base documents used with relevance scores
- **LLM Generation** — Model used, prompt structure

**Recommendation cards:**

The AI may suggest actionable recommendations (workout plans, nutrition changes, recovery protocols). Each card has:

- Title and description
- Status: `suggested` → `accepted` → `completed`
- **Save to Plan** button to add it to your plans

### 3.4 My Plans

Navigate to **My Plans** to manage saved plans.

**Plan types:**

| Type | Fields |
|------|--------|
| **Workout Plan** | Difficulty, duration (weeks), workouts/week, focus areas, exercises |
| **Nutrition Plan** | Daily calories, macros (protein/carbs/fat), meal suggestions |
| **Recovery Plan** | Focus areas (sleep, stretching, meditation, active recovery) |

**Actions:**

- **Edit** — Change target date, status (active/paused/completed)
- **Delete** — Remove a plan permanently
- **View recommendations** — See which AI recommendations created this plan

**Example — Creating a plan from chat:**

```
1. Chat with AI Coach → "Create a nutrition plan for muscle gain"
2. AI responds with a detailed nutrition plan recommendation card
3. Click [Save as Nutrition Plan]
4. Plan appears in My Plans with status "Active"
5. Edit to adjust calories or macros as needed
```

### 3.5 Health Data Explorer

Navigate to **Health Data** to view synced data from your wearable devices.

**Tabs:**

| Tab | Metrics Displayed |
|-----|-------------------|
| **Activity** | Steps, calories burned, active minutes (very active, fairly active, lightly active, sedentary) |
| **Sleep** | Total sleep duration, time asleep vs. time in bed |
| **Vitals** | Heart rate (min/avg/max), weight, BMI |

**Features:**

- **Period selector** — Toggle between 7-day, 30-day, and 90-day views
- **Trend indicators** — Shows if metrics are increasing, decreasing, or stable with percentage change
- **Interactive charts** — Hover for detailed data points
- **Data overview table** — Record counts for each data type

**Example — Viewing activity data:**

```
Period: Last 30 days

Steps:          Avg 8,234/day    ▲ +12.3% vs previous period
Calories:       Avg 2,150/day    ▲ +5.1%
Active Minutes: Avg 45 min/day   ▼ -3.2%

[Bar chart showing daily step counts]
[Stacked bar chart showing activity breakdown by intensity]
```

---

## 4. Super Admin Guide

Super admins have access to all user features plus administrative tools for managing the platform.

### 4.1 User Management

Navigate to **Users** in the sidebar.

**User list:**

- Search by name or email
- Filter by status: Active, Pending, Declined, Suspended
- Filter by subscription tier: Free, Premium, Enterprise
- Paginated table (10 users per page)

**Stats bar at top:**

```
Total Users: 142    Active: 128    Pending: 8    Suspended: 6
```

**Actions per user:**

| Action | Description |
|--------|-------------|
| View Details | See full profile, preferences, devices, activity |
| Approve | Activate a pending registration |
| Decline | Reject registration with reason |
| Suspend | Temporarily disable account |
| Delete | Permanently remove account |
| Export | Generate GDPR data export |

**Export:** Click **Export Users** to download a CSV with all user data.

### 4.2 Pending Registrations

Navigate to **Users > Pending** for a dedicated workflow.

**Features:**

- SLA warning when registrations are pending > 24 hours
- Bulk operations: select multiple users and approve/decline in batch
- Search and filter by platform (iOS, Android, Web)

**Approving a user:**

```
1. Review user details (name, email, platform, email verification status)
2. Click [Approve]
3. Optionally add a welcome note
4. Click [Confirm Approve]

Result: User status changes to "active", they can now access the app.
```

**Declining a user:**

```
1. Click [Decline]
2. Select reason: Incomplete Info, Suspected Fraud, Duplicate Account,
   Ineligible, Other
3. Optionally add notes explaining the decision
4. Click [Confirm Decline]

Result: User status changes to "declined", they see a rejection message.
```

### 4.3 Rules Engine

Navigate to **Rules Engine** to manage business rules that guide the AI coaching pipeline.

**Rule categories:**

| Category | Purpose | Example |
|----------|---------|---------|
| Health Constraints | Safety limits based on health data | "If user has knee injury, avoid high-impact exercises" |
| Safety Rules | Prevent dangerous recommendations | "If heart rate > 180 bpm, recommend stopping" |
| Personalization | Tailor recommendations | "If fitness level = beginner, limit sets to 3" |
| Nutrition Rules | Dietary guidelines | "If goal = muscle gain, protein > 1.6g/kg" |
| Wellness | General well-being | "If sleep < 6 hours, recommend rest day" |
| Engagement | User retention | "If inactive 3+ days, send motivational prompt" |

**Creating a rule:**

```
1. Click [Create Rule]
2. Fill in:
   - Name: "Beginner Weight Limit"
   - Category: Safety Rules
   - Priority: High
   - Condition (IF): fitness_level = "beginner"
   - Action (THEN): max_weight_suggestion = "bodyweight only"
   - Tags: safety, beginner
3. Click [Save as Draft]
4. Test the rule with sample data
5. Toggle to Active when ready

Expected: When AI generates recommendations for beginners,
it will limit weight suggestions to bodyweight exercises.
```

**Testing a rule:**

```
1. Go to rule detail page → click [Test Rule]
2. Provide test context:
   {
     "fitness_level": "beginner",
     "exercise_type": "strength",
     "suggested_weight": "50kg"
   }
3. Click [Run Test]

Expected output:
   Rule triggered: YES
   Action applied: max_weight_suggestion → "bodyweight only"
   Confidence: 1.0
```

**Version history and rollback:**

- Every edit creates a new version
- View full change history with diffs
- Rollback to any previous version with one click

### 4.4 AI Prompts

Navigate to **AI Prompts** to manage the prompts used by the coaching AI.

**Prompt categories:**

| Category | Purpose |
|----------|---------|
| System | Core system behavior and persona |
| Fitness Coaching | Workout-specific prompts |
| Nutrition | Diet and meal planning prompts |
| Motivation | Encouragement and engagement |
| Safety & Disclaimers | Medical disclaimers and safety checks |

**Creating a prompt:**

```
1. Click [Create Prompt]
2. Fill in:
   - Name: "Workout Recommendation"
   - Category: Fitness Coaching
   - Content:
     "You are a certified fitness coach. The user's fitness level
      is {{fitness_level}} and their goal is {{goal}}.
      Recommend a {{workout_type}} workout that takes
      approximately {{duration}} minutes."
   - Variables: fitness_level, goal, workout_type, duration
   - Tags: workout, recommendation
   - Status: Draft
3. Click [Save]

Expected: Prompt appears in the list with status "Draft".
```

**Managing prompts:**

- **Edit** — Modify content, each save creates a new version
- **Activate** — Change status from Draft to Active (used in AI pipeline)
- **Deactivate** — Disable without deleting
- **Version History** — View all versions with change notes
- **Copy** — Copy prompt content to clipboard for external use

### 4.5 Knowledge Base

Navigate to **Knowledge Base** to manage documents used for RAG (Retrieval-Augmented Generation).

**Uploading a document:**

```
1. Click [Upload Document]
2. Select file (PDF, DOCX, TXT, or MD)
3. Set metadata:
   - Category: Fitness, Nutrition, Medical, Policy, General
   - Tags: e.g., "strength-training", "beginner"
4. Click [Upload]

Expected:
   Status: "Processing..."
   → Document is chunked into segments
   → Embeddings are generated via Vertex AI
   → Status changes to "Indexed"
   → Chunk count displayed (e.g., "47 chunks")
```

**How it works:**

When a user asks the AI Coach a question, the Knowledge Service performs semantic search across all indexed documents. The most relevant chunks are included as context in the LLM prompt, ensuring responses are grounded in your curated fitness knowledge.

**Configuration (Settings tab):**

| Setting | Default | Description |
|---------|---------|-------------|
| Storage Type | Cloud | Local filesystem or cloud bucket |
| Chunk Size | 500 chars | Size of each text segment |
| Chunk Overlap | 50 chars | Overlap between adjacent chunks for continuity |

### 4.6 System Health

Navigate to **System Health** for real-time monitoring.

**Dashboard shows:**

```
┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│  PostgreSQL  │  │ Firebase Auth│  │ User-Service │
│   healthy    │  │   healthy    │  │   healthy    │
│  Connected   │  │  Connected   │  │   12ms       │
└──────────────┘  └──────────────┘  └──────────────┘
┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│Health-Service│  │  Coaching    │  │ Chat-Service │
│   healthy    │  │   healthy    │  │   healthy    │
│   18ms       │  │   24ms       │  │   15ms       │
└──────────────┘  └──────────────┘  └──────────────┘
... (all 11 components)

Resources:
  CPU:    12.3%  [████░░░░░░░░░░] green
  Memory: 45.2%  [████████░░░░░░] green
  Disk:   23.1%  [████░░░░░░░░░░] green
```

**Features:**

- Auto-refresh toggle (polls every 30 seconds)
- Manual refresh button
- Overall status badge: Operational / Degraded / Unhealthy
- Per-component latency in milliseconds
- Resource usage chart (CPU, memory, disk) with color coding:
  - Green: < 60%
  - Yellow: 60-80%
  - Red: > 80%

### 4.7 Analytics

Navigate to **Analytics** for platform insights.

**Metrics (top cards):**

```
Total Users:    142       Active Users:     128
Pending:        8         Avg AI Response:  1,240ms
Active Rules:   23        AI Interactions:  1,847 (7d)
```

**Charts:**

- **New Users per Day** — Bar chart showing daily registrations
- **AI Response Time** — Line chart tracking average response latency
- **AI Interactions per Day** — Bar chart showing daily coaching queries

**Period selection:** 7 days, 30 days, 90 days

### 4.8 Audit Logs

Navigate to **Audit Logs** for a complete trail of all administrative actions.

**Columns:**

| Field | Description |
|-------|-------------|
| Action | What was done (e.g., "user.approve", "rule.create") |
| Status | success or failure |
| Severity | Info, Warning, Error |
| Category | Authorization, Configuration, Data Management, System |
| Actor | Email of the person who performed the action |
| Timestamp | When it happened |

**Searching and filtering:**

```
Search: "rule.create"
Category: Configuration
Severity: Info

Results:
  [Info] rule.create    success    admin@example.com    2 hours ago
         Resource: rule/rule-123
         IP: 203.0.113.42

  [Info] rule.create    success    admin@example.com    1 day ago
         Resource: rule/rule-456
         IP: 203.0.113.42
```

**Export:** Click **Export** to download audit logs as CSV for compliance.

### 4.9 Platform Settings

Navigate to **Settings** to configure platform-wide options.

Settings are organized by category and include options for:

- AI model configuration
- Default coaching parameters
- Notification settings
- Security policies
- Feature flags

Settings marked as **secret** (e.g., API keys) are stored encrypted.

### 4.10 Data Ingestion

Navigate to **Data Ingestion** to manage health data sources.

**Ingestion sources** define where health data comes from (Fitbit, Garmin, Apple Health, manual CSV uploads, etc.). Each source has:

- Source name and storage type
- Base path for data files
- Active/inactive status
- User folder pattern

**Ingestion jobs** show the status of data sync operations:

```
Job #42 — Fitbit Sync
  Status:    completed
  Started:   2026-02-22 10:30:00
  Duration:  45 seconds
  Users:     12 processed
  Inserted:  1,847 rows
  Updated:   234 rows
  Errors:    0
```

---

## 5. Mobile App Guide

The mobile app is built with Flutter and available for iOS and Android.

### 5.1 Onboarding

First-time users go through a guided setup:

1. **Welcome** — Introduction to the platform
2. **Personal Info** — Name, age, gender, height, weight
3. **Fitness Assessment** — Current fitness level, exercise frequency
4. **Goal Setting** — Choose goals (lose weight, build muscle, improve endurance, etc.)
5. **Data Collection** — Connect a wearable device OR choose manual data entry
6. **Permissions** — Notification preferences

After onboarding, registration goes to **pending** status until approved by an admin.

### 5.2 Navigation

The mobile app has 5 main tabs:

```
┌──────┐  ┌──────────┐  ┌───────┐  ┌──────────┐  ┌─────────┐
│ Home │  │ Workouts │  │ Coach │  │ Progress │  │ Profile │
└──────┘  └──────────┘  └───────┘  └──────────┘  └─────────┘
```

### 5.3 Home Screen

- Daily check-in card
- Health summary (steps, sleep, heart rate)
- Today's scheduled workout
- Weekly overview chart
- Motivational quote
- Quick action grid (Log Workout, Chat with Coach, View Progress, etc.)

### 5.4 Workouts

**Browse workouts:**

- Filter by type: Strength, Cardio, Flexibility, Sports
- View exercise library with instructions
- AI-generated personalized workout plans

**Active workout tracking:**

```
1. Select a workout from your plan
2. Tap [Start Workout]
3. Full-screen workout mode:
   - Exercise name and instructions
   - Set/rep counter
   - Rest timer between sets
   - Skip or swap exercises
4. Tap [Complete Workout]
5. View workout summary with achievements

Summary:
  Duration:    45 minutes
  Exercises:   8 completed
  Volume:      12,450 lbs total
  Calories:    ~320 burned
```

### 5.5 Coach (Chat)

Same AI coaching as the web app, with added mobile features:

- **Voice input** — Tap and speak (speech-to-text)
- **Voice output** — AI reads responses aloud (text-to-speech)
- **Quick suggestions** — Tap chips for common questions
- **Chat history** — Browse past conversations
- **Recommendation cards** — Save to plans with one tap

### 5.6 Progress

Multi-tab progress tracking:

| Tab | What It Shows |
|-----|---------------|
| **Overview** | Summary of all metrics, achievement badges, streak counter |
| **Workouts** | Workout frequency, type distribution pie chart |
| **Health** | Steps, heart rate, sleep quality trends |
| **Nutrition** | Macro tracking (protein, carbs, fat) |
| **Weight** | Weight progress chart with trend line |

### 5.7 Profile

- Edit personal information
- Manage connected devices (Fitbit, Apple Watch, Garmin, Samsung)
- Set goals and preferences
- View workout and nutrition plans
- Notification settings
- Help and support

---

## 6. API Reference Quick Start

All API calls go through the gateway at `https://api-gateway-yjrdr7yzwa-uc.a.run.app`.

**Authentication:** Include a Firebase ID token in the `Authorization` header:

```
Authorization: Bearer <firebase-id-token>
```

**Getting a token (browser console while signed in):**

```javascript
const token = await firebase.auth().currentUser.getIdToken(true);
console.log(token);
```

### Common Endpoints

**User Profile:**

```bash
# Get your profile
curl -H "Authorization: Bearer $TOKEN" \
  https://api-gateway-yjrdr7yzwa-uc.a.run.app/api/v1/users/{user_id}

# Expected response:
{
  "id": "abc123",
  "email": "user@example.com",
  "display_name": "John Doe",
  "role": "user",
  "fitness_level": "intermediate",
  "registration_status": "active",
  "subscription_tier": "free"
}
```

**Send a coaching message:**

```bash
curl -X POST \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"message": "Suggest a 30-minute HIIT workout"}' \
  https://api-gateway-yjrdr7yzwa-uc.a.run.app/api/v1/chat/{user_id}/message

# Expected response:
{
  "message_id": "msg-456",
  "conversation_id": "conv-789",
  "content": "Here is a 30-minute HIIT workout...",
  "model": "gemini-1.5-pro",
  "confidence": 0.92,
  "recommendations": [...],
  "rules_triggered": [...],
  "ml_insights": {...}
}
```

**Get health data:**

```bash
curl -H "Authorization: Bearer $TOKEN" \
  "https://api-gateway-yjrdr7yzwa-uc.a.run.app/api/v1/health/{user_id}/summary?period=7d"

# Expected response:
{
  "period": "7d",
  "steps": {"average": 8234, "trend": "increasing", "change_pct": 12.3},
  "sleep": {"average_hours": 7.2, "trend": "stable", "change_pct": 0.5},
  "heart_rate": {"resting_avg": 62, "trend": "decreasing", "change_pct": -2.1}
}
```

**Admin — List users:**

```bash
curl -H "Authorization: Bearer $TOKEN" \
  "https://api-gateway-yjrdr7yzwa-uc.a.run.app/api/v1/admin/users?status=pending&page=1&limit=10"

# Expected response:
{
  "users": [
    {
      "id": "user-001",
      "email": "newuser@example.com",
      "display_name": "New User",
      "registration_status": "pending",
      "created_at": "2026-02-22T08:30:00Z"
    }
  ],
  "total": 8,
  "page": 1,
  "limit": 10
}
```

**Admin — Approve a user:**

```bash
curl -X PUT \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"registration_status": "active"}' \
  https://api-gateway-yjrdr7yzwa-uc.a.run.app/api/v1/admin/users/{user_id}

# Expected response:
{
  "id": "user-001",
  "registration_status": "active",
  "approved_at": "2026-02-22T10:15:00Z",
  "approved_by": "admin-abc"
}
```

---

## 7. Troubleshooting

### Common Issues

**"Registration Pending" screen after signing up**

This is expected. A super_admin must approve your registration. Contact your administrator.

**"Network Error" on all endpoints**

- Check that the API gateway is running: visit `https://api-gateway-yjrdr7yzwa-uc.a.run.app/health`
- Expected response: `{"status":"healthy","service":"api-gateway"}`
- If unhealthy, check Cloud Run service status in GCP Console.

**"INSUFFICIENT_PERMISSION" on Firebase Auth**

The Cloud Run service account needs the `roles/firebaseauth.admin` IAM role:

```bash
gcloud projects add-iam-policy-binding PROJECT_ID \
  --member="serviceAccount:SERVICE_ACCOUNT_EMAIL" \
  --role="roles/firebaseauth.admin"
```

**Services showing "unreachable" in System Health**

Ensure all service URL environment variables are set on the admin-service:

```bash
gcloud run services describe admin-service \
  --project=PROJECT_ID --region=us-central1 \
  --format="value(spec.template.spec.containers[0].env)"
```

Required env vars: `USER_SERVICE_URL`, `HEALTH_SERVICE_URL`, `COACHING_SERVICE_URL`, `CHAT_SERVICE_URL`, `VOICE_SERVICE_URL`, `ML_PREDICTION_SERVICE_URL`, `KNOWLEDGE_SERVICE_URL`, `RULES_SERVICE_URL`.

**502 Bad Gateway on specific endpoints**

- Check that the target service is running: `gcloud run services list --project=PROJECT_ID --region=us-central1`
- Check service logs: `gcloud logging read "resource.type=cloud_run_revision AND resource.labels.service_name=SERVICE_NAME" --project=PROJECT_ID --limit=20`
- Common cause: missing database tables. Run pending migrations.

**Database migration issues**

Check current migration version:

```bash
# Via Cloud SQL Proxy
psql -h 127.0.0.1 -p 5433 -U fitness_coach_user -d fitness_coach \
  -c "SELECT version_num FROM alembic_version"
```

Run migrations using the migration script or Alembic directly:

```bash
DATABASE_PASSWORD=$(gcloud secrets versions access latest \
  --secret=database-password --project=PROJECT_ID) \
  alembic upgrade head
```

**Voice features not working**

- Ensure the browser has microphone permissions enabled.
- Voice Service requires Google Cloud Speech-to-Text and Text-to-Speech APIs to be enabled on the project.
- Check voice-service logs for API quota or permission errors.

---

## Quick Reference

| Resource | URL |
|----------|-----|
| Web App | https://ai-fitness-coach-prod.web.app |
| API Gateway | https://api-gateway-yjrdr7yzwa-uc.a.run.app |
| API Health Check | https://api-gateway-yjrdr7yzwa-uc.a.run.app/health |
| GCP Console | https://console.cloud.google.com/run?project=ai-fitness-coach-prod |
| Firebase Console | https://console.firebase.google.com/project/ai-fitness-coach-prod |

| Local Dev Resource | URL |
|--------------------|-----|
| Web App | http://localhost:3001 |
| Firebase Emulator UI | http://localhost:9099 |
| pgAdmin | http://localhost:5050 |
| API Gateway | http://localhost:8080 |
