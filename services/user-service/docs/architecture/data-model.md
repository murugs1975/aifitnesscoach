# User Service Data Model

This document describes the PostgreSQL tables and data structures used by the User Service.

## Overview

The User Service manages user profiles, preferences, and connected device information. It uses PostgreSQL as the primary database with the following table structure.

---

## PostgreSQL Tables

### users/{userId}

The main collection storing user profile information.

#### Schema

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | `string` | Yes | Unique user identifier (matches Firebase Auth UID) |
| `email` | `string` | Yes | User's email address |
| `displayName` | `string` | Yes | User's display name |
| `photoUrl` | `string` | No | URL to user's profile photo |
| `dateOfBirth` | `timestamp` | No | User's date of birth |
| `gender` | `string` | No | User's gender (`male`, `female`, `other`, `prefer_not_to_say`) |
| `height` | `number` | No | User's height in centimeters |
| `weight` | `number` | No | User's weight in kilograms |
| `fitnessLevel` | `string` | No | Current fitness level (`beginner`, `intermediate`, `advanced`, `athlete`) |
| `fitnessGoals` | `array<string>` | No | List of fitness goals (`weight_loss`, `muscle_gain`, `endurance`, `flexibility`, `general_health`) |
| `createdAt` | `timestamp` | Yes | Account creation timestamp |
| `updatedAt` | `timestamp` | Yes | Last profile update timestamp |
| `isActive` | `boolean` | Yes | Whether the account is active |

#### Example Document

```json
{
  "id": "user_abc123",
  "email": "john.doe@example.com",
  "displayName": "John Doe",
  "photoUrl": "https://storage.googleapis.com/ai-fitness-coach/avatars/user_abc123.jpg",
  "dateOfBirth": "1990-05-15T00:00:00Z",
  "gender": "male",
  "height": 180,
  "weight": 75.5,
  "fitnessLevel": "intermediate",
  "fitnessGoals": ["muscle_gain", "endurance"],
  "createdAt": "2024-01-15T10:30:00Z",
  "updatedAt": "2024-02-01T14:22:00Z",
  "isActive": true
}
```

---

### users/{userId}/preferences

Subcollection storing user preferences. This is a single-document subcollection using the document ID `settings`.

#### Schema

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `notifications` | `object` | Yes | Notification preferences |
| `notifications.push` | `boolean` | Yes | Enable push notifications |
| `notifications.email` | `boolean` | Yes | Enable email notifications |
| `notifications.workoutReminders` | `boolean` | Yes | Enable workout reminder notifications |
| `notifications.mealReminders` | `boolean` | Yes | Enable meal reminder notifications |
| `privacy` | `object` | Yes | Privacy settings |
| `privacy.shareProgress` | `boolean` | Yes | Allow sharing progress with friends/coaches |
| `privacy.allowAnalytics` | `boolean` | Yes | Allow anonymous analytics collection |
| `display` | `object` | Yes | Display preferences |
| `display.units` | `string` | Yes | Measurement units (`metric`, `imperial`) |
| `display.timezone` | `string` | Yes | User's timezone (IANA format) |
| `display.language` | `string` | Yes | Preferred language (ISO 639-1 code) |

#### Example Document

```json
{
  "notifications": {
    "push": true,
    "email": true,
    "workoutReminders": true,
    "mealReminders": false
  },
  "privacy": {
    "shareProgress": true,
    "allowAnalytics": true
  },
  "display": {
    "units": "metric",
    "timezone": "America/New_York",
    "language": "en"
  }
}
```

---

### users/{userId}/devices/{deviceId}

Subcollection storing connected fitness device information.

#### Schema

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `provider` | `string` | Yes | Device provider (`fitbit`, `garmin`, `apple_health`, `google_fit`, `withings`, `oura`) |
| `accessToken` | `string` | Yes | OAuth access token (encrypted) |
| `refreshToken` | `string` | No | OAuth refresh token (encrypted) |
| `tokenExpiresAt` | `timestamp` | No | Token expiration timestamp |
| `connectedAt` | `timestamp` | Yes | When the device was connected |
| `lastSyncAt` | `timestamp` | No | Last successful data sync timestamp |
| `isActive` | `boolean` | Yes | Whether the device connection is active |
| `deviceInfo` | `object` | No | Additional device metadata |
| `deviceInfo.model` | `string` | No | Device model name |
| `deviceInfo.firmware` | `string` | No | Device firmware version |

#### Example Document

```json
{
  "provider": "fitbit",
  "accessToken": "encrypted_token_abc123...",
  "refreshToken": "encrypted_refresh_xyz789...",
  "tokenExpiresAt": "2024-02-15T10:30:00Z",
  "connectedAt": "2024-01-20T08:00:00Z",
  "lastSyncAt": "2024-02-01T06:30:00Z",
  "isActive": true,
  "deviceInfo": {
    "model": "Fitbit Charge 5",
    "firmware": "1.171.50"
  }
}
```

---

## Indexes

### Composite Indexes

| Collection | Fields | Order | Purpose |
|------------|--------|-------|---------|
| `users` | `isActive`, `createdAt` | ASC, DESC | Query active users sorted by creation date |
| `users` | `fitnessLevel`, `fitnessGoals` | ASC, ARRAY_CONTAINS | Filter users by fitness criteria |
| `users/{userId}/devices` | `provider`, `isActive` | ASC, ASC | Find active devices by provider |

### Single Field Indexes

| Collection | Field | Purpose |
|------------|-------|---------|
| `users` | `email` | Lookup user by email |
| `users` | `isActive` | Filter active/inactive users |
| `users/{userId}/devices` | `lastSyncAt` | Order devices by sync time |

---

## Access Control

> **Note:** Access control is handled at the application level via FastAPI middleware and Firebase Auth JWT verification. Row-level security is enforced by the service layer, which validates that the authenticated user can only access their own data. Admin endpoints are restricted via Firebase custom claims checked in middleware.

---

## Data Validation Rules

### User Profile
- `email` must be a valid email format
- `height` must be between 50 and 300 (cm)
- `weight` must be between 20 and 500 (kg)
- `fitnessLevel` must be one of: `beginner`, `intermediate`, `advanced`, `athlete`
- `fitnessGoals` array maximum length: 5

### Preferences
- `display.timezone` must be a valid IANA timezone
- `display.language` must be a valid ISO 639-1 code
- `display.units` must be `metric` or `imperial`

### Devices
- `provider` must be a supported provider
- `accessToken` and `refreshToken` must be encrypted before storage
- Maximum 10 devices per user

---

## Related Services

- **Health Service**: Reads user preferences for data sync intervals
- **Coaching Service**: Reads user fitness level and goals for personalized plans
- **Chat Service**: Reads user display name for conversation context
- **ML Prediction Service**: Reads user profile for personalized predictions
