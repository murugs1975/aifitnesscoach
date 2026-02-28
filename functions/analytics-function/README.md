# Analytics Function

## Overview

The Analytics Function is a Google Cloud Function designed to process analytics events from the AI Fitness Coach application. It receives events via Pub/Sub, validates and transforms them, and stores aggregated metrics in BigQuery for analysis and reporting.

## Key Features

- **Event Processing**: Consumes analytics events from Pub/Sub topic
- **Data Validation**: Validates incoming event schemas before processing
- **Metrics Aggregation**: Transforms raw events into aggregated metrics
- **BigQuery Integration**: Stores processed data in BigQuery for analytics

## Architecture

```
[Application] --> [Pub/Sub: analytics-events] --> [Analytics Function] --> [BigQuery]
```

## Trigger Configuration

| Property | Value |
|----------|-------|
| Trigger Type | Pub/Sub |
| Topic Name | `analytics-events` |
| Delivery | Push |

## Runtime Configuration

| Property | Value |
|----------|-------|
| Runtime | Python 3.11 |
| Memory | 512 MB |
| Timeout | 300 seconds |
| Max Instances | 100 (configurable) |
| Min Instances | 0 |

## Event Types Supported

- `user_session` - User session start/end events
- `chat_interaction` - AI chat interactions
- `workout_logged` - Workout completion events
- `feature_usage` - Feature usage tracking

## Project Structure

```
analytics-function/
├── src/
│   └── main.py          # Cloud Function entry point
├── tests/
│   └── test_main.py     # Unit tests
├── docs/
│   ├── REQUIREMENTS.md  # Detailed requirements
│   └── bigquery-schemas.md  # BigQuery table definitions
├── config/
│   └── README.md        # Environment variables
├── requirements.txt     # Python dependencies
├── deploy.sh           # Deployment script
└── README.md           # This file
```

## Quick Start

### Prerequisites

- Google Cloud SDK installed and configured
- Python 3.11+
- Access to Google Cloud project with BigQuery and Pub/Sub enabled

### Local Development

```bash
# Install dependencies
pip install -r requirements.txt

# Run tests
python -m pytest tests/

# Run locally with Functions Framework
functions-framework --target=process_analytics_event --debug
```

### Deployment

```bash
# Deploy to Google Cloud Functions
./deploy.sh
```

## Environment Variables

See `config/README.md` for required environment variables.

## Documentation

- [Requirements](docs/REQUIREMENTS.md) - Detailed functional requirements
- [BigQuery Schemas](docs/bigquery-schemas.md) - Table definitions and schemas

## License

Proprietary - AI Fitness Coach
