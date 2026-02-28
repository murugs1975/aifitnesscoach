# Configuration Guide

## Environment Variables

The Notification Function requires the following environment variables to be configured:

### Required Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `GOOGLE_CLOUD_PROJECT` | GCP Project ID | `ai-fitness-coach-prod` |
| `SENDGRID_API_KEY` | SendGrid API key for email delivery | `SG.xxxxxxxxxxxx` |

### Optional Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `SENDGRID_FROM_EMAIL` | Sender email address | `notifications@aifitnesscoach.com` |
| `SENDGRID_TEMPLATE_WORKOUT_REMINDER` | SendGrid template ID for workout reminders | - |
| `SENDGRID_TEMPLATE_ACHIEVEMENT` | SendGrid template ID for achievement alerts | - |
| `SENDGRID_TEMPLATE_WEEKLY_REPORT` | SendGrid template ID for weekly reports | - |
| `LOG_LEVEL` | Logging level (DEBUG, INFO, WARNING, ERROR) | `INFO` |

## Setting Environment Variables

### Cloud Functions Deployment

Set environment variables during deployment:

```bash
gcloud functions deploy notification-function \
  --set-env-vars SENDGRID_API_KEY=your_api_key,SENDGRID_FROM_EMAIL=notifications@example.com
```

Or use a `.env.yaml` file:

```yaml
SENDGRID_API_KEY: "your_api_key"
SENDGRID_FROM_EMAIL: "notifications@aifitnesscoach.com"
SENDGRID_TEMPLATE_WORKOUT_REMINDER: "d-template_id_1"
SENDGRID_TEMPLATE_ACHIEVEMENT: "d-template_id_2"
SENDGRID_TEMPLATE_WEEKLY_REPORT: "d-template_id_3"
```

Then deploy with:

```bash
gcloud functions deploy notification-function --env-vars-file .env.yaml
```

### Using Secret Manager (Recommended for Production)

For sensitive values like API keys, use Google Cloud Secret Manager:

1. Create secrets:
   ```bash
   echo -n "your_sendgrid_api_key" | gcloud secrets create SENDGRID_API_KEY --data-file=-
   ```

2. Grant access to the function's service account:
   ```bash
   gcloud secrets add-iam-policy-binding SENDGRID_API_KEY \
     --member="serviceAccount:PROJECT_ID@appspot.gserviceaccount.com" \
     --role="roles/secretmanager.secretAccessor"
   ```

3. Reference in deployment:
   ```bash
   gcloud functions deploy notification-function \
     --set-secrets 'SENDGRID_API_KEY=SENDGRID_API_KEY:latest'
   ```

### Local Development

Create a `.env` file in the project root (do not commit to version control):

```bash
# .env file (add to .gitignore)
GOOGLE_CLOUD_PROJECT=ai-fitness-coach-dev
GOOGLE_APPLICATION_CREDENTIALS=/path/to/service-account.json
SENDGRID_API_KEY=your_development_api_key
SENDGRID_FROM_EMAIL=dev-notifications@aifitnesscoach.com
LOG_LEVEL=DEBUG
```

Load environment variables in Python:

```python
from dotenv import load_dotenv
load_dotenv()
```

## Firebase Configuration

The function uses Firebase Admin SDK for FCM. Authentication is handled automatically in Cloud Functions environment.

For local development, set up a service account:

1. Go to Firebase Console > Project Settings > Service Accounts
2. Generate a new private key
3. Set `GOOGLE_APPLICATION_CREDENTIALS` to the path of the downloaded JSON file

## SendGrid Setup

1. Create a SendGrid account at https://sendgrid.com
2. Generate an API key with "Mail Send" permissions
3. Set up domain authentication for better deliverability
4. Create dynamic templates for each notification type

### Template Variables

Each SendGrid template should support these dynamic variables:

**Workout Reminder Template:**
- `{{subject}}` - Email subject
- `{{workout_name}}` - Name of the workout
- `{{scheduled_time}}` - Scheduled workout time
- `{{duration_minutes}}` - Workout duration
- `{{reminder_type}}` - Type of reminder

**Achievement Template:**
- `{{subject}}` - Email subject
- `{{achievement_name}}` - Name of the achievement
- `{{achievement_type}}` - Type (badge, record, goal, streak)
- `{{description}}` - Achievement description
- `{{badge_image_url}}` - Badge image URL (if applicable)

**Weekly Report Template:**
- `{{subject}}` - Email subject
- `{{week_start}}` - Week start date
- `{{week_end}}` - Week end date
- `{{summary.workouts_completed}}` - Number of workouts
- `{{summary.total_workout_minutes}}` - Total minutes
- `{{summary.calories_burned}}` - Calories burned
- `{{highlights}}` - Array of highlights
- `{{recommendations}}` - Array of recommendations

## PostgreSQL Data Structure

The function expects user data in PostgreSQL with the following structure:

```
users/{user_id}
├── email: "user@example.com"
├── fcm_tokens: ["token1", "token2"]
├── notification_preferences: {
│   ├── workout_reminders: true
│   ├── meal_reminders: true
│   ├── achievement_alerts: true
│   ├── weekly_reports: true
│   └── email_enabled: true
│   }
└── ...
```
