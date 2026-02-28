# Admin Service Data Model

This document describes the PostgreSQL tables and data structures used by the Admin Service.

## Overview

The Admin Service provides administrative functionality including business rules management, AI prompt configuration, audit logging, and system monitoring. It enables administrators to configure and monitor the AI fitness coaching platform.

---

## PostgreSQL Tables

### rules/{ruleId}

Collection storing configurable business rules and system configurations.

#### Schema

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | `string` | Yes | Unique rule identifier |
| `name` | `string` | Yes | Rule name |
| `description` | `string` | Yes | Rule description |
| `category` | `string` | Yes | Rule category |
| `type` | `string` | Yes | Rule type (`threshold`, `validation`, `feature_flag`, `rate_limit`, `content_filter`) |
| `scope` | `string` | Yes | Rule scope (`global`, `service`, `user_segment`) |
| `targetService` | `string` | No | Target service (if scope is `service`) |
| `targetSegment` | `object` | No | Target user segment (if scope is `user_segment`) |
| `condition` | `object` | Yes | Rule condition |
| `condition.field` | `string` | Yes | Field to evaluate |
| `condition.operator` | `string` | Yes | Comparison operator (`eq`, `ne`, `gt`, `gte`, `lt`, `lte`, `in`, `contains`) |
| `condition.value` | `any` | Yes | Comparison value |
| `action` | `object` | Yes | Action when rule triggers |
| `action.type` | `string` | Yes | Action type (`allow`, `deny`, `modify`, `alert`, `log`) |
| `action.params` | `object` | No | Action parameters |
| `priority` | `number` | Yes | Rule priority (lower = higher priority) |
| `isActive` | `boolean` | Yes | Whether rule is active |
| `effectiveFrom` | `timestamp` | No | When rule becomes effective |
| `effectiveUntil` | `timestamp` | No | When rule expires |
| `version` | `number` | Yes | Rule version number |
| `metadata` | `object` | No | Additional metadata |
| `metadata.tags` | `array<string>` | No | Searchable tags |
| `metadata.notes` | `string` | No | Internal notes |
| `createdBy` | `string` | Yes | Creator admin ID |
| `updatedBy` | `string` | Yes | Last updater admin ID |
| `createdAt` | `timestamp` | Yes | Creation timestamp |
| `updatedAt` | `timestamp` | Yes | Last update timestamp |

#### Rule Categories

| Category | Description |
|----------|-------------|
| `safety` | User safety and health limits |
| `content` | Content moderation rules |
| `rate_limiting` | API and feature rate limits |
| `feature_flags` | Feature toggles |
| `ai_behavior` | AI response behavior rules |
| `compliance` | Regulatory compliance rules |

#### Example Document (Threshold Rule)

```json
{
  "id": "rule_max_workout_duration",
  "name": "Maximum Workout Duration",
  "description": "Limits recommended workout duration for safety",
  "category": "safety",
  "type": "threshold",
  "scope": "global",
  "targetService": null,
  "condition": {
    "field": "workout.duration_minutes",
    "operator": "gt",
    "value": 180
  },
  "action": {
    "type": "modify",
    "params": {
      "maxValue": 180,
      "warningMessage": "Recommended maximum workout duration is 3 hours"
    }
  },
  "priority": 10,
  "isActive": true,
  "effectiveFrom": "2024-01-01T00:00:00Z",
  "effectiveUntil": null,
  "version": 2,
  "metadata": {
    "tags": ["safety", "workout", "duration"],
    "notes": "Based on sports medicine guidelines"
  },
  "createdBy": "admin_001",
  "updatedBy": "admin_002",
  "createdAt": "2024-01-01T10:00:00Z",
  "updatedAt": "2024-01-15T14:30:00Z"
}
```

#### Example Document (Feature Flag)

```json
{
  "id": "rule_voice_feature",
  "name": "Voice Coaching Feature",
  "description": "Enable/disable voice coaching feature",
  "category": "feature_flags",
  "type": "feature_flag",
  "scope": "user_segment",
  "targetSegment": {
    "subscriptionTier": ["premium", "enterprise"],
    "minimumAppVersion": "2.0.0"
  },
  "condition": {
    "field": "feature.voice_coaching",
    "operator": "eq",
    "value": true
  },
  "action": {
    "type": "allow",
    "params": {}
  },
  "priority": 50,
  "isActive": true,
  "effectiveFrom": "2024-02-01T00:00:00Z",
  "effectiveUntil": null,
  "version": 1,
  "metadata": {
    "tags": ["feature", "voice", "premium"],
    "notes": "Gradual rollout to premium users first"
  },
  "createdBy": "admin_001",
  "updatedBy": "admin_001",
  "createdAt": "2024-01-25T10:00:00Z",
  "updatedAt": "2024-01-25T10:00:00Z"
}
```

---

### ai_prompts/{promptId}

Collection storing AI prompt templates and configurations.

#### Schema

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | `string` | Yes | Unique prompt identifier |
| `name` | `string` | Yes | Prompt name |
| `description` | `string` | Yes | Prompt purpose description |
| `category` | `string` | Yes | Prompt category (`system`, `coaching`, `nutrition`, `motivation`, `safety`) |
| `type` | `string` | Yes | Prompt type (`system_prompt`, `user_template`, `few_shot`, `chain_of_thought`) |
| `targetModel` | `string` | Yes | Target AI model (`claude-3-opus`, `claude-3-sonnet`, `gpt-4`, `gemini-pro`) |
| `content` | `string` | Yes | Prompt content with placeholders |
| `variables` | `array<object>` | No | Template variables |
| `variables[].name` | `string` | Yes | Variable name |
| `variables[].type` | `string` | Yes | Variable type (`string`, `number`, `array`, `object`) |
| `variables[].required` | `boolean` | Yes | Whether variable is required |
| `variables[].default` | `any` | No | Default value |
| `variables[].description` | `string` | No | Variable description |
| `examples` | `array<object>` | No | Few-shot examples |
| `examples[].input` | `string` | Yes | Example input |
| `examples[].output` | `string` | Yes | Expected output |
| `config` | `object` | Yes | Model configuration |
| `config.temperature` | `number` | Yes | Temperature setting |
| `config.maxTokens` | `number` | Yes | Max output tokens |
| `config.topP` | `number` | No | Top-p sampling |
| `config.stopSequences` | `array<string>` | No | Stop sequences |
| `safetySettings` | `object` | No | Safety configuration |
| `safetySettings.contentFilter` | `boolean` | Yes | Enable content filtering |
| `safetySettings.allowMedicalAdvice` | `boolean` | Yes | Allow medical-related responses |
| `safetySettings.disclaimerRequired` | `boolean` | Yes | Require disclaimers |
| `status` | `string` | Yes | Prompt status (`draft`, `testing`, `production`, `deprecated`) |
| `version` | `string` | Yes | Semantic version |
| `performance` | `object` | No | Performance metrics |
| `performance.avgLatencyMs` | `number` | No | Average response latency |
| `performance.avgTokensUsed` | `number` | No | Average tokens used |
| `performance.successRate` | `number` | No | Success rate |
| `performance.userSatisfaction` | `number` | No | Average user rating |
| `abTest` | `object` | No | A/B testing configuration |
| `abTest.isActive` | `boolean` | No | Whether in A/B test |
| `abTest.variant` | `string` | No | Test variant identifier |
| `abTest.trafficPercent` | `number` | No | Traffic percentage |
| `createdBy` | `string` | Yes | Creator admin ID |
| `updatedBy` | `string` | Yes | Last updater admin ID |
| `createdAt` | `timestamp` | Yes | Creation timestamp |
| `updatedAt` | `timestamp` | Yes | Last update timestamp |

#### Example Document

```json
{
  "id": "prompt_fitness_coach_system",
  "name": "Fitness Coach System Prompt",
  "description": "Main system prompt for the AI fitness coaching assistant",
  "category": "system",
  "type": "system_prompt",
  "targetModel": "claude-3-opus",
  "content": "You are an expert AI fitness coach with deep knowledge in exercise science, nutrition, and behavioral psychology. Your role is to help {{user_name}} achieve their fitness goals.\n\n## User Profile\n- Fitness Level: {{fitness_level}}\n- Goals: {{fitness_goals}}\n- Preferences: {{preferences}}\n\n## Guidelines\n1. Always prioritize user safety\n2. Provide evidence-based recommendations\n3. Be encouraging but realistic\n4. Adapt advice to user's fitness level\n5. Consider any health conditions mentioned\n\n## Tone\nBe supportive, knowledgeable, and motivating. Use clear, accessible language.",
  "variables": [
    {"name": "user_name", "type": "string", "required": true, "description": "User's display name"},
    {"name": "fitness_level", "type": "string", "required": true, "description": "User's current fitness level"},
    {"name": "fitness_goals", "type": "array", "required": true, "description": "User's fitness goals"},
    {"name": "preferences", "type": "object", "required": false, "default": {}, "description": "User preferences"}
  ],
  "examples": [],
  "config": {
    "temperature": 0.7,
    "maxTokens": 2000,
    "topP": 0.9,
    "stopSequences": []
  },
  "safetySettings": {
    "contentFilter": true,
    "allowMedicalAdvice": false,
    "disclaimerRequired": true
  },
  "status": "production",
  "version": "2.1.0",
  "performance": {
    "avgLatencyMs": 1250,
    "avgTokensUsed": 850,
    "successRate": 0.995,
    "userSatisfaction": 4.6
  },
  "abTest": null,
  "createdBy": "admin_001",
  "updatedBy": "admin_002",
  "createdAt": "2024-01-01T10:00:00Z",
  "updatedAt": "2024-01-20T15:00:00Z"
}
```

---

### audit_logs/{logId}

Collection storing audit logs for compliance and security monitoring.

#### Schema

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | `string` | Yes | Unique log identifier |
| `timestamp` | `timestamp` | Yes | Event timestamp |
| `eventType` | `string` | Yes | Event type (see Event Types below) |
| `category` | `string` | Yes | Event category (`authentication`, `authorization`, `data_access`, `configuration`, `system`) |
| `severity` | `string` | Yes | Severity level (`info`, `warning`, `error`, `critical`) |
| `actor` | `object` | Yes | Who performed the action |
| `actor.type` | `string` | Yes | Actor type (`user`, `admin`, `service`, `system`) |
| `actor.id` | `string` | Yes | Actor identifier |
| `actor.email` | `string` | No | Actor email (if applicable) |
| `actor.ip` | `string` | No | IP address |
| `actor.userAgent` | `string` | No | User agent string |
| `resource` | `object` | Yes | Affected resource |
| `resource.type` | `string` | Yes | Resource type |
| `resource.id` | `string` | Yes | Resource identifier |
| `resource.name` | `string` | No | Resource name |
| `action` | `object` | Yes | Action performed |
| `action.type` | `string` | Yes | Action type (`create`, `read`, `update`, `delete`, `login`, `logout`, `export`) |
| `action.status` | `string` | Yes | Action status (`success`, `failure`, `partial`) |
| `action.details` | `object` | No | Additional details |
| `changes` | `object` | No | For update actions, before/after values |
| `changes.before` | `object` | No | Previous state |
| `changes.after` | `object` | No | New state |
| `context` | `object` | No | Additional context |
| `context.service` | `string` | No | Service that generated the log |
| `context.requestId` | `string` | No | Request identifier |
| `context.sessionId` | `string` | No | Session identifier |
| `context.location` | `object` | No | Geographic location |
| `errorInfo` | `object` | No | Error details (if action failed) |
| `errorInfo.code` | `string` | No | Error code |
| `errorInfo.message` | `string` | No | Error message |
| `errorInfo.stack` | `string` | No | Stack trace |

#### Event Types

| Event Type | Description |
|------------|-------------|
| `user.login` | User login attempt |
| `user.logout` | User logout |
| `user.profile.update` | Profile update |
| `user.data.export` | User data export |
| `user.data.delete` | User data deletion |
| `admin.rule.create` | Rule creation |
| `admin.rule.update` | Rule modification |
| `admin.prompt.update` | Prompt modification |
| `admin.user.suspend` | User suspension |
| `admin.user.registration.approve` | Registration approved |
| `admin.user.registration.decline` | Registration declined |
| `admin.user.registration.bulk_approve` | Bulk registration approval |
| `admin.user.registration.bulk_decline` | Bulk registration decline |
| `admin.user.registration.reapprove` | Previously declined user re-approved |
| `system.config.change` | System configuration change |
| `system.model.deploy` | ML model deployment |
| `security.permission.change` | Permission change |
| `security.suspicious.activity` | Suspicious activity detected |

#### Example Document

```json
{
  "id": "log_abc123xyz",
  "timestamp": "2024-02-01T10:30:45Z",
  "eventType": "admin.rule.update",
  "category": "configuration",
  "severity": "info",
  "actor": {
    "type": "admin",
    "id": "admin_002",
    "email": "admin@example.com",
    "ip": "192.168.1.100",
    "userAgent": "Mozilla/5.0..."
  },
  "resource": {
    "type": "rule",
    "id": "rule_max_workout_duration",
    "name": "Maximum Workout Duration"
  },
  "action": {
    "type": "update",
    "status": "success",
    "details": {
      "fieldsModified": ["condition.value", "action.params.maxValue"]
    }
  },
  "changes": {
    "before": {
      "condition.value": 120,
      "action.params.maxValue": 120
    },
    "after": {
      "condition.value": 180,
      "action.params.maxValue": 180
    }
  },
  "context": {
    "service": "admin-service",
    "requestId": "req_xyz789",
    "sessionId": "session_admin_001",
    "location": {
      "country": "US",
      "region": "California"
    }
  },
  "errorInfo": null
}
```

#### Example Document (Failed Login)

```json
{
  "id": "log_security_001",
  "timestamp": "2024-02-01T11:15:30Z",
  "eventType": "user.login",
  "category": "authentication",
  "severity": "warning",
  "actor": {
    "type": "user",
    "id": "unknown",
    "email": "user@example.com",
    "ip": "203.0.113.50",
    "userAgent": "Mozilla/5.0..."
  },
  "resource": {
    "type": "authentication",
    "id": "auth_attempt_001"
  },
  "action": {
    "type": "login",
    "status": "failure",
    "details": {
      "attemptCount": 3,
      "method": "password"
    }
  },
  "changes": null,
  "context": {
    "service": "user-service",
    "requestId": "req_auth_456",
    "location": {
      "country": "Unknown",
      "region": "Unknown"
    }
  },
  "errorInfo": {
    "code": "AUTH_INVALID_CREDENTIALS",
    "message": "Invalid email or password"
  }
}
```

---

### system_config/{configId}

Collection storing system-wide configurations.

#### Schema

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `id` | `string` | Yes | Configuration identifier |
| `name` | `string` | Yes | Configuration name |
| `category` | `string` | Yes | Config category (`general`, `security`, `ai`, `integrations`, `limits`) |
| `values` | `object` | Yes | Configuration values |
| `environment` | `string` | Yes | Environment (`development`, `staging`, `production`) |
| `isEncrypted` | `boolean` | Yes | Whether values are encrypted |
| `lastModifiedBy` | `string` | Yes | Last modifier |
| `createdAt` | `timestamp` | Yes | Creation timestamp |
| `updatedAt` | `timestamp` | Yes | Last update timestamp |

#### Example Document

```json
{
  "id": "config_ai_models",
  "name": "AI Model Configuration",
  "category": "ai",
  "values": {
    "defaultChatModel": "claude-3-opus",
    "defaultEmbeddingModel": "text-embedding-ada-002",
    "maxTokensPerRequest": 4000,
    "rateLimitPerMinute": 60,
    "fallbackModel": "claude-3-sonnet"
  },
  "environment": "production",
  "isEncrypted": false,
  "lastModifiedBy": "admin_001",
  "createdAt": "2024-01-01T00:00:00Z",
  "updatedAt": "2024-01-20T10:00:00Z"
}
```

---

## Indexes

### Composite Indexes

| Collection | Fields | Order | Purpose |
|------------|--------|-------|---------|
| `rules` | `isActive`, `category`, `priority` | ASC, ASC, ASC | Active rules by category |
| `rules` | `scope`, `targetService`, `isActive` | ASC, ASC, ASC | Service-specific rules |
| `ai_prompts` | `status`, `category`, `targetModel` | ASC, ASC, ASC | Production prompts |
| `ai_prompts` | `status`, `version` | ASC, DESC | Latest version lookup |
| `audit_logs` | `eventType`, `timestamp` | ASC, DESC | Event-based queries |
| `audit_logs` | `actor.id`, `timestamp` | ASC, DESC | Actor activity |
| `audit_logs` | `category`, `severity`, `timestamp` | ASC, ASC, DESC | Security monitoring |
| `audit_logs` | `resource.type`, `resource.id`, `timestamp` | ASC, ASC, DESC | Resource audit trail |

### Single Field Indexes

| Collection | Field | Purpose |
|------------|-------|---------|
| `rules` | `isActive` | Active rule filtering |
| `rules` | `category` | Category filtering |
| `ai_prompts` | `status` | Status filtering |
| `ai_prompts` | `targetModel` | Model filtering |
| `audit_logs` | `timestamp` | Time-based queries |
| `audit_logs` | `severity` | Severity filtering |
| `audit_logs` | `eventType` | Event type filtering |

---

## Access Control Summary

> **Note**: Access control is handled at the application level via Firebase Auth JWT verification + FastAPI middleware. There are no Firestore security rules — PostgreSQL row-level access is enforced by the service layer.

- **rules**: Only admins can read/write rules. Services can read active rules.
- **ai_prompts**: Admins and ML engineers can read/write. Services can read production prompts.
- **audit_logs**: Only services can write audit logs. Only admins can read. Audit logs cannot be updated or deleted.
- **system_config**: Only super admins can write. Admins can read. Services can read their relevant configs.

---

## Data Validation Rules

### Rules
- `name` maximum length: 100 characters
- `description` maximum length: 500 characters
- `priority` must be between 1 and 1000
- `version` must be positive integer
- `effectiveUntil` must be after `effectiveFrom` if both are set

### AI Prompts
- `name` maximum length: 100 characters
- `content` maximum length: 20000 characters
- `config.temperature` must be between 0 and 2
- `config.maxTokens` must be between 1 and 100000
- `version` must follow semantic versioning

### Audit Logs
- Logs are immutable after creation
- `severity` must be one of: `info`, `warning`, `error`, `critical`
- `action.status` must be one of: `success`, `failure`, `partial`
- `timestamp` cannot be in the future

---

## Data Retention

| Collection | Retention Period | Notes |
|------------|------------------|-------|
| `rules` | Indefinite | All versions retained |
| `ai_prompts` | Indefinite | All versions retained |
| `audit_logs` | 7 years | Compliance requirement |
| `system_config` | Indefinite | Configuration history |

---

## Admin Dashboard Queries

### Common Queries

```javascript
// Get all active safety rules
db.collection('rules')
  .where('isActive', '==', true)
  .where('category', '==', 'safety')
  .orderBy('priority', 'asc')

// Get production prompts for a model
db.collection('ai_prompts')
  .where('status', '==', 'production')
  .where('targetModel', '==', 'claude-3-opus')

// Get recent security events
db.collection('audit_logs')
  .where('category', '==', 'authentication')
  .where('severity', 'in', ['warning', 'error', 'critical'])
  .orderBy('timestamp', 'desc')
  .limit(100)

// Get audit trail for a specific user
db.collection('audit_logs')
  .where('actor.id', '==', 'user_xyz789')
  .orderBy('timestamp', 'desc')
```

---

## User Registration Fields (Admin-Managed)

The Admin Service reads and updates the following fields on the `users/{uid}` collection (owned by User Service) for registration approval:

### Registration-Related Fields

| Field | Type | Updated By | Description |
|-------|------|-----------|-------------|
| `registrationStatus` | `string` | Admin Service | `pending`, `active`, `declined` |
| `approvedAt` | `timestamp` | Admin Service | Set when admin approves |
| `approvedBy` | `string` | Admin Service | Admin UID who approved |
| `declinedAt` | `timestamp` | Admin Service | Set when admin declines |
| `declinedBy` | `string` | Admin Service | Admin UID who declined |
| `declineReason` | `string` | Admin Service | Reason code for decline |
| `declineNotes` | `string` | Admin Service | Free-text notes from admin |
| `welcomeNote` | `string` | Admin Service | Optional message on approval |

### Decline Reason Codes

| Code | Description |
|------|-------------|
| `incomplete_info` | Registration missing required details |
| `suspected_fraud` | Suspicious registration patterns |
| `duplicate_account` | User already has an existing account |
| `eligibility_criteria` | Does not meet platform eligibility |
| `other` | Custom reason (notes required) |

### Admin Dashboard Queries for Registrations

```javascript
// Get pending registrations (oldest first)
db.collection('users')
  .where('registrationStatus', '==', 'pending')
  .orderBy('registeredAt', 'asc')

// Get declined registrations
db.collection('users')
  .where('registrationStatus', '==', 'declined')
  .orderBy('declinedAt', 'desc')

// Get registrations approved by a specific admin
db.collection('users')
  .where('approvedBy', '==', 'admin_001')
  .orderBy('approvedAt', 'desc')

// Count pending registrations
db.collection('users')
  .where('registrationStatus', '==', 'pending')
  .count()
```

---

## Related Services

- **All Services**: Consume rules and configurations
- **Chat Service**: Uses AI prompts for coaching
- **ML Prediction Service**: Uses model configurations
- **User Service**: Generates authentication audit logs, owns `users` collection
- **Knowledge Service**: AI prompt integration for RAG
- **Notification Service**: Sends email/push notifications on registration approval/decline
