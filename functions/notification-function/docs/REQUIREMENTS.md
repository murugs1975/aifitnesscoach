# Notification Function Requirements

## Notification Types

### 1. Workout Reminders

Remind users about scheduled workouts.

**Trigger Conditions:**
- Scheduled workout approaching (configurable lead time, default 30 minutes)
- Missed workout follow-up
- Workout streak maintenance alerts

**Payload Schema:**
```json
{
  "type": "workout_reminder",
  "user_id": "string",
  "channels": ["push", "email"],
  "data": {
    "workout_id": "string",
    "workout_name": "string",
    "scheduled_time": "ISO8601 datetime",
    "duration_minutes": "integer",
    "reminder_type": "upcoming|missed|streak"
  }
}
```

### 2. Meal Reminders

Notify users about meal times and nutrition tracking.

**Trigger Conditions:**
- Meal time reminders (breakfast, lunch, dinner, snacks)
- Nutrition logging reminders
- Hydration reminders

**Payload Schema:**
```json
{
  "type": "meal_reminder",
  "user_id": "string",
  "channels": ["push"],
  "data": {
    "meal_type": "breakfast|lunch|dinner|snack",
    "scheduled_time": "ISO8601 datetime",
    "suggested_calories": "integer",
    "meal_plan_id": "string (optional)"
  }
}
```

### 3. Achievement Alerts

Celebrate user milestones and achievements.

**Trigger Conditions:**
- New badge earned
- Personal record achieved
- Goal completed
- Streak milestones (7 days, 30 days, etc.)

**Payload Schema:**
```json
{
  "type": "achievement_alert",
  "user_id": "string",
  "channels": ["push", "email"],
  "data": {
    "achievement_id": "string",
    "achievement_name": "string",
    "achievement_type": "badge|record|goal|streak",
    "description": "string",
    "earned_at": "ISO8601 datetime",
    "badge_image_url": "string (optional)"
  }
}
```

### 4. Weekly Reports

Send comprehensive weekly progress summaries.

**Trigger Conditions:**
- Weekly scheduled report (configurable day/time)
- End of fitness program week

**Payload Schema:**
```json
{
  "type": "weekly_report",
  "user_id": "string",
  "channels": ["email"],
  "data": {
    "report_id": "string",
    "week_start": "ISO8601 date",
    "week_end": "ISO8601 date",
    "summary": {
      "workouts_completed": "integer",
      "total_workout_minutes": "integer",
      "calories_burned": "integer",
      "goals_achieved": "integer",
      "streak_days": "integer"
    },
    "highlights": ["string"],
    "recommendations": ["string"]
  }
}
```

## Integration Requirements

### Firebase Cloud Messaging (FCM)

**Purpose:** Deliver push notifications to mobile devices (iOS and Android)

**Requirements:**
- Firebase Admin SDK initialized with service account credentials
- Device tokens stored and managed per user
- Support for notification and data messages
- Topic-based messaging for broadcast notifications
- Token refresh handling

**FCM Message Structure:**
```python
message = messaging.Message(
    notification=messaging.Notification(
        title="Notification Title",
        body="Notification body text",
        image="https://example.com/image.png"  # optional
    ),
    data={
        "type": "notification_type",
        "action_url": "app://path/to/action",
        "payload": "additional_data"
    },
    token="device_fcm_token",
    android=messaging.AndroidConfig(
        priority="high",
        notification=messaging.AndroidNotification(
            click_action="OPEN_ACTIVITY"
        )
    ),
    apns=messaging.APNSConfig(
        payload=messaging.APNSPayload(
            aps=messaging.Aps(badge=1, sound="default")
        )
    )
)
```

### SendGrid Email Integration

**Purpose:** Send transactional emails for notifications requiring detailed content

**Requirements:**
- SendGrid API key configuration
- Dynamic email templates for each notification type
- Personalization support
- Unsubscribe link management
- Email tracking (opens, clicks)

**Template IDs Required:**
| Notification Type | Template Purpose |
|------------------|------------------|
| workout_reminder | Workout reminder with details |
| achievement_alert | Achievement celebration email |
| weekly_report | Weekly summary with stats and charts |

**Email Structure:**
```python
message = Mail(
    from_email=Email("notifications@aifitnesscoach.com", "AI Fitness Coach"),
    to_emails=To(user_email, user_name),
    subject="Dynamic subject",
    html_content="<html>...</html>"  # or use template
)
message.template_id = "d-template_id"
message.dynamic_template_data = {
    "user_name": "string",
    "notification_data": {}
}
```

## Common Payload Wrapper

All notifications follow this wrapper structure:

```json
{
  "type": "string (notification type)",
  "user_id": "string (required)",
  "channels": ["push", "email"],
  "priority": "high|normal|low",
  "data": {
    // Type-specific payload
  },
  "metadata": {
    "correlation_id": "string",
    "timestamp": "ISO8601 datetime",
    "source": "string (originating service)"
  }
}
```

## Error Handling Requirements

1. **Invalid Token Handling:** Remove stale FCM tokens from user records
2. **Rate Limiting:** Respect FCM and SendGrid rate limits
3. **Retry Logic:** Implement exponential backoff for transient failures
4. **Dead Letter Queue:** Route failed notifications for manual review
5. **Logging:** Comprehensive logging for debugging and monitoring

## Security Requirements

1. Service account credentials stored securely (Secret Manager)
2. User notification preferences respected
3. PII handling compliant with privacy policies
4. Audit logging for all notifications sent
