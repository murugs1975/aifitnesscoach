# User Service - Requirements Specification

## 1. Overview

The User Service is responsible for managing user profiles, preferences, and device connections within the AI Fitness Coach platform.

## 2. Functional Requirements

### 2.1 User Profile Management

| ID | Requirement | Priority | Status |
|----|-------------|----------|--------|
| USR-001 | Create user profile after Firebase Auth registration | High | Pending |
| USR-002 | Get user profile by user ID | High | Pending |
| USR-003 | Update user profile fields | High | Pending |
| USR-004 | Delete user account (soft delete) | High | Pending |
| USR-005 | Support profile photo upload | Medium | Pending |
| USR-006 | Validate email uniqueness | High | Pending |

### 2.2 User Preferences

| ID | Requirement | Priority | Status |
|----|-------------|----------|--------|
| PRF-001 | Get user preferences | High | Pending |
| PRF-002 | Update notification preferences | High | Pending |
| PRF-003 | Update privacy settings | High | Pending |
| PRF-004 | Update fitness goals | High | Pending |
| PRF-005 | Update measurement units (metric/imperial) | Medium | Pending |
| PRF-006 | Store timezone preference | Medium | Pending |

### 2.3 Device Management

| ID | Requirement | Priority | Status |
|----|-------------|----------|--------|
| DEV-001 | Link wearable device (Fitbit, Apple Watch, Google Fit) | High | Pending |
| DEV-002 | Unlink wearable device | High | Pending |
| DEV-003 | List connected devices | High | Pending |
| DEV-004 | Store OAuth tokens securely | High | Pending |
| DEV-005 | Refresh expired OAuth tokens | High | Pending |

### 2.4 Data Export

| ID | Requirement | Priority | Status |
|----|-------------|----------|--------|
| EXP-001 | Export user data (GDPR compliance) | High | Pending |
| EXP-002 | Generate export in JSON format | Medium | Pending |
| EXP-003 | Notify user when export is ready | Medium | Pending |

## 3. Non-Functional Requirements

### 3.1 Performance

| ID | Requirement | Target |
|----|-------------|--------|
| PERF-001 | API response time (p95) | < 200ms |
| PERF-002 | Concurrent users supported | 1000 |
| PERF-003 | Database read latency | < 50ms |

### 3.2 Security

| ID | Requirement | Priority |
|----|-------------|----------|
| SEC-001 | All endpoints require Firebase Auth JWT | High |
| SEC-002 | Users can only access their own data | High |
| SEC-003 | PII encrypted at rest | High |
| SEC-004 | OAuth tokens encrypted before storage | High |
| SEC-005 | Audit logging for sensitive operations | High |

### 3.3 Scalability

| ID | Requirement | Target |
|----|-------------|--------|
| SCL-001 | Scale to zero when idle | Required |
| SCL-002 | Auto-scale based on request load | Required |
| SCL-003 | Max instances | 10 |

## 4. Data Model

### 4.1 User Profile

```typescript
interface UserProfile {
  id: string;                    // Firebase UID
  email: string;
  displayName: string;
  photoUrl?: string;
  dateOfBirth?: string;          // ISO date
  gender?: 'male' | 'female' | 'other' | 'prefer_not_to_say';
  height?: number;               // in cm
  weight?: number;               // in kg
  fitnessLevel: 'beginner' | 'intermediate' | 'advanced';
  fitnessGoals: string[];
  createdAt: string;             // ISO timestamp
  updatedAt: string;             // ISO timestamp
  isActive: boolean;
  deletedAt?: string;            // For soft delete
}
```

### 4.2 User Preferences

```typescript
interface UserPreferences {
  userId: string;
  notifications: {
    pushEnabled: boolean;
    emailEnabled: boolean;
    workoutReminders: boolean;
    mealReminders: boolean;
    weeklyReport: boolean;
  };
  privacy: {
    shareProgress: boolean;
    allowAnalytics: boolean;
  };
  display: {
    units: 'metric' | 'imperial';
    timezone: string;
    language: string;
  };
  updatedAt: string;
}
```

### 4.3 Connected Device

```typescript
interface ConnectedDevice {
  id: string;
  userId: string;
  provider: 'fitbit' | 'apple_health' | 'google_fit';
  providerUserId: string;
  accessToken: string;           // Encrypted
  refreshToken: string;          // Encrypted
  tokenExpiry: string;
  scopes: string[];
  lastSyncAt?: string;
  isActive: boolean;
  createdAt: string;
  updatedAt: string;
}
```

## 5. API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | /users | Create user profile |
| GET | /users/{id} | Get user profile |
| PUT | /users/{id} | Update user profile |
| DELETE | /users/{id} | Soft delete user |
| GET | /users/{id}/preferences | Get preferences |
| PUT | /users/{id}/preferences | Update preferences |
| GET | /users/{id}/devices | List connected devices |
| POST | /users/{id}/devices | Link new device |
| DELETE | /users/{id}/devices/{deviceId} | Unlink device |
| POST | /users/{id}/export | Request data export |
| GET | /health | Health check |

## 6. Dependencies

### 6.1 Internal Services
- None (User Service is foundational)

### 6.2 External Services
- Firebase Auth (authentication)
- PostgreSQL (database)
- Cloud Storage (profile photos)
- Secret Manager (OAuth tokens)

## 7. Acceptance Criteria

1. All endpoints return appropriate HTTP status codes
2. Error responses follow consistent format
3. All requests are authenticated via Firebase JWT
4. User data isolation is enforced
5. API documentation is auto-generated via OpenAPI
6. Unit test coverage > 80%
7. Integration tests pass in CI/CD pipeline
