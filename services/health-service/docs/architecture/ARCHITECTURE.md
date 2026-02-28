# Health Service Architecture

## Overview

The Health Service is responsible for integrating with wearable devices and health platforms to collect, process, and store user health metrics. It provides a unified interface for accessing health data from multiple providers including Fitbit, Apple Health, and Google Fit.

### Key Responsibilities
- Wearable device integration and data synchronization
- Health metrics collection and normalization
- OAuth flow management for device connections
- Health data aggregation and summary generation
- Real-time and batch data sync support

## Component Diagram

```
+-------------------------------------------------------------------------+
|                           Health Service                                 |
+-------------------------------------------------------------------------+
|                                                                          |
|  +---------------------------+    +--------------------------------+    |
|  |        API Layer          |    |         Middleware             |    |
|  +---------------------------+    +--------------------------------+    |
|  | - /health-metrics/*       |    | - Auth Middleware              |    |
|  | - /devices/*              |    | - OAuth State Validation       |    |
|  | - /sync/*                 |    | - Rate Limiting                |    |
|  | - /summaries/*            |    | - Request Validation           |    |
|  | - /oauth/callback/*       |    +--------------------------------+    |
|  +-----------+---------------+                                          |
|              |                                                           |
|              v                                                           |
|  +---------------------------------------------------------------------+|
|  |                        Service Layer                                 ||
|  +---------------------------------------------------------------------+|
|  | +-------------------+ +--------------------+ +--------------------+ ||
|  | | HealthMetricsSvc  | | DeviceConnectionSvc| | SyncService        | ||
|  | +-------------------+ +--------------------+ +--------------------+ ||
|  | | - getMetrics()    | | - connect()        | | - syncAll()        | ||
|  | | - storeMetrics()  | | - disconnect()     | | - syncDevice()     | ||
|  | | - aggregate()     | | - listConnections()| | - scheduleSync()   | ||
|  | +-------------------+ +--------------------+ +--------------------+ ||
|  |                                                                      ||
|  | +-------------------+ +--------------------+                         ||
|  | | SummaryService    | | OAuthService       |                         ||
|  | +-------------------+ +--------------------+                         ||
|  | | - getDailySummary | | - initiateOAuth()  |                         ||
|  | | - getWeekly()     | | - handleCallback() |                         ||
|  | | - generateReport()| | - refreshToken()   |                         ||
|  | +-------------------+ +--------------------+                         ||
|  +---------------------------+------------------------------------------+|
|                              |                                           |
|                              v                                           |
|  +---------------------------------------------------------------------+|
|  |                      Provider Layer                                  ||
|  +---------------------------------------------------------------------+|
|  | +-------------------+ +-------------------+ +-------------------+   ||
|  | | FitbitProvider    | | AppleHealthProv   | | GoogleFitProvider |   ||
|  | +-------------------+ +-------------------+ +-------------------+   ||
|  | | - fetchMetrics()  | | - fetchMetrics()  | | - fetchMetrics()  |   ||
|  | | - authenticate()  | | - authenticate()  | | - authenticate()  |   ||
|  | | - normalizeData() | | - normalizeData() | | - normalizeData() |   ||
|  | +-------------------+ +-------------------+ +-------------------+   ||
|  +---------------------------+------------------------------------------+|
|                              |                                           |
|                              v                                           |
|  +---------------------------------------------------------------------+|
|  |                        Data Layer                                    ||
|  +---------------------------------------------------------------------+|
|  | +---------------------+ +---------------------+ +-----------------+ ||
|  | | HealthMetricsRepo   | | ConnectedDevicesRepo| | SummariesRepo   | ||
|  | +---------------------+ +---------------------+ +-----------------+ ||
|  +---------------------------------------------------------------------+|
|                              |                                           |
+-------------------------------------------------------------------------+
                               |
                               v
+-------------------------------------------------------------------------+
|                       External Services                                  |
+-------------------------------------------------------------------------+
|  +--------------+  +--------------+  +--------------+  +--------------+ |
|  |   Fitbit     |  | Apple Health |  |  Google Fit  |  | PostgreSQL   | |
|  |     API      |  |   HealthKit  |  |     API      |  |              | |
|  +--------------+  +--------------+  +--------------+  +--------------+ |
|  | OAuth 2.0    |  | Device Sync  |  | OAuth 2.0    |  | health_      | |
|  | REST API     |  | via Mobile   |  | REST API     |  |   metrics    | |
|  +--------------+  +--------------+  +--------------+  | health_      | |
|                                                        |   summaries  | |
|  +--------------+  +--------------+                    | connected_   | |
|  | Cloud Tasks  |  |   Pub/Sub    |                    |   devices    | |
|  +--------------+  +--------------+                    +--------------+ |
|  | Scheduled    |  | Event-driven |                                     |
|  | Sync Jobs    |  | Processing   |                                     |
|  +--------------+  +--------------+                                     |
+-------------------------------------------------------------------------+
```

## Key Components

### API Layer
RESTful endpoints for health data access and device management:

| Endpoint Group | Description |
|----------------|-------------|
| `/health-metrics/*` | Health metrics CRUD and queries |
| `/devices/*` | Device connection management |
| `/sync/*` | Manual and scheduled sync operations |
| `/summaries/*` | Aggregated health summaries |
| `/oauth/callback/*` | OAuth callback handlers for each provider |

### Service Layer
Core business logic:

- **HealthMetricsService**: Stores, retrieves, and aggregates health metrics
- **DeviceConnectionService**: Manages device connections and disconnections
- **SyncService**: Orchestrates data synchronization from all providers
- **SummaryService**: Generates daily, weekly, and monthly health summaries
- **OAuthService**: Handles OAuth flows for third-party device connections

### Provider Layer
Device-specific integrations:

- **FitbitProvider**: Fitbit Web API integration
- **AppleHealthProvider**: Apple HealthKit data via mobile app sync
- **GoogleFitProvider**: Google Fit REST API integration

### Data Layer
Repository implementations for PostgreSQL tables.

## Device Providers

### Fitbit Integration
```
+--------+     +--------------+     +-------------+     +-----------+
| Client | --> | Health Svc   | --> | Fitbit API  | --> |PostgreSQL |
+--------+     +--------------+     +-------------+     +-----------+
    |               |                     |                   |
    | 1. Connect    |                     |                   |
    |-------------->|                     |                   |
    |               | 2. OAuth Redirect   |                   |
    |<--------------|                     |                   |
    |               |                     |                   |
    | 3. Auth Code  |                     |                   |
    |-------------->|                     |                   |
    |               | 4. Exchange Token   |                   |
    |               |-------------------->|                   |
    |               |                     |                   |
    |               | 5. Access Token     |                   |
    |               |<--------------------|                   |
    |               |                     |                   |
    |               | 6. Store Connection |                   |
    |               |---------------------------------------->|
    | 7. Success    |                     |                   |
    |<--------------|                     |                   |
```

**Supported Metrics:**
- Steps, distance, floors climbed
- Heart rate (resting, active, zones)
- Sleep (duration, stages, efficiency)
- Activity minutes (light, moderate, vigorous)
- Calories burned
- SpO2 (blood oxygen)

### Apple Health Integration
Apple Health data is synced via the mobile application due to HealthKit's on-device nature:

```
+-------------+     +-------------+     +--------------+     +-----------+
| iOS App     | --> | HealthKit   | --> | Health Svc   | --> |PostgreSQL |
+-------------+     +-------------+     +--------------+     +-----------+
      |                   |                    |                    |
      | 1. Request Auth   |                    |                    |
      |------------------>|                    |                    |
      |                   |                    |                    |
      | 2. User Grants    |                    |                    |
      |<------------------|                    |                    |
      |                   |                    |                    |
      | 3. Read Data      |                    |                    |
      |------------------>|                    |                    |
      |                   |                    |                    |
      | 4. Health Data    |                    |                    |
      |<------------------|                    |                    |
      |                   |                    |                    |
      | 5. Sync to Backend|                    |                    |
      |---------------------------------------->|                    |
      |                   |                    | 6. Store           |
      |                   |                    |------------------->|
      | 7. Confirm        |                    |                    |
      |<----------------------------------------|                    |
```

**Supported Metrics:**
- All Fitbit metrics plus:
- Active energy, basal energy
- Stand hours
- Mindful minutes
- Workout data (type, duration, calories)

### Google Fit Integration
Similar OAuth flow to Fitbit using Google OAuth 2.0.

**Supported Metrics:**
- Steps, distance, calories
- Heart rate, blood pressure
- Sleep data
- Activity segments
- Nutrition data

## Data Sync Architecture

### Sync Types

| Type | Trigger | Description |
|------|---------|-------------|
| **Real-time** | Webhook/Push | Immediate sync when data changes (Fitbit subscriptions) |
| **Scheduled** | Cloud Tasks | Periodic sync (every 15 minutes for active users) |
| **Manual** | User Request | On-demand sync triggered by user |
| **Background** | App Lifecycle | Mobile app syncs when opened or backgrounded |

### Sync Flow
```
+----------------+     +----------------+     +----------------+
|  Sync Trigger  | --> | Sync Service   | --> | Provider Layer |
+----------------+     +----------------+     +----------------+
                              |                      |
                              v                      v
                       +--------------+     +----------------+
                       | Data Mapper  |<----| Raw API Data   |
                       +--------------+     +----------------+
                              |
                              v
                       +--------------+
                       | Validator    |
                       +--------------+
                              |
                              v
                       +--------------+     +----------------+
                       | Repository   | --> | PostgreSQL     |
                       +--------------+     +----------------+
                              |
                              v
                       +--------------+     +----------------+
                       | Event Pub    | --> | Pub/Sub        |
                       +--------------+     +----------------+
```

### Data Normalization
All provider data is normalized to a common schema:

```json
{
  "metricType": "heart_rate",
  "value": 72,
  "unit": "bpm",
  "timestamp": "2024-01-15T10:30:00Z",
  "source": "fitbit",
  "deviceId": "device_123",
  "confidence": 0.95,
  "metadata": {
    "rawValue": 72,
    "measurementMethod": "optical"
  }
}
```

## Data Model

### PostgreSQL Tables

#### `health_metrics` Table
```
health_metrics/{metricId}
{
  "id": string,
  "userId": string,
  "metricType": "steps" | "heart_rate" | "sleep" | "calories" | "distance" | "active_minutes" | "spo2" | "hrv",
  "value": number,
  "unit": string,
  "timestamp": timestamp,
  "source": "fitbit" | "apple_health" | "google_fit" | "manual",
  "deviceId": string,
  "confidence": number,
  "metadata": {
    "rawValue": any,
    "measurementMethod": string,
    "additionalData": object
  },
  "createdAt": timestamp,
  "syncedAt": timestamp
}

// Compound indexes for efficient queries:
// - userId + metricType + timestamp
// - userId + source + timestamp
```

#### `health_summaries` Table
```
health_summaries/{summaryId}
{
  "id": string,
  "userId": string,
  "summaryType": "daily" | "weekly" | "monthly",
  "date": string (YYYY-MM-DD),
  "weekNumber": number | null,
  "month": number | null,
  "year": number,
  "metrics": {
    "steps": {
      "total": number,
      "average": number,
      "max": number,
      "min": number,
      "goal": number,
      "goalMet": boolean
    },
    "heartRate": {
      "resting": number,
      "average": number,
      "max": number,
      "min": number,
      "zones": {
        "fatBurn": number,
        "cardio": number,
        "peak": number
      }
    },
    "sleep": {
      "totalMinutes": number,
      "efficiency": number,
      "stages": {
        "deep": number,
        "light": number,
        "rem": number,
        "awake": number
      }
    },
    "calories": {
      "burned": number,
      "active": number,
      "bmr": number
    },
    "activeMinutes": {
      "light": number,
      "moderate": number,
      "vigorous": number
    }
  },
  "sources": string[],
  "completeness": number,
  "generatedAt": timestamp
}
```

#### `connected_devices` Table
```
connected_devices/{connectionId}
{
  "id": string,
  "userId": string,
  "provider": "fitbit" | "apple_health" | "google_fit",
  "providerUserId": string,
  "deviceName": string,
  "deviceModel": string,
  "accessToken": string (encrypted),
  "refreshToken": string (encrypted),
  "tokenExpiresAt": timestamp,
  "scopes": string[],
  "lastSyncAt": timestamp,
  "syncStatus": "active" | "paused" | "error",
  "errorMessage": string | null,
  "connectedAt": timestamp,
  "metadata": {
    "subscriptionId": string,
    "webhookEnabled": boolean
  }
}
```

## OAuth Flow for Device Connections

### OAuth 2.0 Authorization Code Flow
```
+--------+     +--------------+     +------------------+     +--------------+
| Client | --> | Health Svc   | --> | Provider (Fitbit)| --> | PostgreSQL   |
+--------+     +--------------+     +------------------+     +--------------+
    |               |                       |                       |
    | 1. Initiate   |                       |                       |
    |   Connection  |                       |                       |
    |-------------->|                       |                       |
    |               |                       |                       |
    |               | 2. Generate State     |                       |
    |               |   Store in Session    |                       |
    |               |---------------------------------------------->|
    |               |                       |                       |
    | 3. Redirect   |                       |                       |
    |   to Provider |                       |                       |
    |<--------------|                       |                       |
    |               |                       |                       |
    | 4. User       |                       |                       |
    |   Authorizes  |                       |                       |
    |------------------------------>        |                       |
    |               |                       |                       |
    | 5. Callback   |                       |                       |
    |   with Code   |                       |                       |
    |-------------->|                       |                       |
    |               |                       |                       |
    |               | 6. Validate State     |                       |
    |               |<----------------------------------------------|
    |               |                       |                       |
    |               | 7. Exchange Code      |                       |
    |               |   for Tokens          |                       |
    |               |---------------------->|                       |
    |               |                       |                       |
    |               | 8. Access + Refresh   |                       |
    |               |   Tokens              |                       |
    |               |<----------------------|                       |
    |               |                       |                       |
    |               | 9. Store Encrypted    |                       |
    |               |   Tokens              |                       |
    |               |---------------------------------------------->|
    |               |                       |                       |
    |               | 10. Setup Webhook     |                       |
    |               |   Subscription        |                       |
    |               |---------------------->|                       |
    |               |                       |                       |
    | 11. Success   |                       |                       |
    |<--------------|                       |                       |
```

### Token Management
- Access tokens stored encrypted in PostgreSQL
- Refresh tokens used to obtain new access tokens before expiry
- Token refresh scheduled 5 minutes before expiration
- Failed refreshes trigger user notification for re-authorization

## External Integrations

| Integration | Purpose | Protocol |
|-------------|---------|----------|
| Fitbit API | Health metrics from Fitbit devices | OAuth 2.0 + REST |
| Apple HealthKit | Health metrics from Apple devices | Mobile SDK + REST |
| Google Fit API | Health metrics from Google Fit | OAuth 2.0 + REST |
| PostgreSQL | Data persistence | asyncpg |
| Cloud Tasks | Scheduled sync jobs | gRPC |
| Pub/Sub | Event publishing for other services | gRPC |

## Error Handling

### Error Categories
| Code | Category | Description |
|------|----------|-------------|
| `PROVIDER_AUTH_FAILED` | Auth | OAuth token invalid or expired |
| `PROVIDER_RATE_LIMITED` | Rate Limit | Provider API rate limit exceeded |
| `PROVIDER_UNAVAILABLE` | Availability | Provider API temporarily unavailable |
| `SYNC_FAILED` | Sync | Data synchronization failed |
| `INVALID_DATA` | Validation | Received data failed validation |
| `DEVICE_NOT_CONNECTED` | Connection | Device not connected for user |

### Retry Strategy
```
+------------------+     +------------------+     +------------------+
| Initial Request  | --> | Retry Logic      | --> | Success/Failure  |
+------------------+     +------------------+     +------------------+
                               |
                    +----------+----------+
                    |                     |
             +------v------+       +------v------+
             | Exponential |       | Circuit     |
             | Backoff     |       | Breaker     |
             +-------------+       +-------------+
             | 1s, 2s, 4s, |       | Open after  |
             | 8s, max 30s |       | 5 failures  |
             +-------------+       +-------------+
```

### Provider-Specific Handling
- **Fitbit**: Respects `Retry-After` header, handles subscription webhook failures
- **Apple Health**: Handles HealthKit authorization changes
- **Google Fit**: Handles quota exhaustion with exponential backoff

### Error Response Format
```json
{
  "error": {
    "code": "PROVIDER_RATE_LIMITED",
    "message": "Fitbit API rate limit exceeded",
    "provider": "fitbit",
    "retryAfter": 3600,
    "details": {
      "quotaLimit": 150,
      "quotaUsed": 150,
      "quotaResetAt": "2024-01-15T11:00:00Z"
    }
  }
}
```

## Security Considerations

### Token Security
- OAuth tokens encrypted at rest using Cloud KMS
- Tokens never logged or exposed in error messages
- Token rotation enforced on security events

### Data Privacy
- Health data classified as sensitive PII
- Access restricted to data owner and authorized services
- Data retention policies enforced (configurable per user)

### API Security
- All endpoints require authentication
- Provider-specific scopes enforced
- Webhook endpoints validate provider signatures
