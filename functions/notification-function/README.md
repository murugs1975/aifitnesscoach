# Notification Function

## Overview

The Notification Function is a Google Cloud Function responsible for sending push notifications and email notifications to users of the AI Fitness Coach application. It handles various notification types including workout reminders, meal reminders, achievement alerts, and weekly progress reports.

### Notification Channels

1. **Push Notifications** - Delivered via Firebase Cloud Messaging (FCM) to mobile devices
2. **Email Notifications** - Sent through SendGrid email delivery service

## Trigger

- **Type**: Pub/Sub
- **Topic**: `notifications`
- **Message Format**: JSON payload containing notification type, recipient, and content

## Runtime Configuration

| Setting | Value |
|---------|-------|
| Runtime | Python 3.11 |
| Memory | 256 MB |
| Timeout | 60 seconds |
| Region | (configure based on deployment) |

## Architecture

```
Pub/Sub Topic (notifications)
         │
         ▼
  Notification Function
         │
    ┌────┴────┐
    ▼         ▼
   FCM    SendGrid
  (Push)  (Email)
```

## Local Development

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Set up environment variables (see `config/README.md`)

3. Run tests:
   ```bash
   pytest tests/
   ```

## Deployment

Use the provided deployment script:

```bash
./deploy.sh
```

Or deploy manually with gcloud:

```bash
gcloud functions deploy notification-function \
  --gen2 \
  --runtime=python311 \
  --region=us-central1 \
  --source=. \
  --entry-point=handle_notification \
  --trigger-topic=notifications \
  --memory=256MB \
  --timeout=60s
```

## Project Structure

```
notification-function/
├── README.md
├── requirements.txt
├── deploy.sh
├── src/
│   └── main.py
├── tests/
│   └── (test files)
├── docs/
│   └── REQUIREMENTS.md
└── config/
    └── README.md
```

## Related Documentation

- [Requirements Documentation](docs/REQUIREMENTS.md)
- [Configuration Guide](config/README.md)
