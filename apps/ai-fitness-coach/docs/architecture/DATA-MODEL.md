# AI Fitness Coach Data Model

This document describes the data models and PostgreSQL tables relevant to the AI Fitness Coach, with focus on user registration approval and rules engine management.

> **Note**: For the complete backend data model including AI prompts, audit logs, and system config, see [`services/admin-service/docs/architecture/data-model.md`](../../../../services/admin-service/docs/architecture/data-model.md).

---

## Overview

The AI Fitness Coach interacts with the following PostgreSQL tables:

| Table | Purpose | Primary Operations |
|-------|---------|-------------------|
| `users` | Platform user accounts | Read, Update (approve/decline/suspend) |
| `user_registrations` | Registration approval queue | Read, Update (approve/decline) |
| `rules` | Business rules configuration | Full CRUD |
| `rule_versions` | Rule change history | Read |
| `ai_prompts` | AI prompt templates | Read, Update (Super Admin) |
| `audit_logs` | Admin action audit trail | Read, Create (automatic) |
| `system_config` | System configuration | Read, Update (Super Admin) |

---

## User Registration Collections

### users/{uid}

Extended user document with registration status fields.

#### Registration-Related Fields

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `uid` | `string` | Yes | Firebase Auth UID |
| `email` | `string` | Yes | User email address |
| `displayName` | `string` | Yes | User display name |
| `registrationStatus` | `string` | Yes | Registration status (see Status Enum below) |
| `registrationSource` | `string` | Yes | Platform used to register (`ios`, `android`, `web`) |
| `emailVerified` | `boolean` | Yes | Whether email has been verified |
| `registeredAt` | `timestamp` | Yes | Registration timestamp |
| `approvedAt` | `timestamp` | No | Approval timestamp (set on approval) |
| `approvedBy` | `string` | No | Admin UID who approved |
| `declinedAt` | `timestamp` | No | Decline timestamp (set on decline) |
| `declinedBy` | `string` | No | Admin UID who declined |
| `declineReason` | `string` | No | Predefined decline reason code |
| `declineNotes` | `string` | No | Free-text admin notes for decline |
| `welcomeNote` | `string` | No | Optional welcome note from admin on approval |
| `status` | `string` | Yes | Account status (`active`, `suspended`, `deleted`) |
| `subscriptionTier` | `string` | Yes | Subscription tier (`free`, `premium`, `enterprise`) |
| `lastActiveAt` | `timestamp` | No | Last app activity timestamp |
| `deviceInfo` | `object` | No | Device information from registration |
| `deviceInfo.platform` | `string` | No | `ios` or `android` |
| `deviceInfo.osVersion` | `string` | No | OS version string |
| `deviceInfo.appVersion` | `string` | No | App version at registration |
| `createdAt` | `timestamp` | Yes | Document creation timestamp |
| `updatedAt` | `timestamp` | Yes | Last update timestamp |

#### Registration Status Enum

| Status | Description | Transitions To |
|--------|-------------|----------------|
| `pending` | Awaiting admin review | `active`, `declined` |
| `active` | Approved and active | `suspended` |
| `declined` | Registration declined by admin | `active` (on re-approval) |
| `suspended` | Account suspended by admin | `active` (on unsuspend) |
| `deleted` | Account marked for deletion | (terminal state) |

#### Example Document (Pending Registration)

```json
{
  "uid": "user_abc123",
  "email": "newuser@example.com",
  "displayName": "Jane Smith",
  "registrationStatus": "pending",
  "registrationSource": "ios",
  "emailVerified": true,
  "registeredAt": "2024-02-01T08:30:00Z",
  "approvedAt": null,
  "approvedBy": null,
  "declinedAt": null,
  "declinedBy": null,
  "declineReason": null,
  "declineNotes": null,
  "welcomeNote": null,
  "status": "pending",
  "subscriptionTier": "free",
  "lastActiveAt": null,
  "deviceInfo": {
    "platform": "ios",
    "osVersion": "17.3",
    "appVersion": "1.2.0"
  },
  "createdAt": "2024-02-01T08:30:00Z",
  "updatedAt": "2024-02-01T08:30:00Z"
}
```

#### Example Document (Approved User)

```json
{
  "uid": "user_abc123",
  "email": "newuser@example.com",
  "displayName": "Jane Smith",
  "registrationStatus": "active",
  "registrationSource": "ios",
  "emailVerified": true,
  "registeredAt": "2024-02-01T08:30:00Z",
  "approvedAt": "2024-02-01T10:15:00Z",
  "approvedBy": "admin_001",
  "declinedAt": null,
  "declinedBy": null,
  "declineReason": null,
  "declineNotes": null,
  "welcomeNote": "Welcome to AI Fitness Coach! Let's get started on your fitness journey.",
  "status": "active",
  "subscriptionTier": "free",
  "lastActiveAt": "2024-02-01T10:20:00Z",
  "deviceInfo": {
    "platform": "ios",
    "osVersion": "17.3",
    "appVersion": "1.2.0"
  },
  "createdAt": "2024-02-01T08:30:00Z",
  "updatedAt": "2024-02-01T10:15:00Z"
}
```

#### Example Document (Declined User)

```json
{
  "uid": "user_xyz789",
  "email": "suspicious@tempmail.com",
  "displayName": "Test User",
  "registrationStatus": "declined",
  "registrationSource": "android",
  "emailVerified": false,
  "registeredAt": "2024-02-01T09:00:00Z",
  "approvedAt": null,
  "approvedBy": null,
  "declinedAt": "2024-02-01T11:00:00Z",
  "declinedBy": "admin_002",
  "declineReason": "suspected_fraud",
  "declineNotes": "Temporary email provider, unverified email, suspicious registration pattern",
  "welcomeNote": null,
  "status": "declined",
  "subscriptionTier": "free",
  "lastActiveAt": null,
  "deviceInfo": {
    "platform": "android",
    "osVersion": "14",
    "appVersion": "1.2.0"
  },
  "createdAt": "2024-02-01T09:00:00Z",
  "updatedAt": "2024-02-01T11:00:00Z"
}
```

### Decline Reason Codes

| Code | Display Label | Description |
|------|--------------|-------------|
| `incomplete_info` | Incomplete Information | Registration missing required details |
| `suspected_fraud` | Suspected Fraudulent Account | Suspicious registration patterns detected |
| `duplicate_account` | Duplicate Account | User already has an existing account |
| `eligibility_criteria` | Does Not Meet Eligibility | User doesn't meet platform eligibility requirements |
| `other` | Other | Custom reason (must provide notes) |

---

## Rules Engine Collections

### rules/{ruleId}

> Full schema documented in [`services/admin-service/docs/architecture/data-model.md`](../../../../services/admin-service/docs/architecture/data-model.md). Below are the fields most relevant to the AI Fitness Coach UI.

#### Key Fields for AI Fitness Coach

| Field | Type | Portal Usage |
|-------|------|-------------|
| `id` | `string` | Rule identifier, used in URLs |
| `name` | `string` | Displayed in rule list and detail |
| `description` | `string` | Displayed in rule list |
| `category` | `string` | Used for filtering and tab navigation |
| `type` | `string` | Determines rule builder form variant |
| `scope` | `string` | Determines scope configuration step |
| `condition` | `object` | Populated by condition builder step |
| `action` | `object` | Populated by action configuration step |
| `priority` | `number` | Displayed and editable, affects execution order |
| `isActive` | `boolean` | Toggle switch in rule list |
| `effectiveFrom` | `timestamp` | Scheduling configuration |
| `effectiveUntil` | `timestamp` | Scheduling configuration |
| `version` | `number` | Displayed in rule detail and history |
| `metadata.tags` | `array<string>` | Tag chips for search and filtering |
| `createdBy` | `string` | Resolved to admin name for display |
| `updatedBy` | `string` | Resolved to admin name for display |
| `createdAt` | `timestamp` | Displayed in rule detail |
| `updatedAt` | `timestamp` | Displayed in rule list, used for sorting |

### rule_versions/{ruleId}/versions/{versionNumber}

Table storing historical versions of each rule for version history and rollback.

#### Schema

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `versionNumber` | `number` | Yes | Sequential version number |
| `ruleSnapshot` | `object` | Yes | Complete rule state at this version |
| `changeDescription` | `string` | No | Admin-provided change notes |
| `changedFields` | `array<string>` | Yes | List of fields modified in this version |
| `changedBy` | `string` | Yes | Admin UID who made the change |
| `changedAt` | `timestamp` | Yes | Timestamp of the change |

#### Example Document

```json
{
  "versionNumber": 3,
  "ruleSnapshot": {
    "name": "Maximum Workout Duration",
    "description": "Limits recommended workout duration for safety",
    "category": "safety",
    "type": "threshold",
    "condition": {
      "field": "workout.duration_minutes",
      "operator": "gt",
      "value": 180
    },
    "action": {
      "type": "modify",
      "params": { "maxValue": 180, "warningMessage": "Recommended maximum workout duration is 3 hours" }
    },
    "priority": 10,
    "isActive": true
  },
  "changeDescription": "Increased max duration from 120 to 180 minutes based on user feedback",
  "changedFields": ["condition.value", "action.params.maxValue"],
  "changedBy": "admin_002",
  "changedAt": "2024-02-01T14:30:00Z"
}
```

---

## Audit Log Events

### Registration Approval Events

| Event Type | Category | Severity | Description |
|------------|----------|----------|-------------|
| `admin.user.registration.approve` | `authorization` | `info` | Admin approved a user registration |
| `admin.user.registration.decline` | `authorization` | `info` | Admin declined a user registration |
| `admin.user.registration.bulk_approve` | `authorization` | `info` | Admin bulk-approved registrations |
| `admin.user.registration.bulk_decline` | `authorization` | `info` | Admin bulk-declined registrations |
| `admin.user.registration.reapprove` | `authorization` | `info` | Admin re-approved a previously declined user |

#### Example Audit Log (Approval)

```json
{
  "id": "log_reg_approve_001",
  "timestamp": "2024-02-01T10:15:00Z",
  "eventType": "admin.user.registration.approve",
  "category": "authorization",
  "severity": "info",
  "actor": {
    "type": "admin",
    "id": "admin_001",
    "email": "admin@example.com"
  },
  "resource": {
    "type": "user",
    "id": "user_abc123",
    "name": "Jane Smith"
  },
  "action": {
    "type": "update",
    "status": "success",
    "details": {
      "previousStatus": "pending",
      "newStatus": "active",
      "welcomeNote": "Welcome to AI Fitness Coach!"
    }
  },
  "changes": {
    "before": { "registrationStatus": "pending" },
    "after": { "registrationStatus": "active" }
  }
}
```

#### Example Audit Log (Decline)

```json
{
  "id": "log_reg_decline_001",
  "timestamp": "2024-02-01T11:00:00Z",
  "eventType": "admin.user.registration.decline",
  "category": "authorization",
  "severity": "info",
  "actor": {
    "type": "admin",
    "id": "admin_002",
    "email": "superadmin@example.com"
  },
  "resource": {
    "type": "user",
    "id": "user_xyz789",
    "name": "Test User"
  },
  "action": {
    "type": "update",
    "status": "success",
    "details": {
      "previousStatus": "pending",
      "newStatus": "declined",
      "declineReason": "suspected_fraud",
      "declineNotes": "Temporary email provider, unverified email"
    }
  },
  "changes": {
    "before": { "registrationStatus": "pending" },
    "after": { "registrationStatus": "declined" }
  }
}
```

### Rules Engine Events

| Event Type | Category | Severity | Description |
|------------|----------|----------|-------------|
| `admin.rule.create` | `configuration` | `info` | New rule created |
| `admin.rule.update` | `configuration` | `info` | Rule modified |
| `admin.rule.activate` | `configuration` | `info` | Rule activated |
| `admin.rule.deactivate` | `configuration` | `info` | Rule deactivated |
| `admin.rule.delete` | `configuration` | `warning` | Rule deleted |
| `admin.rule.rollback` | `configuration` | `warning` | Rule rolled back to previous version |
| `admin.rule.test` | `configuration` | `info` | Rule tested with simulated data |

---

## Indexes

### Additional Indexes for Registration Approval

| Table | Fields | Order | Purpose |
|-------|--------|-------|---------|
| `users` | `registrationStatus`, `registeredAt` | ASC, ASC | Pending registrations sorted by date |
| `users` | `registrationStatus`, `registrationSource` | ASC, ASC | Filter pending by platform |
| `users` | `registrationStatus`, `declineReason` | ASC, ASC | Declined registrations by reason |
| `users` | `approvedBy`, `approvedAt` | ASC, DESC | Registrations approved by admin |

### Additional Indexes for Rule Versions

| Table | Fields | Order | Purpose |
|-------|--------|-------|---------|
| `rule_versions` | `changedBy`, `changedAt` | ASC, DESC | Changes by admin |
| `rule_versions` | `versionNumber` | DESC | Latest version first |

---

## Access Control Summary

> **Note**: Access control is handled at the application level via Firebase Auth JWT verification + FastAPI middleware. There are no Firestore security rules -- PostgreSQL row-level access is enforced by the service layer.

- **users**: Admins can read all users. Admins can update registration status fields (approve/decline). Only Super Admins can delete users.
- **rule_versions**: Read-only for admins. Versions are created automatically by the backend on rule update.

---

## TypeScript Interfaces (AI Fitness Coach)

### Registration Types

```typescript
interface PendingUser {
  uid: string;
  email: string;
  displayName: string;
  registrationStatus: RegistrationStatus;
  registrationSource: 'ios' | 'android' | 'web';
  emailVerified: boolean;
  registeredAt: Date;
  deviceInfo?: DeviceInfo;
}

type RegistrationStatus = 'pending' | 'active' | 'declined' | 'suspended' | 'deleted';

type DeclineReason =
  | 'incomplete_info'
  | 'suspected_fraud'
  | 'duplicate_account'
  | 'eligibility_criteria'
  | 'other';

interface ApproveRegistrationDto {
  welcomeNote?: string;
}

interface DeclineRegistrationDto {
  reason: DeclineReason;
  notes?: string;
}

interface BulkActionResult {
  totalProcessed: number;
  successful: number;
  failed: number;
  failedUserIds: string[];
}
```

### Rules Engine Types

```typescript
interface Rule {
  id: string;
  name: string;
  description: string;
  category: RuleCategory;
  type: RuleType;
  scope: RuleScope;
  targetService?: string;
  targetSegment?: UserSegment;
  condition: RuleCondition;
  action: RuleAction;
  priority: number;
  isActive: boolean;
  effectiveFrom?: Date;
  effectiveUntil?: Date;
  version: number;
  metadata?: RuleMetadata;
  createdBy: string;
  updatedBy: string;
  createdAt: Date;
  updatedAt: Date;
}

type RuleCategory = 'safety' | 'content' | 'rate_limiting' | 'feature_flags' | 'ai_behavior' | 'compliance';
type RuleType = 'threshold' | 'validation' | 'feature_flag' | 'rate_limit' | 'content_filter';
type RuleScope = 'global' | 'service' | 'user_segment';

interface RuleCondition {
  field: string;
  operator: 'eq' | 'ne' | 'gt' | 'gte' | 'lt' | 'lte' | 'in' | 'contains';
  value: unknown;
}

interface RuleAction {
  type: 'allow' | 'deny' | 'modify' | 'alert' | 'log';
  params?: Record<string, unknown>;
}

interface RuleVersion {
  versionNumber: number;
  ruleSnapshot: Omit<Rule, 'id' | 'createdAt' | 'updatedAt'>;
  changeDescription?: string;
  changedFields: string[];
  changedBy: string;
  changedAt: Date;
}

interface RuleTestInput {
  simulatedData: Record<string, unknown>;
}

interface RuleTestResult {
  triggered: boolean;
  matchedCondition: boolean;
  actionTaken: RuleAction | null;
  executionTimeMs: number;
}

interface CreateRuleDto {
  name: string;
  description: string;
  category: RuleCategory;
  type: RuleType;
  scope: RuleScope;
  targetService?: string;
  targetSegment?: UserSegment;
  condition: RuleCondition;
  action: RuleAction;
  priority: number;
  isActive: boolean;
  effectiveFrom?: Date;
  effectiveUntil?: Date;
  metadata?: RuleMetadata;
}

type UpdateRuleDto = Partial<CreateRuleDto>;
```

---

## Data Flow Diagrams

### Registration Approval Data Flow

```
Mobile App                    Backend                     PostgreSQL                  AI Fitness Coach
    │                            │                            │                            │
    │  POST /auth/register       │                            │                            │
    │ ──────────────────────────>│                            │                            │
    │                            │  Create user doc           │                            │
    │                            │  status: "pending"         │                            │
    │                            │ ──────────────────────────>│                            │
    │                            │                            │                            │
    │                            │                            │  onSnapshot listener        │
    │                            │                            │ ──────────────────────────>│
    │                            │                            │  (real-time pending count)  │
    │                            │                            │                            │
    │                            │                            │  GET /admin/users/pending   │
    │                            │ <──────────────────────────────────────────────────────│
    │                            │                            │                            │
    │                            │  POST /admin/users/:id/    │                            │
    │                            │       approve              │                            │
    │                            │ <──────────────────────────────────────────────────────│
    │                            │                            │                            │
    │                            │  Update user doc           │                            │
    │                            │  status: "active"          │                            │
    │                            │ ──────────────────────────>│                            │
    │                            │                            │                            │
    │                            │  Send email notification   │                            │
    │                            │  Send push notification    │                            │
    │  Push notification         │  Create audit log          │                            │
    │ <──────────────────────────│ ──────────────────────────>│                            │
    │                            │                            │                            │
    │  User can now proceed      │                            │                            │
    │  to onboarding             │                            │                            │
```

### Rule Update Data Flow

```
AI Fitness Coach                  Backend                     PostgreSQL                  Services
    │                            │                            │                            │
    │  PATCH /admin/rules/:id    │                            │                            │
    │ ──────────────────────────>│                            │                            │
    │                            │                            │                            │
    │                            │  1. Save version snapshot  │                            │
    │                            │ ──────────────────────────>│                            │
    │                            │  (rule_versions subcoll)   │                            │
    │                            │                            │                            │
    │                            │  2. Update rule doc        │                            │
    │                            │     (increment version)    │                            │
    │                            │ ──────────────────────────>│                            │
    │                            │                            │                            │
    │                            │  3. Create audit log       │                            │
    │                            │ ──────────────────────────>│                            │
    │                            │                            │                            │
    │                            │                            │  4. onSnapshot triggers     │
    │                            │                            │ ──────────────────────────>│
    │                            │                            │  (services refresh rules    │
    │                            │                            │   from cache within 60s)    │
    │                            │                            │                            │
    │  5. Success response       │                            │                            │
    │ <──────────────────────────│                            │                            │
    │                            │                            │                            │
    │  6. React Query cache      │                            │                            │
    │     invalidated,           │                            │                            │
    │     UI refreshes           │                            │                            │
```

---

## Related Documents

- [Admin Service Data Model](../../../../services/admin-service/docs/architecture/data-model.md) - Complete backend data model
- [AI Fitness Coach Architecture](./ARCHITECTURE.md) - Portal architecture and tech stack
- [AI Fitness Coach Requirements](../REQUIREMENTS.md) - Feature requirements
- [AI Fitness Coach User Journeys](../user-journeys/USERJOURNEY.md) - User journey documentation
