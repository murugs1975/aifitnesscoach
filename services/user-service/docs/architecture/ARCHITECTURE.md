# User Service Architecture

## Overview

The User Service is a core backend service responsible for user management, authentication, profile handling, preferences configuration, and device management. It serves as the central identity and user data management system for the AI Fitness Coach platform.

### Key Responsibilities
- User registration and authentication via Firebase Auth
- User profile creation and management
- User preferences storage and retrieval
- Device registration and management
- Session management and token validation

## Component Diagram

```
+------------------------------------------------------------------+
|                         User Service                              |
+------------------------------------------------------------------+
|                                                                    |
|  +------------------------+    +-----------------------------+    |
|  |      API Layer         |    |      Middleware             |    |
|  +------------------------+    +-----------------------------+    |
|  | - /auth/*              |    | - Authentication Middleware |    |
|  | - /users/*             |    | - Request Validation        |    |
|  | - /preferences/*       |    | - Rate Limiting             |    |
|  | - /devices/*           |    | - Error Handling            |    |
|  +----------+-------------+    +-------------+---------------+    |
|             |                                |                     |
|             v                                v                     |
|  +----------------------------------------------------------+    |
|  |                    Service Layer                          |    |
|  +----------------------------------------------------------+    |
|  | +----------------+ +----------------+ +----------------+  |    |
|  | | AuthService    | | UserService    | | DeviceService  |  |    |
|  | +----------------+ +----------------+ +----------------+  |    |
|  | | - login()      | | - createUser() | | - register()   |  |    |
|  | | - logout()     | | - getUser()    | | - unregister() |  |    |
|  | | - refresh()    | | - updateUser() | | - listDevices()|  |    |
|  | | - validate()   | | - deleteUser() | | - syncDevice() |  |    |
|  | +----------------+ +----------------+ +----------------+  |    |
|  |                                                           |    |
|  | +----------------+ +----------------+                     |    |
|  | | PreferencesSvc | | SessionService |                     |    |
|  | +----------------+ +----------------+                     |    |
|  | | - get()        | | - create()     |                     |    |
|  | | - update()     | | - validate()   |                     |    |
|  | | - reset()      | | - refresh()    |                     |    |
|  | +----------------+ +----------------+                     |    |
|  +---------------------------+------------------------------+    |
|                              |                                    |
|                              v                                    |
|  +----------------------------------------------------------+    |
|  |                     Data Layer                            |    |
|  +----------------------------------------------------------+    |
|  | +------------------+  +------------------+                |    |
|  | | UserRepository   |  | DeviceRepository |                |    |
|  | +------------------+  +------------------+                |    |
|  | +------------------+  +------------------+                |    |
|  | | PreferencesRepo  |  | SessionRepository|                |    |
|  | +------------------+  +------------------+                |    |
|  +---------------------------+------------------------------+    |
|                              |                                    |
+------------------------------------------------------------------+
                               |
                               v
+------------------------------------------------------------------+
|                    External Services                              |
+------------------------------------------------------------------+
|  +------------------+        +------------------+                  |
|  |  Firebase Auth   |        |   PostgreSQL     |                  |
|  +------------------+        +------------------+                  |
|  | - User Auth      |        | - users          |                  |
|  | - Token Mgmt     |        | - preferences    |                  |
|  | - OAuth Providers|        | - devices        |                  |
|  +------------------+        +------------------+                  |
+------------------------------------------------------------------+
```

## Key Components

### API Layer
The API layer exposes RESTful endpoints for client applications:

| Endpoint Group | Description |
|----------------|-------------|
| `/auth/*` | Authentication endpoints (login, logout, refresh, register) |
| `/users/*` | User profile CRUD operations |
| `/preferences/*` | User preferences management |
| `/devices/*` | Device registration and management |

### Service Layer
Business logic implementation:

- **AuthService**: Handles authentication flows, token validation, and session management
- **UserService**: Manages user profiles, including creation, updates, and deletion
- **PreferencesService**: Handles user preference storage and retrieval
- **DeviceService**: Manages user device registrations
- **SessionService**: Tracks active sessions and handles session lifecycle

### Data Layer
Repository pattern implementation for data access:

- **UserRepository**: CRUD operations for user documents
- **PreferencesRepository**: User preferences data access
- **DeviceRepository**: Device registration data access
- **SessionRepository**: Session tracking data access

## Data Model

### PostgreSQL Tables

#### `users` Collection
```
users/{userId}
{
  "uid": string,
  "email": string,
  "displayName": string,
  "photoURL": string | null,
  "phoneNumber": string | null,
  "dateOfBirth": timestamp,
  "gender": string,
  "height": number,
  "weight": number,
  "fitnessLevel": string,
  "goals": string[],
  "createdAt": timestamp,
  "updatedAt": timestamp,
  "lastLoginAt": timestamp,
  "isActive": boolean,
  "metadata": {
    "signupSource": string,
    "appVersion": string,
    "platform": string
  }
}
```

#### `preferences` Collection
```
preferences/{userId}
{
  "userId": string,
  "notifications": {
    "pushEnabled": boolean,
    "emailEnabled": boolean,
    "workoutReminders": boolean,
    "dailyTips": boolean,
    "weeklyReports": boolean
  },
  "units": {
    "weight": "kg" | "lbs",
    "height": "cm" | "ft",
    "distance": "km" | "miles"
  },
  "privacy": {
    "shareProgress": boolean,
    "publicProfile": boolean
  },
  "coaching": {
    "voiceEnabled": boolean,
    "coachingStyle": string,
    "preferredLanguage": string
  },
  "updatedAt": timestamp
}
```

#### `devices` Collection
```
devices/{deviceId}
{
  "deviceId": string,
  "userId": string,
  "deviceType": string,
  "deviceName": string,
  "platform": "ios" | "android" | "web",
  "pushToken": string | null,
  "appVersion": string,
  "osVersion": string,
  "lastActiveAt": timestamp,
  "registeredAt": timestamp,
  "isActive": boolean
}
```

## Firebase Auth Integration

### Authentication Flow
```
+--------+     +---------------+     +---------------+     +----------+
| Client | --> | User Service  | --> | Firebase Auth | --> |PostgreSQL|
+--------+     +---------------+     +---------------+     +----------+
    |                |                      |                    |
    | 1. Login       |                      |                    |
    |--------------->|                      |                    |
    |                | 2. Verify Creds      |                    |
    |                |--------------------->|                    |
    |                |                      |                    |
    |                | 3. ID Token          |                    |
    |                |<---------------------|                    |
    |                |                      |                    |
    |                | 4. Get/Create User   |                    |
    |                |------------------------------------------>|
    |                |                      |                    |
    |                | 5. User Data         |                    |
    |                |<------------------------------------------|
    | 6. Response    |                      |                    |
    |<---------------|                      |                    |
```

### Supported Auth Providers
- Email/Password
- Google OAuth
- Apple Sign-In
- Phone Number (OTP)

### Token Management
- Firebase ID tokens used for authentication
- Custom claims for role-based access
- Token refresh handled automatically
- Session tracking for multi-device support

## External Integrations

| Integration | Purpose | Protocol |
|-------------|---------|----------|
| Firebase Auth | User authentication and identity | Firebase SDK |
| PostgreSQL | Data persistence | asyncpg/psycopg |
| Cloud Functions | Event triggers (user creation, deletion) | Firebase Triggers |

## Error Handling

### Error Categories
| Code Range | Category | Description |
|------------|----------|-------------|
| 400-499 | Client Errors | Invalid requests, authentication failures |
| 500-599 | Server Errors | Internal service failures |

### Common Error Responses
```json
{
  "error": {
    "code": "USER_NOT_FOUND",
    "message": "The requested user does not exist",
    "details": {
      "userId": "abc123"
    }
  }
}
```

### Error Codes
| Code | HTTP Status | Description |
|------|-------------|-------------|
| `AUTH_INVALID_TOKEN` | 401 | Invalid or expired authentication token |
| `AUTH_INSUFFICIENT_PERMISSIONS` | 403 | User lacks required permissions |
| `USER_NOT_FOUND` | 404 | User does not exist |
| `USER_ALREADY_EXISTS` | 409 | User with email already exists |
| `VALIDATION_ERROR` | 400 | Request validation failed |
| `DEVICE_NOT_FOUND` | 404 | Device not registered |
| `RATE_LIMIT_EXCEEDED` | 429 | Too many requests |

### Retry Strategy
- Exponential backoff for transient failures
- Maximum 3 retries for database operations
- Circuit breaker pattern for Firebase Auth calls

## Security Considerations

### Authentication
- All endpoints except `/auth/login` and `/auth/register` require valid Firebase ID token
- Token validation performed on every request
- Refresh tokens rotated on use

### Authorization
- Role-based access control (RBAC) implemented via Firebase custom claims
- Users can only access their own data (enforced at service layer)
- Admin endpoints restricted to admin roles

### Data Protection
- Sensitive fields encrypted at rest (Cloud SQL default)
- PII data minimized and access logged
- User deletion triggers cascade cleanup

### Rate Limiting
- Per-user rate limits enforced
- IP-based rate limiting for unauthenticated endpoints
- Configurable limits per endpoint

### Audit Logging
- All authentication events logged
- Profile modifications tracked with timestamps
- Device registrations logged for security monitoring
