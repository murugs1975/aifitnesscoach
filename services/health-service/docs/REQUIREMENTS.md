# Health Data Service - Requirements Specification

## Document Information

| Property | Value |
|----------|-------|
| Service | Health Data Service |
| Version | 1.0.0 |
| Last Updated | 2024-01-15 |
| Status | Draft |

---

## 1. Features

### F-001: Fitbit Integration

**Priority**: High
**Status**: Planned

**Description**:
Enable users to connect their Fitbit accounts via OAuth 2.0 and automatically sync health data including steps, heart rate, sleep, and activity data.

**Acceptance Criteria**:
- Users can initiate Fitbit OAuth flow from the mobile app
- System securely stores OAuth tokens with encryption
- Automatic token refresh before expiration
- Sync frequency: Every 15 minutes for active users
- Support for Fitbit Web API v1.2

**Data Points Collected**:
- Daily steps and distance
- Heart rate (resting and intraday)
- Sleep stages and duration
- Active minutes and calories burned
- Workout activities

---

### F-002: Apple Watch Integration

**Priority**: High
**Status**: Planned

**Description**:
Enable users to sync health data from Apple Health via the mobile app. Data is collected through the iOS app and forwarded to this service.

**Acceptance Criteria**:
- iOS app requests HealthKit permissions
- Data forwarded to service via secure API
- Support for all major HealthKit data types
- Background sync when app is not active

**Data Points Collected**:
- Steps and walking/running distance
- Heart rate and HRV
- Sleep analysis
- Workouts and exercise minutes
- Stand hours and move calories

---

### F-003: Google Fit Integration

**Priority**: Medium
**Status**: Planned

**Description**:
Enable users to connect their Google Fit accounts via OAuth 2.0 and sync fitness and health data.

**Acceptance Criteria**:
- OAuth 2.0 flow with Google Fit API
- Support for Fitness REST API v1
- Automatic data sync every 30 minutes
- Handle Google's data aggregation buckets

**Data Points Collected**:
- Steps and distance
- Calories expended
- Heart rate points
- Sleep sessions
- Workout sessions

---

### F-004: Manual Data Entry

**Priority**: High
**Status**: Planned

**Description**:
Allow users to manually log health metrics that cannot be captured automatically, such as blood pressure, weight, body measurements, and mood.

**Acceptance Criteria**:
- API endpoint for manual metric submission
- Validation of metric values (reasonable ranges)
- Support for backdated entries
- Conflict resolution with synced data
- Edit and delete capabilities

**Supported Manual Metrics**:
- Weight and body fat percentage
- Blood pressure (systolic/diastolic)
- Blood glucose
- Body measurements (waist, chest, etc.)
- Mood and energy levels
- Custom workout logs

---

### F-005: Real-time Sync

**Priority**: Medium
**Status**: Planned

**Description**:
Provide near real-time synchronization of health data from connected devices using webhooks and push notifications where available.

**Acceptance Criteria**:
- Fitbit webhook subscription for instant updates
- Polling fallback for platforms without webhooks
- Maximum sync delay: 5 minutes
- Handle rate limits gracefully
- Retry mechanism for failed syncs

**Sync Strategy**:
| Platform | Method | Frequency |
|----------|--------|-----------|
| Fitbit | Webhook + Polling | Real-time + 15 min backup |
| Apple Watch | App Push | On app open + background |
| Google Fit | Polling | Every 30 minutes |

---

### F-006: Historical Data Import

**Priority**: Medium
**Status**: Planned

**Description**:
When a user first connects a device, import their historical health data to provide context for AI recommendations.

**Acceptance Criteria**:
- Import up to 1 year of historical data
- Background processing to avoid blocking
- Progress indication for user
- Handle large data volumes efficiently
- Deduplicate with existing data

**Import Limits**:
| Data Type | History Depth | Granularity |
|-----------|---------------|-------------|
| Steps | 1 year | Daily |
| Heart Rate | 90 days | Hourly average |
| Sleep | 1 year | Per session |
| Workouts | 1 year | Per session |
| Weight | 1 year | Per entry |

---

## 2. Data Models

### HealthMetric

Primary model for storing individual health data points.

```python
class HealthMetric:
    id: str                    # Unique identifier (UUID)
    user_id: str               # Reference to user
    metric_type: MetricType    # Type of health metric
    value: float               # Numeric value
    unit: str                  # Unit of measurement
    timestamp: datetime        # When the metric was recorded
    source: DataSource         # Where the data came from
    source_id: str | None      # External ID from source platform
    metadata: dict | None      # Additional context
    created_at: datetime       # When record was created
    updated_at: datetime       # Last modification time
```

**MetricType Enum**:
- `STEPS` - Daily step count
- `HEART_RATE` - Heart rate in BPM
- `HEART_RATE_RESTING` - Resting heart rate
- `HEART_RATE_VARIABILITY` - HRV in ms
- `SLEEP_DURATION` - Total sleep in minutes
- `SLEEP_DEEP` - Deep sleep minutes
- `SLEEP_LIGHT` - Light sleep minutes
- `SLEEP_REM` - REM sleep minutes
- `CALORIES_ACTIVE` - Active calories burned
- `CALORIES_TOTAL` - Total calories burned
- `DISTANCE` - Distance in meters
- `WEIGHT` - Body weight in kg
- `BODY_FAT` - Body fat percentage
- `BLOOD_PRESSURE_SYSTOLIC` - Systolic BP in mmHg
- `BLOOD_PRESSURE_DIASTOLIC` - Diastolic BP in mmHg
- `BLOOD_GLUCOSE` - Blood glucose in mg/dL
- `WORKOUT` - Workout session
- `MOOD` - Mood rating (1-10)
- `ENERGY` - Energy level (1-10)

**DataSource Enum**:
- `FITBIT` - Fitbit devices
- `APPLE_WATCH` - Apple Watch via HealthKit
- `GOOGLE_FIT` - Google Fit
- `MANUAL` - User manual entry
- `IMPORTED` - Bulk import

---

### SyncStatus

Tracks synchronization state for each connected device.

```python
class SyncStatus:
    id: str                    # Unique identifier
    user_id: str               # Reference to user
    platform: DataSource       # Platform being synced
    status: SyncState          # Current sync state
    last_sync_at: datetime     # Last successful sync
    last_sync_cursor: str      # Pagination cursor for incremental sync
    next_sync_at: datetime     # Scheduled next sync
    error_count: int           # Consecutive error count
    last_error: str | None     # Last error message
    metrics_synced: int        # Total metrics synced
    created_at: datetime
    updated_at: datetime
```

**SyncState Enum**:
- `CONNECTED` - Device connected, syncing normally
- `SYNCING` - Sync in progress
- `ERROR` - Sync failed, will retry
- `DISCONNECTED` - User disconnected device
- `TOKEN_EXPIRED` - OAuth token expired, needs reauth
- `RATE_LIMITED` - Temporarily rate limited

---

### DeviceData

Stores OAuth credentials and device information.

```python
class DeviceData:
    id: str                    # Unique identifier
    user_id: str               # Reference to user
    platform: DataSource       # Platform type
    device_name: str | None    # Device display name
    device_id: str | None      # Platform-specific device ID
    access_token: str          # Encrypted OAuth access token
    refresh_token: str         # Encrypted OAuth refresh token
    token_expires_at: datetime # Token expiration time
    scopes: list[str]          # Granted OAuth scopes
    webhook_id: str | None     # Webhook subscription ID
    is_active: bool            # Whether device is active
    connected_at: datetime     # When device was connected
    last_used_at: datetime     # Last data received
    created_at: datetime
    updated_at: datetime
```

---

## 3. API Endpoints

### Health Metrics Endpoints

#### GET /health/{user_id}/metrics

Retrieve health metrics for a user with filtering options.

**Query Parameters**:
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `start_date` | date | No | Start of date range (default: 7 days ago) |
| `end_date` | date | No | End of date range (default: today) |
| `metric_type` | string | No | Filter by metric type |
| `source` | string | No | Filter by data source |
| `limit` | int | No | Max results (default: 100, max: 1000) |
| `offset` | int | No | Pagination offset |

**Response**: `200 OK`
```json
{
  "metrics": [...],
  "total": 150,
  "limit": 100,
  "offset": 0
}
```

---

#### POST /health/{user_id}/metrics

Manually add a health metric.

**Request Body**:
```json
{
  "metric_type": "WEIGHT",
  "value": 75.5,
  "unit": "kg",
  "timestamp": "2024-01-15T08:00:00Z",
  "metadata": {
    "note": "Morning weight"
  }
}
```

**Response**: `201 Created`

---

#### POST /health/{user_id}/sync

Trigger an immediate sync for connected devices.

**Request Body**:
```json
{
  "platform": "FITBIT",
  "full_sync": false
}
```

**Response**: `202 Accepted`
```json
{
  "sync_id": "sync_abc123",
  "status": "STARTED",
  "estimated_completion": "2024-01-15T10:05:00Z"
}
```

---

#### GET /health/{user_id}/summary

Get aggregated health summary for a time period.

**Query Parameters**:
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `period` | string | No | `daily`, `weekly`, `monthly` (default: daily) |
| `date` | date | No | Date for summary (default: today) |

**Response**: `200 OK`
```json
{
  "period": "daily",
  "date": "2024-01-15",
  "steps": {
    "total": 8542,
    "goal": 10000,
    "goal_percentage": 85.4
  },
  "calories": {
    "active": 450,
    "total": 2150
  },
  "sleep": {
    "duration_minutes": 420,
    "quality_score": 78
  },
  "heart_rate": {
    "resting": 62,
    "average": 75,
    "max": 145
  },
  "workouts": [
    {
      "type": "Running",
      "duration_minutes": 35,
      "calories": 320
    }
  ]
}
```

---

#### GET /health/{user_id}/trends

Get health trends over time for analysis.

**Query Parameters**:
| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `metric_type` | string | Yes | Metric to analyze |
| `period` | string | No | `7d`, `30d`, `90d`, `1y` (default: 30d) |
| `aggregation` | string | No | `daily`, `weekly` (default: daily) |

**Response**: `200 OK`
```json
{
  "metric_type": "STEPS",
  "period": "30d",
  "aggregation": "daily",
  "data_points": [
    {"date": "2024-01-01", "value": 8500, "average": 8200},
    {"date": "2024-01-02", "value": 9200, "average": 8250}
  ],
  "statistics": {
    "average": 8450,
    "min": 3200,
    "max": 15000,
    "trend": "increasing",
    "trend_percentage": 5.2
  }
}
```

---

### OAuth Callback Endpoints

#### GET /callback/fitbit

Handle Fitbit OAuth callback.

**Query Parameters**:
| Parameter | Type | Description |
|-----------|------|-------------|
| `code` | string | Authorization code |
| `state` | string | CSRF state token |

**Response**: Redirect to app with success/error status

---

#### GET /callback/google-fit

Handle Google Fit OAuth callback.

**Query Parameters**:
| Parameter | Type | Description |
|-----------|------|-------------|
| `code` | string | Authorization code |
| `state` | string | CSRF state token |

**Response**: Redirect to app with success/error status

---

## 4. Non-Functional Requirements

### Performance
- API response time < 200ms for metric queries
- Sync processing < 30 seconds for daily data
- Support 10,000 concurrent users

### Security
- OAuth tokens encrypted at rest (AES-256)
- All API calls over HTTPS
- Rate limiting: 100 requests/minute per user
- Audit logging for all data access

### Reliability
- 99.9% uptime SLA
- Automatic retry for failed syncs
- Graceful degradation when external APIs unavailable

### Data Retention
- Raw metrics: 2 years
- Aggregated summaries: 5 years
- Deleted upon user account deletion

---

## 5. Dependencies

### External Services
- Fitbit Web API v1.2
- Google Fit REST API v1
- PostgreSQL
- Redis (optional)

### Internal Services
- User Service - User authentication and profile data
- Notification Service - Sync status notifications

---

## 6. Future Considerations

- Garmin Connect integration
- Samsung Health integration
- Whoop integration
- Oura Ring integration
- Custom webhook for third-party apps
- Data export (CSV, JSON)
- FHIR compliance for healthcare integration
