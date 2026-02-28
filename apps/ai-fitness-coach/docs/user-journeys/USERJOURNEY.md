# AI Fitness Coach User Journeys

This document describes the key user journeys for administrators using the AI Fitness Coach AI Fitness Coach.

## Table of Contents

1. [Admin Login Flow](#1-admin-login-flow)
2. [Managing Users](#2-managing-users)
3. [Editing AI Prompts](#3-editing-ai-prompts)
4. [Viewing Analytics Dashboard](#4-viewing-analytics-dashboard)
5. [Uploading Knowledge Documents](#5-uploading-knowledge-documents)
6. [Rule Configuration and Management](#6-rule-configuration-and-management)
7. [User Registration Approval](#7-user-registration-approval)

---

## 1. Admin Login Flow

### Actors
- Admin or Super Admin user

### Preconditions
- User has valid admin credentials
- Firebase Authentication is configured

### Journey Steps

```
[Start]
    |
    v
[Navigate to AI Fitness Coach URL]
    |
    v
[Display Login Page]
    |
    +---> [Enter Email Address]
    |         |
    |         v
    |     [Enter Password]
    |         |
    |         v
    |     [Click "Sign In" Button]
    |         |
    |         v
    +---> [Firebase Authentication]
              |
              +---> [Invalid Credentials] ---> [Show Error Message] ---> [Return to Login]
              |
              +---> [Valid Credentials]
                        |
                        v
                    [Verify Admin Role]
                        |
                        +---> [Not Admin] ---> [Show "Unauthorized" Message] ---> [Logout]
                        |
                        +---> [Is Admin]
                                  |
                                  v
                              [Redirect to Dashboard]
                                  |
                                  v
                              [End - User Logged In]
```

### Success Criteria
- Admin is authenticated and redirected to dashboard
- Session is created with appropriate permissions
- Last login timestamp is recorded

### Error Scenarios
- Invalid email/password: Show specific error message
- Account locked: Show message to contact support
- Network error: Show retry option
- Unauthorized role: Logout and show access denied message

---

## 2. Managing Users

### Actors
- Admin or Super Admin

### Preconditions
- Admin is logged in
- Admin has user management permissions

### Journey Steps

```
[Dashboard]
    |
    v
[Click "Users" in Navigation]
    |
    v
[Display User List Page]
    |
    +---> [Search/Filter Users]
    |         |
    |         v
    |     [Enter search term or select filters]
    |         |
    |         v
    |     [Display filtered results]
    |
    +---> [View User Details]
    |         |
    |         v
    |     [Click on user row]
    |         |
    |         v
    |     [Display User Detail Modal/Page]
    |         |
    |         +---> [View Activity History]
    |         +---> [View Subscription Info]
    |         +---> [View AI Interactions]
    |
    +---> [Edit User]
    |         |
    |         v
    |     [Click "Edit" button]
    |         |
    |         v
    |     [Display Edit Form]
    |         |
    |         v
    |     [Modify user information]
    |         |
    |         v
    |     [Click "Save"]
    |         |
    |         +---> [Validation Error] ---> [Show errors] ---> [Return to form]
    |         |
    |         +---> [Success] ---> [Show success toast] ---> [Return to user list]
    |
    +---> [Suspend User]
    |         |
    |         v
    |     [Click "Suspend" button]
    |         |
    |         v
    |     [Display Confirmation Dialog]
    |         |
    |         v
    |     [Enter suspension reason]
    |         |
    |         v
    |     [Confirm suspension]
    |         |
    |         v
    |     [User status updated to "Suspended"]
    |         |
    |         v
    |     [Notification sent to user]
    |
    +---> [Delete User] (Super Admin only)
              |
              v
          [Click "Delete" button]
              |
              v
          [Display Warning Dialog]
              |
              v
          [Type user email to confirm]
              |
              v
          [Click "Delete Permanently"]
              |
              v
          [User data anonymized/deleted]
```

### Success Criteria
- User list loads within 2 seconds
- Search returns results in real-time
- Edit changes are persisted immediately
- Suspension triggers user notification
- All actions are logged in audit trail

---

## 3. Editing AI Prompts

### Actors
- Super Admin only

### Preconditions
- Super Admin is logged in
- AI Prompt management access granted

### Journey Steps

```
[Dashboard]
    |
    v
[Click "AI Configuration" in Navigation]
    |
    v
[Display AI Prompts List]
    |
    +---> [Browse prompts by category]
    |         |
    |         v
    |     [Click category tab]
    |         |
    |         v
    |     [Display prompts in category]
    |
    +---> [Select Prompt to Edit]
              |
              v
          [Click on prompt card]
              |
              v
          [Display Prompt Editor]
              |
              +---> [View Version History]
              |         |
              |         v
              |     [List of previous versions]
              |         |
              |         v
              |     [Select version to compare]
              |
              +---> [Edit Prompt Content]
              |         |
              |         v
              |     [Modify prompt text]
              |         |
              |         v
              |     [Add/edit variables]
              |         |
              |         v
              |     [Set prompt parameters]
              |
              +---> [Test Prompt]
              |         |
              |         v
              |     [Click "Test" button]
              |         |
              |         v
              |     [Enter test input]
              |         |
              |         v
              |     [View AI response preview]
              |         |
              |         v
              |     [Adjust prompt if needed]
              |
              +---> [Save Changes]
                        |
                        v
                    [Click "Save Draft" or "Publish"]
                        |
                        +---> [Save Draft]
                        |         |
                        |         v
                        |     [Changes saved as draft]
                        |         |
                        |         v
                        |     [Show success message]
                        |
                        +---> [Publish]
                                  |
                                  v
                              [Display Publish Confirmation]
                                  |
                                  v
                              [Confirm publish]
                                  |
                                  v
                              [New version created]
                                  |
                                  v
                              [Prompt active in production]
```

### Success Criteria
- Prompt editor loads current version
- Test feature shows accurate preview
- Version history is complete
- Published prompts activate immediately
- Rollback option available if issues arise

### Important Notes
- Always test prompts before publishing
- Document changes in version notes
- Monitor AI performance after publishing

---

## 4. Viewing Analytics Dashboard

### Actors
- Admin or Super Admin

### Preconditions
- Admin is logged in
- Analytics data is available

### Journey Steps

```
[Dashboard]
    |
    v
[Click "Analytics" in Navigation]
    |
    v
[Display Analytics Overview]
    |
    +---> [View Summary Cards]
    |         |
    |         v
    |     [Total Users, Active Users, Sessions, Revenue]
    |         |
    |         v
    |     [Compare with previous period]
    |
    +---> [Select Date Range]
    |         |
    |         v
    |     [Click date picker]
    |         |
    |         v
    |     [Select preset or custom range]
    |         |
    |         v
    |     [Dashboard updates with new data]
    |
    +---> [View User Analytics]
    |         |
    |         v
    |     [Click "Users" tab]
    |         |
    |         v
    |     [Display user growth chart]
    |         |
    |         v
    |     [View retention cohorts]
    |         |
    |         v
    |     [Analyze user demographics]
    |
    +---> [View Engagement Analytics]
    |         |
    |         v
    |     [Click "Engagement" tab]
    |         |
    |         v
    |     [Display session metrics]
    |         |
    |         v
    |     [View feature usage breakdown]
    |         |
    |         v
    |     [Analyze peak usage times]
    |
    +---> [View AI Performance]
    |         |
    |         v
    |     [Click "AI Performance" tab]
    |         |
    |         v
    |     [Display response time chart]
    |         |
    |         v
    |     [View error rates]
    |         |
    |         v
    |     [Monitor token usage and costs]
    |
    +---> [Export Data]
              |
              v
          [Click "Export" button]
              |
              v
          [Select export format (CSV, PDF)]
              |
              v
          [Select data to include]
              |
              v
          [Download file]
```

### Success Criteria
- Dashboard loads within 3 seconds
- Charts render correctly
- Date filtering works accurately
- Export generates valid files
- Data refreshes automatically

### Key Metrics Displayed
- Daily/Weekly/Monthly Active Users
- User retention rate
- Average session duration
- AI response times
- Error rates
- Revenue trends

---

## 5. Uploading Knowledge Documents

### Actors
- Admin or Super Admin

### Preconditions
- Admin is logged in
- Knowledge base feature is enabled
- Document meets format requirements

### Journey Steps

```
[Dashboard]
    |
    v
[Click "Knowledge Base" in Navigation]
    |
    v
[Display Knowledge Base Page]
    |
    +---> [Browse Existing Documents]
    |         |
    |         v
    |     [View documents by category]
    |         |
    |         v
    |     [Search documents]
    |         |
    |         v
    |     [Preview document content]
    |
    +---> [Upload New Document]
              |
              v
          [Click "Upload Document" button]
              |
              v
          [Display Upload Modal]
              |
              v
          [Select or drag file]
              |
              +---> [Invalid format] ---> [Show error] ---> [Return to modal]
              |
              +---> [Valid format]
                        |
                        v
                    [File uploaded to staging]
                        |
                        v
                    [Display metadata form]
                        |
                        v
                    [Enter document title]
                        |
                        v
                    [Select category]
                        |
                        v
                    [Add tags (optional)]
                        |
                        v
                    [Add description]
                        |
                        v
                    [Click "Process & Save"]
                        |
                        v
                    [Document processing started]
                        |
                        v
                    [Text extraction]
                        |
                        v
                    [Content indexing]
                        |
                        v
                    [AI embedding generation]
                        |
                        v
                    [Processing complete]
                        |
                        v
                    [Document available in knowledge base]
                        |
                        v
                    [Show success message]
```

### Supported File Formats
- PDF (.pdf)
- Microsoft Word (.doc, .docx)
- Plain Text (.txt)
- Markdown (.md)
- Rich Text (.rtf)

### File Size Limits
- Maximum file size: 25 MB
- Maximum pages (PDF): 100 pages

### Success Criteria
- File uploads successfully
- Text extraction is accurate
- Document is searchable within 5 minutes
- AI can reference document content
- Version history is maintained

### Error Handling
- Upload timeout: Show retry option
- Processing failure: Queue for manual review
- Duplicate detection: Prompt user to confirm or cancel

---

## 6. Rule Configuration and Management

### Actors
- Super Admin only

### Preconditions
- Super Admin is logged in
- Rules engine management access granted

### Journey Steps

```
[Dashboard]
    |
    v
[Click "Rules Engine" in Navigation]
    |
    v
[Display Rules List Page]
    |
    +---> [Browse Rules]
    |         |
    |         v
    |     [Filter by category (Safety, Content, Rate Limiting, Feature Flags, AI Behavior, Compliance)]
    |         |
    |         v
    |     [Filter by status (Active/Inactive)]
    |         |
    |         v
    |     [Search by name or description]
    |         |
    |         v
    |     [Display filtered rules with priority ordering]
    |
    +---> [Create New Rule]
    |         |
    |         v
    |     [Click "Create Rule" button]
    |         |
    |         v
    |     [Display Rule Builder Form]
    |         |
    |         v
    |     [Step 1: Basic Information]
    |         |  - Enter rule name
    |         |  - Enter description
    |         |  - Select category
    |         |  - Select rule type (Threshold, Validation, Feature Flag, Rate Limit, Content Filter)
    |         |
    |         v
    |     [Step 2: Scope & Target]
    |         |  - Select scope (Global, Service, User Segment)
    |         |  - If Service: select target service
    |         |  - If User Segment: define segment criteria
    |         |
    |         v
    |     [Step 3: Condition Configuration]
    |         |  - Select field to evaluate
    |         |  - Select operator (equals, greater than, less than, contains, etc.)
    |         |  - Enter comparison value
    |         |
    |         v
    |     [Step 4: Action Configuration]
    |         |  - Select action type (Allow, Deny, Modify, Alert, Log)
    |         |  - Configure action parameters
    |         |
    |         v
    |     [Step 5: Priority & Scheduling]
    |         |  - Set priority level (1-1000)
    |         |  - Set effective from date (optional)
    |         |  - Set expiration date (optional)
    |         |  - Add tags and notes
    |         |
    |         v
    |     [Review Rule Summary]
    |         |
    |         +---> [Save as Inactive] ---> [Rule saved, not yet active]
    |         |
    |         +---> [Save & Activate] ---> [Confirmation dialog] ---> [Rule active in production]
    |
    +---> [Edit Existing Rule]
    |         |
    |         v
    |     [Click on rule row or "Edit" button]
    |         |
    |         v
    |     [Display Rule Editor with current values]
    |         |
    |         v
    |     [Modify rule fields]
    |         |
    |         v
    |     [Click "Save Changes"]
    |         |
    |         +---> [Validation Error] ---> [Show errors] ---> [Return to form]
    |         |
    |         +---> [Success] ---> [Version incremented] ---> [Show success toast]
    |
    +---> [Test Rule]
    |         |
    |         v
    |     [Click "Test" button on a rule]
    |         |
    |         v
    |     [Display Rule Testing Panel]
    |         |
    |         v
    |     [Enter test input data (simulated user/request)]
    |         |
    |         v
    |     [Click "Run Test"]
    |         |
    |         v
    |     [Display test result: Would trigger / Would not trigger]
    |         |
    |         v
    |     [Show action that would be taken]
    |
    +---> [Enable/Disable Rule]
    |         |
    |         v
    |     [Toggle active status switch]
    |         |
    |         v
    |     [Confirmation dialog: "Are you sure you want to enable/disable this rule?"]
    |         |
    |         v
    |     [Rule status updated]
    |         |
    |         v
    |     [Audit log entry created]
    |
    +---> [View Rule History]
    |         |
    |         v
    |     [Click "History" tab on rule detail]
    |         |
    |         v
    |     [Display version history with timestamps and authors]
    |         |
    |         v
    |     [Compare versions side by side]
    |         |
    |         v
    |     [Optionally rollback to previous version]
    |
    +---> [Delete Rule] (Super Admin only)
              |
              v
          [Click "Delete" button]
              |
              v
          [Confirmation dialog with rule name]
              |
              v
          [Rule soft-deleted (marked as deleted, retained for audit)]
```

### Success Criteria
- Rules list loads with proper categorization and filtering
- Rule builder validates all fields before saving
- Test feature accurately simulates rule execution
- Enable/disable takes effect immediately across services
- Version history tracks all changes with author attribution
- All rule actions are logged in the audit trail

### Important Notes
- Always test rules before activating in production
- Rules with lower priority numbers take precedence
- Disabling a rule does not delete it; it can be re-enabled
- Rule changes propagate to all consuming services within 60 seconds
- Safety category rules require additional confirmation before modification

---

## 7. User Registration Approval

### Actors
- Admin or Super Admin

### Preconditions
- Admin is logged in
- User registration approval feature is enabled
- New user has submitted registration through the mobile app

### Overview
When a new user registers through the mobile app, their account is created in a "pending" state. The user cannot proceed with onboarding or use the app until an admin reviews and approves their registration. This gives administrators control over who accesses the platform.

### Journey Steps

```
[Dashboard]
    |
    v
[Notification badge on "Users" nav item shows pending count]
    |
    v
[Click "Users" in Navigation]
    |
    v
[Display User List Page with "Pending Registrations" tab highlighted]
    |
    +---> [View Pending Registrations]
    |         |
    |         v
    |     [Click "Pending Registrations" tab]
    |         |
    |         v
    |     [Display list of pending users sorted by registration date]
    |         |  - User name
    |         |  - Email address
    |         |  - Registration date/time
    |         |  - Registration source (iOS, Android, Web)
    |         |
    |         v
    |     [Filter by registration date range]
    |         |
    |         v
    |     [Search by name or email]
    |
    +---> [Review Individual Registration]
    |         |
    |         v
    |     [Click on pending user row]
    |         |
    |         v
    |     [Display Registration Detail Panel]
    |         |  - Full name
    |         |  - Email address
    |         |  - Registration timestamp
    |         |  - Device/platform information
    |         |  - IP address / location (if available)
    |         |  - Email verification status
    |         |
    |         v
    |     [Admin reviews the registration details]
    |         |
    |         +---> [Approve Registration]
    |         |         |
    |         |         v
    |         |     [Click "Approve" button]
    |         |         |
    |         |         v
    |         |     [Confirmation dialog: "Approve registration for {user_name}?"]
    |         |         |
    |         |         v
    |         |     [Optional: Add welcome note]
    |         |         |
    |         |         v
    |         |     [Click "Confirm Approval"]
    |         |         |
    |         |         v
    |         |     [User status changed to "active"]
    |         |         |
    |         |         v
    |         |     [Approval notification email sent to user]
    |         |         |  - "Your registration has been approved"
    |         |         |  - "You can now log in and start your fitness journey"
    |         |         |
    |         |         v
    |         |     [Push notification sent to user's device]
    |         |         |
    |         |         v
    |         |     [Audit log entry created]
    |         |         |
    |         |         v
    |         |     [Return to pending list (user removed from pending)]
    |         |
    |         +---> [Decline Registration]
    |                   |
    |                   v
    |               [Click "Decline" button]
    |                   |
    |                   v
    |               [Display Decline Dialog]
    |                   |
    |                   v
    |               [Select decline reason from predefined list:]
    |                   |  - Incomplete information
    |                   |  - Suspected fraudulent account
    |                   |  - Duplicate account
    |                   |  - Does not meet eligibility criteria
    |                   |  - Other (free text)
    |                   |
    |                   v
    |               [Enter additional notes (optional)]
    |                   |
    |                   v
    |               [Click "Confirm Decline"]
    |                   |
    |                   v
    |               [User status changed to "declined"]
    |                   |
    |                   v
    |               [Decline notification email sent to user]
    |                   |  - "Your registration could not be approved"
    |                   |  - Includes decline reason (if appropriate)
    |                   |  - "Contact support if you believe this is an error"
    |                   |
    |                   v
    |               [Audit log entry created with decline reason]
    |                   |
    |                   v
    |               [Return to pending list (user removed from pending)]
    |
    +---> [Bulk Actions]
    |         |
    |         v
    |     [Select multiple pending registrations via checkboxes]
    |         |
    |         v
    |     [Click "Bulk Approve" or "Bulk Decline"]
    |         |
    |         v
    |     [Confirmation dialog showing selected count]
    |         |  - Bulk Approve: "Approve {n} registrations?"
    |         |  - Bulk Decline: "Decline {n} registrations?" + select reason
    |         |
    |         v
    |     [Process all selected registrations]
    |         |
    |         v
    |     [Show progress bar during processing]
    |         |
    |         v
    |     [Summary: "{n} approved/declined successfully, {m} failed"]
    |
    +---> [View Declined Registrations]
              |
              v
          [Click "Declined" tab]
              |
              v
          [Display list of previously declined registrations]
              |
              v
          [Click on declined user]
              |
              v
          [View decline reason and admin notes]
              |
              +---> [Re-review and Approve] (if user re-applies or admin reconsiders)
              |         |
              |         v
              |     [Click "Approve" on declined user]
              |         |
              |         v
              |     [Same approval flow as above]
              |
              +---> [Permanently Delete] (Super Admin only)
                        |
                        v
                    [Delete user data permanently]
```

### User-Side Flow (Mobile App)

```
[User opens mobile app]
    |
    v
[User registers with email/password or social auth]
    |
    v
[Registration submitted successfully]
    |
    v
[Display "Registration Pending" screen]
    |  - "Your registration is being reviewed"
    |  - "You will receive a notification once approved"
    |  - "This typically takes less than 24 hours"
    |
    v
[User cannot access onboarding or main app features]
    |
    +---> [Registration Approved]
    |         |
    |         v
    |     [User receives push notification + email]
    |         |
    |         v
    |     [User opens app]
    |         |
    |         v
    |     [Redirect to onboarding flow]
    |         |
    |         v
    |     [User continues normal journey]
    |
    +---> [Registration Declined]
              |
              v
          [User receives email notification with reason]
              |
              v
          [User opens app]
              |
              v
          [Display "Registration Declined" screen]
              |  - Shows decline reason
              |  - "Contact support for assistance"
              |  - Option to re-register with different information
```

### Success Criteria
- Pending registrations appear within seconds of user sign-up
- Admin can approve/decline within 2 clicks
- Notification badge accurately reflects pending count
- Approval/decline emails are sent within 30 seconds
- Push notifications delivered to user's device
- Bulk actions process efficiently (up to 100 at a time)
- Declined users can re-apply after addressing the decline reason
- All approval/decline actions are logged in the audit trail
- Average registration review time is tracked in analytics

### Error Scenarios
- Email notification failure: Retry 3 times, then queue for manual follow-up
- Push notification failure: Log warning, user can still check status in app
- Concurrent approval: If two admins try to approve/decline the same user simultaneously, second action shows "Already processed" message
- Network error during bulk action: Show partial success summary with retry option for failed items

---

## Additional Notes

### Session Management
- Sessions timeout after 30 minutes of inactivity
- "Remember me" extends session to 7 days
- Forced logout on password change

### Audit Logging
All significant actions are logged including:
- User modifications
- User registration approvals and declines (with reasons)
- Prompt changes
- Rule creation, modification, activation, and deactivation
- Document uploads
- Configuration changes
- Login/logout events

### Mobile Considerations
- User journeys optimized for desktop
- Critical functions accessible on tablet
- Mobile support limited to viewing only
