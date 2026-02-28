# Admin Service Architecture

## Overview

The Admin Service provides administrative operations, rules management, and knowledge base management for the AI Fitness Coach platform. It enables administrators to configure system behavior, manage coaching rules, maintain the knowledge base, and monitor platform operations.

### Key Responsibilities
- Administrative operations and system configuration
- Rules Engine management for coaching logic
- Knowledge base CRUD operations
- Audit logging and compliance
- Role-based access control (RBAC) enforcement

## Component Diagram

```
+-------------------------------------------------------------------------+
|                          Admin Service                                   |
+-------------------------------------------------------------------------+
|                                                                          |
|  +---------------------------+    +--------------------------------+    |
|  |        API Layer          |    |         Middleware             |    |
|  +---------------------------+    +--------------------------------+    |
|  | - /admin/*                |    | - Admin Auth Middleware        |    |
|  | - /rules/*                |    | - Role Verification            |    |
|  | - /knowledge/*            |    | - Audit Logging                |    |
|  | - /audit/*                |    | - Request Validation           |    |
|  | - /config/*               |    | - Rate Limiting                |    |
|  +-----------+---------------+    +--------------------------------+    |
|              |                                                           |
|              v                                                           |
|  +---------------------------------------------------------------------+|
|  |                        Service Layer                                 ||
|  +---------------------------------------------------------------------+|
|  | +--------------------+ +--------------------+ +-------------------+ ||
|  | | AdminService       | | RulesEngineService | | KnowledgeService  | ||
|  | +--------------------+ +--------------------+ +-------------------+ ||
|  | | - getStats()       | | - createRule()     | | - createEntry()   | ||
|  | | - getUsers()       | | - updateRule()     | | - updateEntry()   | ||
|  | | - manageRoles()    | | - deleteRule()     | | - deleteEntry()   | ||
|  | | - systemConfig()   | | - evaluateRules()  | | - searchKB()      | ||
|  | +--------------------+ +--------------------+ +-------------------+ ||
|  |                                                                      ||
|  | +--------------------+ +--------------------+ +-------------------+ ||
|  | | RegistrationSvc    | | AuditService       | | ConfigService     | ||
|  | +--------------------+ +--------------------+ +-------------------+ ||
|  | | - getPending()     | | - logAction()      | | - getConfig()     | ||
|  | | - approve()        | | - getAuditLogs()   | | - updateConfig()  | ||
|  | | - decline()        | | - generateReport() | | - validateConfig()| ||
|  | | - bulkApprove()    | +--------------------+ +-------------------+ ||
|  | | - bulkDecline()    |                                              ||
|  | +--------------------+ +-------------------+                        ||
|  |                         | RBACService       |                        ||
|  |                         +-------------------+                        ||
|  |                         | - checkPermission |                        ||
|  |                         | - assignRole()    |                        ||
|  |                         | - revokeRole()    |                        ||
|  |                         +-------------------+                        ||
|  +---------------------------+------------------------------------------+|
|                              |                                           |
|                              v                                           |
|  +---------------------------------------------------------------------+|
|  |                     Rules Engine Layer                               ||
|  +---------------------------------------------------------------------+|
|  | +--------------------+ +--------------------+ +-------------------+ ||
|  | | RuleParser         | | RuleEvaluator      | | RuleValidator     | ||
|  | +--------------------+ +--------------------+ +-------------------+ ||
|  | | - parseJSON()      | | - evaluate()       | | - validate()      | ||
|  | | - parseDSL()       | | - match()          | | - checkConflicts()| ||
|  | | - toAST()          | | - executeActions() | | - testRule()      | ||
|  | +--------------------+ +--------------------+ +-------------------+ ||
|  |                                                                      ||
|  | +--------------------+ +--------------------+                        ||
|  | | RuleRepository     | | RuleCache          |                        ||
|  | +--------------------+ +--------------------+                        ||
|  | | - loadRules()      | | - get()            |                        ||
|  | | - saveRule()       | | - invalidate()     |                        ||
|  | | - getByCategory()  | | - warmup()         |                        ||
|  | +--------------------+ +--------------------+                        ||
|  +---------------------------+------------------------------------------+|
|                              |                                           |
|                              v                                           |
|  +---------------------------------------------------------------------+|
|  |                        Data Layer                                    ||
|  +---------------------------------------------------------------------+|
|  | +------------------+ +------------------+ +------------------+       ||
|  | | RulesRepository  | | KnowledgeRepo    | | AuditRepository  |       ||
|  | +------------------+ +------------------+ +------------------+       ||
|  | +------------------+ +------------------+                            ||
|  | | ConfigRepository | | RolesRepository  |                            ||
|  | +------------------+ +------------------+                            ||
|  +---------------------------------------------------------------------+|
|                              |                                           |
+-------------------------------------------------------------------------+
                               |
                               v
+-------------------------------------------------------------------------+
|                       External Services                                  |
+-------------------------------------------------------------------------+
|  +---------------------------+    +---------------------------+         |
|  | PostgreSQL                |    | Firebase Auth             |         |
|  +---------------------------+    +---------------------------+         |
|  | - rules                   |    | - Custom claims           |         |
|  | - knowledge_base          |    | - Role management         |         |
|  | - audit_logs              |    |                           |         |
|  | - system_config           |    |                           |         |
|  | - admin_roles             |    |                           |         |
|  +---------------------------+    +---------------------------+         |
|                                                                          |
|  +---------------------------+    +---------------------------+         |
|  | Pub/Sub                   |    | Cloud Storage             |         |
|  +---------------------------+    +---------------------------+         |
|  | - Rule change events      |    | - Knowledge assets        |         |
|  | - Config change events    |    | - Audit exports           |         |
|  +---------------------------+    +---------------------------+         |
+-------------------------------------------------------------------------+
```

## Key Components

### API Layer
Administrative endpoints with strict access control:

| Endpoint Group | Description | Required Role |
|----------------|-------------|---------------|
| `/admin/*` | Administrative operations | admin |
| `/admin/users/pending` | Pending registration queue | admin |
| `/admin/users/:id/approve` | Approve user registration | admin |
| `/admin/users/:id/decline` | Decline user registration | admin |
| `/admin/users/bulk-approve` | Bulk approve registrations | super_admin |
| `/admin/users/bulk-decline` | Bulk decline registrations | super_admin |
| `/rules/*` | Rules engine management | admin |
| `/knowledge/*` | Knowledge base CRUD | admin |
| `/audit/*` | Audit log access | super_admin |
| `/config/*` | System configuration | super_admin |

### Service Layer
Core administrative logic:

- **AdminService**: General administrative operations
- **RegistrationService**: User registration approval/decline workflow, notifications
- **RulesEngineService**: Coaching rules management
- **KnowledgeService**: Knowledge base management
- **AuditService**: Audit logging and reporting
- **ConfigService**: System configuration management
- **RBACService**: Role-based access control

### Rules Engine Layer
Rule parsing, validation, and execution:

- **RuleParser**: Parse rule definitions (JSON/DSL)
- **RuleEvaluator**: Evaluate rules against context
- **RuleValidator**: Validate rule syntax and logic
- **RuleRepository**: Persist and load rules
- **RuleCache**: In-memory rule caching

## Rules Engine Architecture

### Rule Structure
```
+------------------+     +------------------+     +------------------+
| Rule Definition  | --> | Rule Evaluation  | --> | Action Execution |
+------------------+     +------------------+     +------------------+
| - conditions     |     | - context        |     | - coaching       |
| - actions        |     | - matching       |     | - notification   |
| - priority       |     | - conflict res   |     | - data update    |
| - metadata       |     |                  |     |                  |
+------------------+     +------------------+     +------------------+
```

### Rule Definition Schema
```json
{
  "ruleId": "rule_fatigue_high",
  "name": "High Fatigue Alert",
  "description": "Alert user when fatigue level is critically high",
  "category": "health_monitoring",
  "priority": 100,
  "enabled": true,
  "conditions": {
    "all": [
      {
        "fact": "fatigue_score",
        "operator": "greaterThanOrEqual",
        "value": 80
      },
      {
        "fact": "last_workout_hours",
        "operator": "lessThan",
        "value": 24
      }
    ]
  },
  "actions": [
    {
      "type": "coaching_response",
      "params": {
        "message": "Your fatigue level is quite high. Consider taking a rest day.",
        "severity": "warning"
      }
    },
    {
      "type": "notification",
      "params": {
        "channel": "push",
        "title": "Rest Day Recommended",
        "body": "Your body needs recovery time."
      }
    }
  ],
  "metadata": {
    "author": "admin@fitnesscoach.com",
    "version": "1.2",
    "lastModified": "2024-01-15T10:30:00Z",
    "tags": ["fatigue", "recovery", "alert"]
  }
}
```

### Rule Evaluation Flow
```
+-------------+     +-------------+     +-------------+     +-------------+
| Context     | --> | Rule        | --> | Condition   | --> | Action      |
| Collection  |     | Selection   |     | Evaluation  |     | Execution   |
+-------------+     +-------------+     +-------------+     +-------------+
      |                   |                   |                   |
+-----v-----+       +-----v-----+       +-----v-----+       +-----v-----+
| User data |       | Filter by |       | Evaluate  |       | Execute   |
| Health    |       | category  |       | all/any   |       | actions   |
| metrics   |       | and       |       | conditions|       | in order  |
| Context   |       | enabled   |       |           |       |           |
+-----------+       +-----------+       +-----------+       +-----------+
```

### Rule Categories
| Category | Description | Example Rules |
|----------|-------------|---------------|
| `health_monitoring` | Health metric thresholds | High fatigue, low HRV alerts |
| `workout_guidance` | Exercise recommendations | Rest day suggestions, intensity limits |
| `goal_tracking` | Progress monitoring | Goal milestone celebrations |
| `safety` | Safety-related rules | Injury risk warnings |
| `engagement` | User engagement | Streak reminders, motivation |

### Conflict Resolution
When multiple rules match, conflicts are resolved by:
1. **Priority**: Higher priority rules take precedence
2. **Specificity**: More specific conditions win
3. **Order**: First matching rule in case of tie

## Knowledge Base Management

### Knowledge Base Structure
```
+------------------+     +------------------+     +------------------+
| Categories       | --> | Articles         | --> | Assets           |
+------------------+     +------------------+     +------------------+
| - exercises      |     | - content        |     | - images         |
| - nutrition      |     | - metadata       |     | - videos         |
| - recovery       |     | - tags           |     | - documents      |
| - techniques     |     | - related        |     |                  |
+------------------+     +------------------+     +------------------+
```

### Knowledge Entry Schema
```json
{
  "entryId": "kb_squat_form",
  "title": "Proper Squat Form",
  "category": "exercises",
  "subcategory": "lower_body",
  "content": {
    "summary": "How to perform a squat with proper form",
    "body": "Markdown content with detailed instructions...",
    "keyPoints": [
      "Keep feet shoulder-width apart",
      "Maintain neutral spine",
      "Knees track over toes"
    ]
  },
  "assets": [
    {
      "type": "image",
      "url": "gs://bucket/squat_form.png",
      "caption": "Proper squat stance"
    },
    {
      "type": "video",
      "url": "gs://bucket/squat_demo.mp4",
      "duration": 45
    }
  ],
  "metadata": {
    "author": "fitness_expert@team.com",
    "reviewed": true,
    "reviewedBy": "head_coach@team.com",
    "difficulty": "beginner",
    "targetMuscles": ["quadriceps", "glutes", "hamstrings"],
    "equipment": ["none", "barbell", "dumbbell"]
  },
  "tags": ["squat", "legs", "compound", "strength"],
  "relatedEntries": ["kb_deadlift_form", "kb_lunge_form"],
  "createdAt": "2024-01-10T08:00:00Z",
  "updatedAt": "2024-01-15T14:30:00Z",
  "version": 3,
  "status": "published"
}
```

### Knowledge Operations
| Operation | Description | Access Level |
|-----------|-------------|--------------|
| Create | Add new knowledge entry | admin |
| Read | View knowledge content | all |
| Update | Modify existing entry | admin |
| Delete | Remove entry | super_admin |
| Publish | Make entry visible | admin |
| Archive | Hide without deleting | admin |
| Search | Full-text search | all |

## Audit Logging

### Audit Log Structure
```
+------------------+     +------------------+     +------------------+
| Action Event     | --> | Enrichment       | --> | Storage          |
+------------------+     +------------------+     +------------------+
| - who            |     | - IP address     |     | - PostgreSQL     |
| - what           |     | - user agent     |     | - Cloud Storage  |
| - when           |     | - session        |     | - BigQuery       |
| - context        |     | - geo location   |     |   (analytics)    |
+------------------+     +------------------+     +------------------+
```

### Audit Event Schema
```json
{
  "eventId": "audit_12345",
  "timestamp": "2024-01-15T10:30:45.123Z",
  "actor": {
    "userId": "admin_user_123",
    "email": "admin@fitnesscoach.com",
    "role": "super_admin",
    "sessionId": "sess_abc123"
  },
  "action": {
    "type": "rule.update",
    "category": "rules_management",
    "description": "Updated coaching rule"
  },
  "resource": {
    "type": "rule",
    "id": "rule_fatigue_high",
    "name": "High Fatigue Alert"
  },
  "changes": {
    "before": {
      "priority": 90,
      "enabled": false
    },
    "after": {
      "priority": 100,
      "enabled": true
    }
  },
  "context": {
    "ipAddress": "192.168.1.100",
    "userAgent": "Mozilla/5.0...",
    "requestId": "req_xyz789"
  },
  "result": {
    "status": "success",
    "message": "Rule updated successfully"
  }
}
```

### Audited Actions
| Category | Actions |
|----------|---------|
| Rules | create, update, delete, enable, disable |
| Knowledge | create, update, delete, publish, archive |
| Users | role_assign, role_revoke, suspend, activate |
| Registration | approve, decline, bulk_approve, bulk_decline, reapprove |
| Config | update, reset |
| Auth | login, logout, failed_login |

## Role-Based Access Control (RBAC)

### Role Hierarchy
```
+------------------+
|   super_admin    |
+--------+---------+
         |
         v
+------------------+
|      admin       |
+--------+---------+
         |
         v
+------------------+
|    moderator     |
+--------+---------+
         |
         v
+------------------+
|     viewer       |
+------------------+
```

### Role Definitions

#### super_admin
```json
{
  "role": "super_admin",
  "permissions": [
    "admin.*",
    "rules.*",
    "knowledge.*",
    "audit.*",
    "config.*",
    "users.manage",
    "roles.manage"
  ],
  "description": "Full system access with all administrative capabilities"
}
```

#### admin
```json
{
  "role": "admin",
  "permissions": [
    "rules.create",
    "rules.read",
    "rules.update",
    "rules.delete",
    "knowledge.create",
    "knowledge.read",
    "knowledge.update",
    "knowledge.publish",
    "audit.read",
    "users.read",
    "registration.approve",
    "registration.decline"
  ],
  "description": "Manage rules, knowledge base, and user registrations"
}
```

#### moderator
```json
{
  "role": "moderator",
  "permissions": [
    "knowledge.read",
    "knowledge.update",
    "audit.read.own"
  ],
  "description": "Content moderation and review"
}
```

#### viewer
```json
{
  "role": "viewer",
  "permissions": [
    "rules.read",
    "knowledge.read",
    "audit.read.own"
  ],
  "description": "Read-only access to admin resources"
}
```

### Permission Check Flow
```
+--------+     +------------+     +------------+     +----------+
| Request| --> | Extract    | --> | Check      | --> | Allow/   |
|        |     | Token/Role |     | Permission |     | Deny     |
+--------+     +------------+     +------------+     +----------+
                     |                  |
               +-----v-----+      +-----v-----+
               | Validate  |      | Permission|
               | Firebase  |      | Matrix    |
               | Claims    |      | Lookup    |
               +-----------+      +-----------+
```

## Data Model

### PostgreSQL Tables

#### `rules` Table
```
rules/{ruleId}
{
  "ruleId": string,
  "name": string,
  "description": string,
  "category": string,
  "priority": number,
  "enabled": boolean,
  "conditions": {
    "all": condition[] | null,
    "any": condition[] | null
  },
  "actions": action[],
  "metadata": {
    "author": string,
    "version": string,
    "tags": string[],
    "lastModified": timestamp
  },
  "createdAt": timestamp,
  "updatedAt": timestamp
}
```

#### `knowledge_base` Table
```
knowledge_base/{entryId}
{
  "entryId": string,
  "title": string,
  "category": string,
  "subcategory": string,
  "content": {
    "summary": string,
    "body": string,
    "keyPoints": string[]
  },
  "assets": asset[],
  "metadata": {
    "author": string,
    "reviewed": boolean,
    "reviewedBy": string,
    "difficulty": string,
    "tags": string[]
  },
  "relatedEntries": string[],
  "status": "draft" | "published" | "archived",
  "version": number,
  "createdAt": timestamp,
  "updatedAt": timestamp
}
```

#### `audit_logs` Table
```
audit_logs/{logId}
{
  "eventId": string,
  "timestamp": timestamp,
  "actor": {
    "userId": string,
    "email": string,
    "role": string,
    "sessionId": string
  },
  "action": {
    "type": string,
    "category": string,
    "description": string
  },
  "resource": {
    "type": string,
    "id": string,
    "name": string
  },
  "changes": {
    "before": object,
    "after": object
  },
  "context": {
    "ipAddress": string,
    "userAgent": string,
    "requestId": string
  },
  "result": {
    "status": "success" | "failure",
    "message": string
  }
}
```

#### `system_config` Table
```
system_config/{configKey}
{
  "key": string,
  "value": any,
  "type": "string" | "number" | "boolean" | "object" | "array",
  "category": string,
  "description": string,
  "validation": {
    "required": boolean,
    "min": number | null,
    "max": number | null,
    "pattern": string | null,
    "enum": any[] | null
  },
  "sensitive": boolean,
  "modifiedBy": string,
  "modifiedAt": timestamp
}
```

#### `admin_roles` Table
```
admin_roles/{userId}
{
  "userId": string,
  "email": string,
  "role": "super_admin" | "admin" | "moderator" | "viewer",
  "permissions": string[],
  "assignedBy": string,
  "assignedAt": timestamp,
  "expiresAt": timestamp | null,
  "active": boolean,
  "lastActiveAt": timestamp
}
```

## External Integrations

| Integration | Purpose | Protocol |
|-------------|---------|----------|
| PostgreSQL | Data persistence | asyncpg |
| Firebase Auth | Admin authentication, custom claims | Firebase SDK |
| Cloud Storage | Knowledge assets storage | REST |
| Pub/Sub | Change event publishing | gRPC |
| BigQuery | Audit analytics (optional) | REST |

## Error Handling

### Error Categories
| Code | Category | Description |
|------|----------|-------------|
| `UNAUTHORIZED` | Auth | Not authenticated |
| `FORBIDDEN` | Auth | Insufficient permissions |
| `RULE_INVALID` | Validation | Rule validation failed |
| `RULE_CONFLICT` | Logic | Rule conflicts with existing |
| `KNOWLEDGE_NOT_FOUND` | Data | Knowledge entry not found |
| `CONFIG_INVALID` | Validation | Configuration value invalid |
| `AUDIT_EXPORT_FAILED` | Operation | Audit export failed |

### Error Response Format
```json
{
  "error": {
    "code": "FORBIDDEN",
    "message": "Insufficient permissions to perform this action",
    "details": {
      "requiredPermission": "rules.delete",
      "userRole": "admin",
      "resource": "rule_fatigue_high"
    }
  }
}
```

### Audit on Errors
All authorization failures and sensitive operation errors are logged:
```json
{
  "eventId": "audit_error_789",
  "action": {
    "type": "rule.delete",
    "category": "security"
  },
  "result": {
    "status": "failure",
    "message": "Permission denied",
    "errorCode": "FORBIDDEN"
  }
}
```

## Security Considerations

### Authentication
- Admin endpoints require valid Firebase ID token
- Custom claims used for role verification
- Session timeout enforced (8 hours)
- MFA recommended for super_admin

### Authorization
- All endpoints protected by RBAC middleware
- Permission checks at service layer
- Resource-level access control where applicable

### Data Protection
- Sensitive config values encrypted
- Audit logs immutable (append-only)
- PII minimized in audit logs
- Regular access reviews required

### Operational Security
- Rate limiting on all endpoints
- IP allowlisting for super_admin (optional)
- All changes require audit trail
- Automated security alerts on suspicious activity
