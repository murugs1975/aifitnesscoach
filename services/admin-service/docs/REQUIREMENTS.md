# Admin Service Requirements

## Overview

This document outlines the comprehensive requirements for the Admin Service, which provides administrative capabilities for the AI Fitness Coach platform.

---

## Admin Features

### User Management (A-001 to A-010)

| ID | Feature | Description | Priority |
|----|---------|-------------|----------|
| A-001 | User Dashboard | Paginated list of all users with search and filter capabilities | High |
| A-002 | User Search | Search users by email, name, or ID | High |
| A-003 | User Details View | View complete user profile and activity history | High |
| A-004 | User Status Management | Enable/disable user accounts | High |
| A-005 | User Role Assignment | Assign or revoke admin roles | High |
| A-006 | User Activity Logs | View individual user's activity history | Medium |
| A-007 | Bulk User Export | Export user data to CSV/JSON | Medium |
| A-008 | User Metrics | View user engagement metrics | Medium |
| A-009 | User Notes | Add internal notes to user profiles | Low |
| A-010 | User Communication | Send notifications to specific users | Low |

### User Registration Approval (A-044 to A-052)

| ID | Feature | Description | Priority |
|----|---------|-------------|----------|
| A-044 | Pending Queue | API to list pending user registrations sorted by registration date | High |
| A-045 | Registration Detail | API to view full registration details (name, email, platform, device info, email verification status) | High |
| A-046 | Approve Registration | API to approve pending registration, update user status to "active", trigger email and push notification | High |
| A-047 | Decline Registration | API to decline registration with mandatory reason code and optional notes, trigger email notification | High |
| A-048 | Bulk Approve | API to approve multiple registrations in a single operation (max 100) | High |
| A-049 | Bulk Decline | API to decline multiple registrations with a shared reason (max 100) | High |
| A-050 | Decline Reasons | Predefined decline reason codes: `incomplete_info`, `suspected_fraud`, `duplicate_account`, `eligibility_criteria`, `other` | Medium |
| A-051 | Re-approve Declined | API to re-approve a previously declined registration, changing status from "declined" to "active" | Medium |
| A-052 | Registration Analytics | API to return pending count, average approval time, approval/decline rates | Medium |

### AI Prompt Management (A-011 to A-020)

| ID | Feature | Description | Priority |
|----|---------|-------------|----------|
| A-011 | Prompt List | View all AI prompts organized by category | High |
| A-012 | Prompt Editor | Create and edit AI prompts with preview | High |
| A-013 | Prompt Versioning | Track version history of prompts | High |
| A-014 | Prompt Categories | Organize prompts by category (workout, nutrition, motivation) | High |
| A-015 | Prompt Variables | Define and manage prompt variables/placeholders | Medium |
| A-016 | Prompt Testing | Test prompts with sample inputs before deployment | Medium |
| A-017 | Prompt Activation | Activate/deactivate prompts without deletion | Medium |
| A-018 | Prompt Templates | Create reusable prompt templates | Medium |
| A-019 | Prompt Analytics | View usage statistics for each prompt | Low |
| A-020 | Prompt Import/Export | Import/export prompts in JSON format | Low |

### Rules Engine Configuration (A-021 to A-027)

| ID | Feature | Description | Priority |
|----|---------|-------------|----------|
| A-021 | Rules Dashboard | Overview of all active rules | High |
| A-022 | Rule Creation | Create new business rules via UI | High |
| A-023 | Rule Conditions | Define conditions using logical operators | High |
| A-024 | Rule Actions | Define actions triggered by rules | High |
| A-025 | Rule Priority | Set execution priority for overlapping rules | Medium |
| A-026 | Rule Testing | Test rules against sample scenarios | Medium |
| A-027 | Rule Logging | Log rule executions for debugging | Medium |

### Knowledge Base Management (A-028 to A-033)

| ID | Feature | Description | Priority |
|----|---------|-------------|----------|
| A-028 | Document Upload | Upload documents (PDF, TXT, MD) to knowledge base | High |
| A-029 | Document List | View all knowledge base documents | High |
| A-030 | Document Categories | Organize documents by category | High |
| A-031 | Document Metadata | Manage document metadata and tags | Medium |
| A-032 | Document Versioning | Track document versions | Medium |
| A-033 | Document Search | Search within knowledge base content | Medium |

### Analytics & Reporting (A-034 to A-038)

| ID | Feature | Description | Priority |
|----|---------|-------------|----------|
| A-034 | Analytics Dashboard | Overview dashboard with key metrics | High |
| A-035 | User Analytics | User registration, retention, engagement metrics | High |
| A-036 | AI Usage Analytics | AI interaction metrics, response quality | High |
| A-037 | System Analytics | API usage, error rates, performance metrics | Medium |
| A-038 | Custom Reports | Generate custom reports with date ranges | Medium |

### Audit & Compliance (A-039 to A-043)

| ID | Feature | Description | Priority |
|----|---------|-------------|----------|
| A-039 | Audit Log Viewer | View all system audit logs | High |
| A-040 | Audit Search | Search audit logs by user, action, date | High |
| A-041 | Audit Export | Export audit logs for compliance | High |
| A-042 | Audit Retention | Configure audit log retention periods | Medium |
| A-043 | Compliance Reports | Generate compliance reports | Medium |

---

## Role-Based Access Control Requirements

### RBAC-001: Role Definitions

The system must support the following roles:

| Role | Description | Access Level |
|------|-------------|--------------|
| `user` | Standard platform user | No admin access |
| `admin` | Full administrative access | All admin features |
| `super_admin` | System owner with elevated privileges | All features + system config |

### RBAC-002: Authentication Requirements

- All admin endpoints MUST require a valid Firebase Auth token
- Tokens MUST be validated server-side using Firebase Admin SDK
- Expired or invalid tokens MUST return HTTP 401 Unauthorized

### RBAC-003: Authorization Requirements

- All admin endpoints MUST verify the user has `admin` or `super_admin` role
- Role information MUST be stored in Firebase custom claims
- Missing or insufficient role MUST return HTTP 403 Forbidden

### RBAC-004: Role Assignment

- Only `super_admin` users can assign/revoke the `admin` role
- Role changes MUST be logged in the audit trail
- Role changes take effect immediately (no token refresh required on server)

### RBAC-005: Session Management

- Admin sessions MUST have a maximum duration of 8 hours
- Inactive sessions MUST timeout after 30 minutes
- Session termination MUST be logged

---

## Audit Logging Requirements

### AUDIT-001: Log Content

All audit log entries MUST contain:

| Field | Description | Required |
|-------|-------------|----------|
| `timestamp` | ISO 8601 timestamp of the action | Yes |
| `user_id` | ID of the user performing the action | Yes |
| `user_email` | Email of the user performing the action | Yes |
| `action` | Type of action performed | Yes |
| `resource_type` | Type of resource affected | Yes |
| `resource_id` | ID of the affected resource | Yes |
| `ip_address` | IP address of the request | Yes |
| `user_agent` | User agent of the request | Yes |
| `request_id` | Unique request identifier | Yes |
| `changes` | Before/after values for modifications | Conditional |
| `status` | Success/failure status | Yes |
| `error_message` | Error details if failed | Conditional |

### AUDIT-002: Logged Actions

The following actions MUST be logged:

**User Management**
- User account status changes
- User role assignments/revocations
- User profile updates by admin
- Registration approvals (with admin ID and timestamp)
- Registration declines (with admin ID, reason code, and notes)
- Bulk registration approvals/declines (with count and admin ID)

**AI Configuration**
- Prompt creation, modification, deletion
- Rule creation, modification, deletion
- Prompt/rule activation/deactivation

**Knowledge Base**
- Document uploads
- Document deletions
- Document metadata changes

**System**
- Admin login/logout
- Configuration changes
- Export operations

### AUDIT-003: Log Storage

- Audit logs MUST be stored in PostgreSQL in the `audit_logs` table
- Logs MUST be immutable (no updates or deletes allowed via API)
- Logs MUST be retained for a minimum of 2 years
- Logs older than retention period MAY be archived to cold storage

### AUDIT-004: Log Access

- Only `admin` and `super_admin` users can view audit logs
- Audit log queries MUST be paginated (max 100 entries per page)
- Audit log exports MUST be logged as an audit event

### AUDIT-005: Log Integrity

- Each log entry MUST have a unique, sequential ID
- Log entries MUST include a hash for integrity verification
- Any tampering attempts MUST be detectable

---

## Non-Functional Requirements

### Performance

| Metric | Requirement |
|--------|-------------|
| API Response Time | < 500ms for 95th percentile |
| Dashboard Load Time | < 2 seconds |
| Search Response | < 1 second |
| Export Generation | < 30 seconds for up to 10,000 records |

### Availability

| Metric | Requirement |
|--------|-------------|
| Uptime | 99.5% availability |
| Planned Maintenance | During off-peak hours with 24h notice |
| Recovery Time | < 1 hour for critical failures |

### Security

| Requirement | Description |
|-------------|-------------|
| Encryption in Transit | TLS 1.2+ for all communications |
| Encryption at Rest | AES-256 for sensitive data |
| Input Validation | All inputs sanitized and validated |
| Rate Limiting | 100 requests/minute per admin user |

### Compliance

| Standard | Requirement |
|----------|-------------|
| GDPR | User data export and deletion capabilities |
| SOC 2 | Audit logging and access controls |
| HIPAA | (If health data) Appropriate safeguards |
