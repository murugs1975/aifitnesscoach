# User Service - User Journeys

## Overview

This document describes the user journeys and actions related to the User Service.

---

## Journey 1: New User Registration

### Actors
- End User
- Mobile App
- Firebase Auth
- User Service

### Flow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        NEW USER REGISTRATION                                 │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  User                Mobile App           Firebase Auth      User Service   │
│   │                      │                      │                  │        │
│   │ 1. Enter email/pwd   │                      │                  │        │
│   │─────────────────────▶│                      │                  │        │
│   │                      │                      │                  │        │
│   │                      │ 2. Create account    │                  │        │
│   │                      │─────────────────────▶│                  │        │
│   │                      │                      │                  │        │
│   │                      │ 3. Return JWT token  │                  │        │
│   │                      │◀─────────────────────│                  │        │
│   │                      │                      │                  │        │
│   │                      │ 4. POST /users       │                  │        │
│   │                      │     (with JWT)       │                  │        │
│   │                      │─────────────────────────────────────────▶│        │
│   │                      │                      │                  │        │
│   │                      │                      │                  │        │
│   │                      │ 5. Profile created   │                  │        │
│   │                      │◀─────────────────────────────────────────│        │
│   │                      │                      │                  │        │
│   │ 6. Show onboarding   │                      │                  │        │
│   │◀─────────────────────│                      │                  │        │
│   │                      │                      │                  │        │
│   │ 7. Complete profile  │                      │                  │        │
│   │─────────────────────▶│                      │                  │        │
│   │                      │                      │                  │        │
│   │                      │ 8. PUT /users/{id}   │                  │        │
│   │                      │─────────────────────────────────────────▶│        │
│   │                      │                      │                  │        │
│   │ 9. Ready to use app  │                      │                  │        │
│   │◀─────────────────────│                      │                  │        │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Actions

| Step | Actor | Action | API Call | Expected Result |
|------|-------|--------|----------|-----------------|
| 1 | User | Enter email and password | - | Form submitted |
| 2 | Mobile App | Create Firebase account | Firebase SDK | Account created |
| 3 | Firebase Auth | Return JWT token | - | Token received |
| 4 | Mobile App | Create user profile | POST /users | Profile created |
| 5 | User Service | Store in PostgreSQL | - | 201 Created |
| 6 | Mobile App | Show onboarding screens | - | UI displayed |
| 7 | User | Fill profile details | - | Form submitted |
| 8 | Mobile App | Update profile | PUT /users/{id} | Profile updated |
| 9 | Mobile App | Navigate to dashboard | - | Dashboard shown |

---

## Journey 2: Connect Wearable Device

### Actors
- End User
- Mobile App
- User Service
- Wearable Provider (Fitbit)

### Flow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                      CONNECT WEARABLE DEVICE                                 │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  User          Mobile App       User Service        Fitbit                  │
│   │                │                  │                │                    │
│   │ 1. Tap "Connect Fitbit"          │                │                    │
│   │───────────────▶│                  │                │                    │
│   │                │                  │                │                    │
│   │                │ 2. Get OAuth URL │                │                    │
│   │                │─────────────────▶│                │                    │
│   │                │                  │                │                    │
│   │                │ 3. Return URL    │                │                    │
│   │                │◀─────────────────│                │                    │
│   │                │                  │                │                    │
│   │ 4. Open OAuth browser            │                │                    │
│   │◀───────────────│                  │                │                    │
│   │                │                  │                │                    │
│   │ 5. Login to Fitbit               │                │                    │
│   │────────────────────────────────────────────────────▶│                    │
│   │                │                  │                │                    │
│   │ 6. Authorize app                 │                │                    │
│   │────────────────────────────────────────────────────▶│                    │
│   │                │                  │                │                    │
│   │ 7. Redirect with code            │                │                    │
│   │◀────────────────────────────────────────────────────│                    │
│   │                │                  │                │                    │
│   │                │ 8. POST /devices │                │                    │
│   │                │    (with code)   │                │                    │
│   │                │─────────────────▶│                │                    │
│   │                │                  │                │                    │
│   │                │                  │ 9. Exchange    │                    │
│   │                │                  │    code        │                    │
│   │                │                  │───────────────▶│                    │
│   │                │                  │                │                    │
│   │                │                  │ 10. Return     │                    │
│   │                │                  │     tokens     │                    │
│   │                │                  │◀───────────────│                    │
│   │                │                  │                │                    │
│   │                │ 11. Device linked│                │                    │
│   │                │◀─────────────────│                │                    │
│   │                │                  │                │                    │
│   │ 12. Show success                 │                │                    │
│   │◀───────────────│                  │                │                    │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Actions

| Step | Actor | Action | Expected Result |
|------|-------|--------|-----------------|
| 1 | User | Tap connect button | OAuth flow initiated |
| 2-3 | App → Service | Get OAuth URL | OAuth URL returned |
| 4 | App | Open OAuth browser | Browser opened |
| 5-6 | User | Login & authorize | Authorization granted |
| 7 | Fitbit | Redirect with code | Code received |
| 8-10 | Service | Exchange code for tokens | Tokens stored securely |
| 11-12 | App | Show success | Device listed |

---

## Journey 3: Update User Preferences

### Actors
- End User
- Mobile App
- User Service

### Flow

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                      UPDATE USER PREFERENCES                                 │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  User                    Mobile App                    User Service         │
│   │                          │                              │               │
│   │ 1. Open Settings         │                              │               │
│   │─────────────────────────▶│                              │               │
│   │                          │                              │               │
│   │                          │ 2. GET /users/{id}/preferences               │
│   │                          │─────────────────────────────▶│               │
│   │                          │                              │               │
│   │                          │ 3. Return preferences        │               │
│   │                          │◀─────────────────────────────│               │
│   │                          │                              │               │
│   │ 4. Display current settings                            │               │
│   │◀─────────────────────────│                              │               │
│   │                          │                              │               │
│   │ 5. Toggle notification   │                              │               │
│   │─────────────────────────▶│                              │               │
│   │                          │                              │               │
│   │                          │ 6. PUT /users/{id}/preferences               │
│   │                          │─────────────────────────────▶│               │
│   │                          │                              │               │
│   │                          │ 7. Updated preferences       │               │
│   │                          │◀─────────────────────────────│               │
│   │                          │                              │               │
│   │ 8. Show confirmation     │                              │               │
│   │◀─────────────────────────│                              │               │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Journey 4: Delete Account (GDPR)

### Actors
- End User
- Mobile App
- User Service
- Firebase Auth

### Flow

1. User navigates to account settings
2. User taps "Delete Account"
3. App shows confirmation dialog with warning
4. User confirms deletion
5. App calls DELETE /users/{id}
6. User Service soft-deletes profile (marks as deleted)
7. User Service schedules data purge (30 days)
8. App signs out user
9. App deletes local data
10. User sees confirmation and is returned to login screen

### Data Retention

| Data Type | Immediate | After 30 Days |
|-----------|-----------|---------------|
| Profile | Soft deleted | Hard deleted |
| Preferences | Soft deleted | Hard deleted |
| Health Data | Soft deleted | Hard deleted |
| Conversations | Soft deleted | Hard deleted |
| Device Tokens | Revoked | Purged |
| Audit Logs | Retained | Retained (legal) |

---

## UI States

### Profile Screen States

| State | Condition | User Actions Available |
|-------|-----------|----------------------|
| Loading | Fetching profile | None |
| Loaded | Profile displayed | Edit, Upload Photo |
| Editing | Form in edit mode | Save, Cancel |
| Saving | Submitting changes | None |
| Error | API error | Retry, Go Back |

### Device Connection States

| State | Condition | User Actions Available |
|-------|-----------|----------------------|
| Not Connected | No device linked | Connect Device |
| Connecting | OAuth in progress | Cancel |
| Connected | Device linked | View Details, Disconnect |
| Sync Error | Sync failed | Retry, Reconnect |
| Token Expired | Needs re-auth | Reconnect |
