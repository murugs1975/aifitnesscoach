# AI Fitness Coach Requirements

## Overview

This document outlines the functional and non-functional requirements for the AI Fitness Coach AI Fitness Coach.

## Implementation Status

| Feature | Status | Notes |
|---------|--------|-------|
| 1.1-1.3 User Management | Implemented | User list, search, status/tier/platform filters, detail page |
| 1.4 Registration Approval | Implemented | Approval queue, bulk actions, decline with reasons, SLA alerts, re-approval |
| 2. AI Prompt Management | UI Shell | Page exists with mock data; prompt editor not yet integrated with backend |
| 3.1-3.6 Rules Engine | Implemented | 6-step builder wizard, 6 categories, test panel, version history, rollback |
| 3.9 Rule Monitoring | Not Started | Planned for future release; stats available via test panel and audit logs |
| 4. Knowledge Base | UI Shell | Page exists with mock data; document upload/processing not yet integrated |
| 5. Analytics Dashboard | Implemented | Recharts charts, stats cards, time series data |
| 6. System Health | UI Shell | Page exists with mock data; real-time metrics not yet integrated |
| Audit Logs | Implemented | Log viewer, expandable details, category/severity filters, CSV export |
| RBAC | Implemented | admin/super_admin roles with ProtectedRoute component |

> **Development Mode:** All services currently use in-memory mock data with simulated delays (see `src/services/mock-data.ts`). For production, replace mock service implementations with real API calls via the Axios-based `src/services/api-client.ts`.

## Role-Based Access Control

### Roles

#### Admin
- View and manage user accounts
- View analytics dashboards
- Upload knowledge base documents
- View system health metrics
- Manage content and FAQs

#### Super Admin
- All Admin permissions, plus:
- Manage AI prompts and configurations
- Configure rules engine
- Manage admin user accounts
- Access audit logs
- System configuration settings
- Deploy configuration changes

### Permission Matrix

| Feature | Admin | Super Admin |
|---------|-------|-------------|
| View Users | Yes | Yes |
| Edit Users | Yes | Yes |
| Suspend Users | Yes | Yes |
| Delete Users | No | Yes |
| Approve/Decline Registrations | Yes | Yes |
| Bulk Approve/Decline Registrations | No | Yes |
| View Analytics | Yes | Yes |
| Export Analytics | Yes | Yes |
| Upload Knowledge Docs | Yes | Yes |
| Delete Knowledge Docs | No | Yes |
| View AI Prompts | Yes | Yes |
| Edit AI Prompts | No | Yes |
| View Rules | Yes | Yes |
| Create/Edit Rules | No | Yes |
| Activate/Deactivate Rules | No | Yes |
| Delete Rules | No | Yes |
| Test Rules | No | Yes |
| System Configuration | No | Yes |
| Manage Admins | No | Yes |
| View Audit Logs | No | Yes |

## Feature Requirements

### 1. User Management

#### 1.1 User List
- Display paginated list of all platform users
- Search by name, email, or user ID
- Filter by status (active, suspended, pending)
- Filter by subscription tier
- Sort by registration date, last active, name

#### 1.2 User Details
- View comprehensive user profile
- View activity history
- View subscription details
- View AI interaction history

#### 1.3 User Actions
- Edit user profile information
- Reset user password
- Suspend/unsuspend user account
- Delete user account (Super Admin only)
- Manage user subscription tier

#### 1.4 User Registration Approval

##### 1.4.1 Registration Queue
- Display list of pending user registrations awaiting approval
- Show registration details: name, email, timestamp, platform (iOS/Android/Web), email verification status
- Sort by registration date (oldest first by default)
- Filter by date range, platform, and email verification status
- Show pending count badge on Users navigation item
- Real-time updates when new registrations arrive

##### 1.4.2 Approval Workflow
- Review individual registration details before approving
- One-click approve with optional welcome note
- Approval changes user status from "pending" to "active"
- Automated email notification sent to user upon approval
- Push notification sent to user's registered device
- User can proceed to onboarding flow after approval
- Audit log entry created with admin ID and timestamp

##### 1.4.3 Decline Workflow
- Decline registration with mandatory reason selection
- Predefined decline reasons: Incomplete information, Suspected fraud, Duplicate account, Eligibility criteria not met, Other
- Optional free-text notes for additional context
- Decline changes user status from "pending" to "declined"
- Automated email notification sent to user with decline reason
- Declined users can re-register after addressing the issue
- Audit log entry created with admin ID, reason, and timestamp

##### 1.4.4 Bulk Operations
- Select multiple pending registrations via checkboxes
- Bulk approve selected registrations
- Bulk decline with shared reason
- Progress indicator during bulk processing
- Summary report showing success/failure count
- Maximum 100 registrations per bulk action (Super Admin only)

##### 1.4.5 Declined Registration Management
- View list of previously declined registrations
- View decline reason and admin notes
- Re-review and approve previously declined users
- Permanently delete declined user data (Super Admin only)

##### 1.4.6 Notifications and SLAs
- Dashboard widget showing pending registration count and average wait time
- Alert when pending registrations exceed configured threshold (e.g., > 50 pending)
- Alert when any registration has been pending for more than 24 hours
- Daily summary email to admins with pending registration count

### 2. AI Prompt Management

#### 2.1 Prompt Templates
- List all AI prompt templates
- Create new prompt templates
- Edit existing templates (Super Admin only)
- Version control for prompt changes
- A/B testing configuration

#### 2.2 Prompt Categories
- System prompts (core behavior)
- Fitness coaching prompts
- Nutrition guidance prompts
- Motivation and encouragement prompts
- Safety and disclaimer prompts

#### 2.3 Prompt Testing
- Live testing interface
- Preview AI responses
- Compare prompt versions
- Rollback to previous versions

### 3. Rules Engine

#### 3.1 Rule Types
- **Threshold Rules**: Enforce numeric limits (e.g., max workout duration, calorie limits)
- **Validation Rules**: Validate user input and data integrity
- **Feature Flag Rules**: Enable/disable features for specific user segments
- **Rate Limit Rules**: Control API and feature usage rates
- **Content Filter Rules**: Moderate AI-generated and user content
- **Safety Guardrail Rules**: Enforce health and safety limits on recommendations

#### 3.2 Rule Categories
- **Safety**: User safety and health limits (e.g., max heart rate, rest day enforcement)
- **Content**: Content moderation and filtering
- **Rate Limiting**: API and feature rate limits per user/tier
- **Feature Flags**: Feature toggles for gradual rollouts and A/B tests
- **AI Behavior**: AI response behavior configuration (tone, topics, boundaries)
- **Compliance**: Regulatory compliance rules (GDPR, health data)

#### 3.3 Rule Management
- Create new rules via step-by-step rule builder
- Edit existing rules with version tracking
- Enable/disable rules with immediate propagation
- Set rule priorities (1-1000, lower = higher priority)
- Duplicate existing rules as templates
- Soft-delete rules (retained for audit, not permanently removed)
- Bulk enable/disable rules by category

#### 3.4 Rule Conditions
- **Field-based**: Evaluate specific data fields (user attributes, request data)
- **Operators**: eq, ne, gt, gte, lt, lte, in, contains, regex
- **User attributes**: Age, fitness level, goals, subscription tier, location
- **Time-based**: Effective from/until dates, day-of-week, time-of-day
- **Usage patterns**: Session count, feature usage frequency, last active
- **Content type**: Message content, workout type, nutrition data

#### 3.5 Rule Actions
- **Allow**: Permit the action/request
- **Deny**: Block the action with configurable error message
- **Modify**: Alter values (e.g., cap workout duration)
- **Alert**: Trigger admin notification without blocking
- **Log**: Record event for analytics without user impact

#### 3.6 Rule Scope
- **Global**: Applies to all users and services
- **Service**: Applies to a specific backend service
- **User Segment**: Applies to users matching segment criteria (subscription tier, app version, etc.)

#### 3.7 Rule Testing and Simulation
- Test individual rules with simulated input data
- View test result: whether rule would trigger and what action would be taken
- Test multiple rules together to check for conflicts
- Dry-run mode: enable rule in monitoring-only mode before full activation
- View rule execution logs and statistics

#### 3.8 Rule Version History
- Automatic versioning on every save
- View complete change history with timestamps and authors
- Compare any two versions side by side (diff view)
- Rollback to any previous version
- Version notes/comments for documenting changes

#### 3.9 Rule Monitoring
- Dashboard showing active rule count by category
- Rule execution statistics (trigger count, action count)
- Rules that have not triggered in 30+ days flagged for review
- Conflicting rules detection and alerting

### 4. Knowledge Base Management

#### 4.1 Document Management
- Upload documents (PDF, DOC, TXT, MD)
- Organize documents by category
- Tag documents for searchability
- Version control for documents

#### 4.2 Categories
- Exercise guides
- Nutrition information
- Safety guidelines
- Medical disclaimers
- FAQ content

#### 4.3 Content Processing
- Automatic text extraction
- Indexing for AI retrieval
- Content validation
- Duplicate detection

### 5. Analytics Dashboard

#### 5.1 User Analytics
- Total registered users
- Daily/weekly/monthly active users
- User retention rates
- User growth trends
- Geographic distribution

#### 5.2 Engagement Analytics
- Average session duration
- Messages per session
- Feature usage breakdown
- Peak usage times
- User satisfaction scores

#### 5.3 AI Performance Analytics
- Response time metrics
- Response quality scores
- Error rates
- Token usage
- Cost per interaction

#### 5.4 Business Analytics
- Subscription conversion rates
- Revenue metrics
- Churn rates
- Customer lifetime value

### 6. System Health Monitoring

#### 6.1 Real-time Metrics
- API response times
- Error rates by endpoint
- Active connections
- Database performance
- Cache hit rates

#### 6.2 Alerts
- Configure alert thresholds
- Email/SMS notifications
- Slack integration
- Alert history and resolution tracking

#### 6.3 Logs
- Application logs viewer
- Error log analysis
- Audit trail for admin actions
- Log export functionality

## Non-Functional Requirements

### Performance
- Page load time < 2 seconds
- API response time < 500ms
- Support 100+ concurrent admin users
- Real-time updates for critical metrics

### Security
- HTTPS encryption required
- Firebase Authentication integration
- Session timeout after 30 minutes of inactivity
- IP-based access restrictions (optional)
- All actions logged for audit

### Accessibility
- WCAG 2.1 AA compliance
- Keyboard navigation support
- Screen reader compatibility
- High contrast mode option

### Browser Support
- Chrome (latest 2 versions)
- Firefox (latest 2 versions)
- Safari (latest 2 versions)
- Edge (latest 2 versions)

### Mobile Responsiveness
- Tablet support (iPad, Android tablets)
- Limited mobile support for critical functions
- Full functionality on desktop (primary target)
