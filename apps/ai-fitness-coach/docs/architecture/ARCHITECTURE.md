# AI Fitness Coach Architecture

## Overview

The AI Fitness Coach is a React-based administrative dashboard for the AI Fitness Coach platform. It provides comprehensive management capabilities for users, rules engine configuration, knowledge base content, analytics visualization, and audit log monitoring.

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              AI Fitness Coach                                    │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                         Presentation Layer                           │   │
│  │  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐ ┌─────────────┐   │   │
│  │  │    Pages    │ │  Layouts    │ │ Components  │ │    Forms    │   │   │
│  │  └─────────────┘ └─────────────┘ └─────────────┘ └─────────────┘   │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                    │                                        │
│                                    ▼                                        │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                          State Management                            │   │
│  │  ┌─────────────────────┐    ┌─────────────────────┐                 │   │
│  │  │    React Query      │    │   Context Providers  │                 │   │
│  │  │  (Server State)     │    │   (Client State)     │                 │   │
│  │  │                     │    │                      │                 │   │
│  │  │  - Query Cache      │    │  - Auth Context      │                 │   │
│  │  │  - Mutations        │    │  - Theme Context     │                 │   │
│  │  │  - Optimistic UI    │    │  - Sidebar Context   │                 │   │
│  │  └─────────────────────┘    └─────────────────────┘                 │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                    │                                        │
│                                    ▼                                        │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                           Service Layer                              │   │
│  │  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐ ┌─────────────┐   │   │
│  │  │  API Client │ │  Firebase   │ │  Analytics  │ │   Storage   │   │   │
│  │  │   (Axios)   │ │    Auth     │ │   Service   │ │   Service   │   │   │
│  │  └─────────────┘ └─────────────┘ └─────────────┘ └─────────────┘   │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
                                     │
                                     ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                            External Services                                 │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐             │
│  │  Firebase Auth  │  │   Backend API   │  │  Cloud Storage  │             │
│  │  (Admin Role)   │  │   (REST/GQL)    │  │                 │             │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘             │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Tech Stack

| Technology      | Version | Purpose                          |
|-----------------|---------|----------------------------------|
| React           | 18.x    | UI framework                     |
| TypeScript      | 5.x     | Type safety                      |
| TailwindCSS     | 3.x     | Utility-first styling            |
| React Query     | 5.x     | Server state management          |
| React Router    | 6.x     | Client-side routing              |
| Firebase Auth   | 10.x   | Authentication & authorization   |
| Axios           | 1.x     | HTTP client                      |
| React Hook Form | 7.x     | Form handling                    |
| Zod             | 3.x     | Schema validation                |
| Recharts        | 2.x     | Data visualization               |

## Component Structure

```
src/
├── components/
│   ├── AuthProvider.tsx       # Firebase auth context with admin/super_admin roles
│   ├── Layout.tsx             # Responsive sidebar, header with pending badge, user menu
│   ├── ProtectedRoute.tsx     # Route guard supporting requiredRole prop
│   └── LoadingSpinner.tsx     # Full-screen and inline loading states
├── pages/                     # All pages are lazy-loaded via React.lazy()
│   ├── DashboardPage.tsx      # Stats cards, Recharts charts, pending alert, activity feed
│   ├── UsersPage.tsx          # User table with search, status/tier/platform filters
│   ├── UserDetailPage.tsx     # Individual user profile and actions
│   ├── PendingRegistrationsPage.tsx  # Approval queue, bulk actions, SLA alerts
│   ├── RulesEnginePage.tsx    # Rules list with 6 category filters, search, actions
│   ├── RuleBuilderPage.tsx    # 6-step wizard (info→scope→condition→action→schedule→review)
│   ├── RuleTestPage.tsx       # Rule testing with dynamic simulated data
│   ├── RuleHistoryPage.tsx    # Version timeline with expandable snapshots, rollback
│   ├── AuditLogsPage.tsx      # Expandable log viewer, search, filters, CSV export
│   ├── AIPromptsPage.tsx      # AI prompt management
│   ├── KnowledgeBasePage.tsx  # Document management
│   ├── AnalyticsPage.tsx      # Analytics dashboard
│   ├── SystemHealthPage.tsx   # System monitoring
│   ├── SettingsPage.tsx       # Admin settings
│   ├── LoginPage.tsx          # Firebase auth login
│   └── NotFoundPage.tsx       # 404 page
├── hooks/                     # React Query hooks for data fetching and mutations
│   ├── useUsers.ts            # useUsers, usePendingRegistrations, useApprove/Decline, useBulk*
│   ├── useRules.ts            # useRules, useCreateRule, useToggleRule (optimistic), useTestRule
│   ├── useAuditLogs.ts        # useAuditLogs with filtering and pagination
│   └── useAnalytics.ts        # useDashboardStats, useAnalytics
├── services/                  # API service layer (mock data for development)
│   ├── api-client.ts          # Axios instance with Firebase auth interceptor
│   ├── mock-data.ts           # 50 users, 8 rules, 100 audit logs, time series generators
│   ├── user-service.ts        # User CRUD + registration approval/decline/bulk/reapprove
│   ├── rules-service.ts       # Rule CRUD + toggle + test + history + rollback
│   ├── audit-service.ts       # Audit log queries + CSV export
│   └── analytics-service.ts   # Dashboard stats + analytics data
├── types/                     # TypeScript type definitions
│   ├── user.ts                # User, PendingUser, DTOs, decline reason labels
│   ├── rule.ts                # Rule, RuleVersion, RuleTestResult, category/operator constants
│   ├── audit.ts               # AuditLog, AuditActor, AuditResource, query params
│   ├── api.ts                 # PaginatedResponse<T>, ApiError, PaginationParams
│   └── analytics.ts           # DashboardStats, TimeSeriesData, AnalyticsData
└── utils/                     # Utility functions
    ├── formatters.ts          # formatDate, formatRelativeTime, formatNumber, formatDuration
    ├── cn.ts                  # clsx class name helper
    └── download.ts            # downloadBlob, downloadJSON helpers
```

## State Management

### Server State (React Query)

React Query handles all server-side state including:

- **Queries**: Fetching and caching data from the backend
- **Mutations**: Creating, updating, and deleting resources
- **Optimistic Updates**: Immediate UI feedback before server confirmation
- **Background Refetching**: Keeping data fresh automatically

```typescript
// Example: User management query
const { data: users, isLoading } = useQuery({
  queryKey: ['users', filters],
  queryFn: () => userService.getUsers(filters),
  staleTime: 5 * 60 * 1000, // 5 minutes
});

// Example: Update user mutation
const updateUser = useMutation({
  mutationFn: userService.updateUser,
  onSuccess: () => {
    queryClient.invalidateQueries({ queryKey: ['users'] });
  },
});
```

### Client State (React Context)

Context providers manage client-only state:

- **AuthContext**: Current user, permissions, login status
- **ThemeContext**: Dark/light mode preferences
- **SidebarContext**: Navigation state, collapsed/expanded

## Routing Structure

```
/                                → Dashboard (redirect)
/dashboard                       → Analytics overview with charts and activity feed
/users                           → User list with search, status/tier/platform filters
/users/pending                   → Pending registrations approval queue
/users/:userId                   → User detail/edit
/rules-engine                    → Rules list (filterable by category, status)
/rules-engine/create             → Create new rule (6-step wizard builder)       [Super Admin]
/rules-engine/:ruleId/edit       → Edit existing rule                            [Super Admin]
/rules-engine/:ruleId/test       → Rule testing panel with simulated data        [Super Admin]
/rules-engine/:ruleId/history    → Rule version history with rollback            [Super Admin]
/ai-prompts                      → AI prompt management                          [Super Admin]
/knowledge-base                  → Knowledge base document management
/analytics                       → Detailed analytics
/audit-logs                      → Audit log viewer with filters and CSV export  [Super Admin]
/system-health                   → System health monitoring
/settings                        → App settings                                  [Super Admin]
/login                           → Login page (public)
```

> **Note:** Rule execution monitoring dashboard (`/rules-engine/monitoring`) from requirements section 3.9 is planned for a future release. Currently, rule execution stats are available through the rule test panel and audit logs.

### Route Protection

```typescript
// Protected route wrapper with role-based access
<Route
  path="/"
  element={
    <ProtectedRoute>
      <Layout />
    </ProtectedRoute>
  }
>
  {/* All protected routes */}
  <Route path="rules-engine" element={
    <ProtectedRoute requiredRole="super_admin">
      <RulesEnginePage />
    </ProtectedRoute>
  } />
</Route>
```

## Authentication Flow

```
┌──────────────────────────────────────────────────────────────────────┐
│                      Authentication Flow                              │
└──────────────────────────────────────────────────────────────────────┘

     User                     AI Fitness Coach                Firebase Auth
       │                           │                           │
       │  1. Navigate to /login    │                           │
       │ ─────────────────────────>│                           │
       │                           │                           │
       │  2. Enter credentials     │                           │
       │ ─────────────────────────>│                           │
       │                           │                           │
       │                           │  3. signInWithEmail()     │
       │                           │ ─────────────────────────>│
       │                           │                           │
       │                           │  4. Return ID Token       │
       │                           │ <─────────────────────────│
       │                           │                           │
       │                           │  5. getIdTokenResult()    │
       │                           │ ─────────────────────────>│
       │                           │                           │
       │                           │  6. Return claims         │
       │                           │ <─────────────────────────│
       │                           │                           │
       │                           │  7. Check admin claim     │
       │                           │  ┌─────────────────────┐  │
       │                           │  │ if claims.admin     │  │
       │                           │  │   allow access      │  │
       │                           │  │ else                │  │
       │                           │  │   redirect /denied  │  │
       │                           │  └─────────────────────┘  │
       │                           │                           │
       │  8. Redirect to dashboard │                           │
       │ <─────────────────────────│                           │
       │                           │                           │
```

### Admin Role Verification

```typescript
// Auth context implementation
const checkAdminRole = async (user: User) => {
  const tokenResult = await user.getIdTokenResult();
  return tokenResult.claims.admin === true;
};
```

## User Registration Approval Flow

```
┌──────────────────────────────────────────────────────────────────────┐
│                  User Registration Approval Flow                       │
└──────────────────────────────────────────────────────────────────────┘

  Mobile App User          Backend API          AI Fitness Coach           Admin User
       │                       │                      │                     │
       │  1. Register           │                      │                     │
       │ ─────────────────────>│                      │                     │
       │                       │                      │                     │
       │                       │  2. Create user       │                     │
       │                       │     status: "pending" │                     │
       │                       │  ┌──────────────────┐│                     │
       │                       │  │ PostgreSQL:      ││                     │
       │                       │  │ users/{uid}      ││                     │
       │                       │  │ registrationStatus││                     │
       │                       │  │   = "pending"    ││                     │
       │                       │  └──────────────────┘│                     │
       │                       │                      │                     │
       │  3. "Pending" screen  │                      │                     │
       │ <─────────────────────│                      │                     │
       │                       │                      │                     │
       │                       │  4. Real-time update │                     │
       │                       │ ────────────────────>│                     │
       │                       │  (API polling)       │                     │
       │                       │                      │  5. Badge shows     │
       │                       │                      │     pending count   │
       │                       │                      │ ───────────────────>│
       │                       │                      │                     │
       │                       │                      │  6. Review & decide │
       │                       │                      │ <───────────────────│
       │                       │                      │                     │
       │                       │  7. Update status    │                     │
       │                       │ <────────────────────│                     │
       │                       │                      │                     │
       │                       │  8a. If Approved:    │                     │
       │                       │  ┌──────────────────┐│                     │
       │                       │  │ status: "active" ││                     │
       │                       │  │ Send email       ││                     │
       │                       │  │ Send push notif  ││                     │
       │                       │  │ Create audit log ││                     │
       │                       │  └──────────────────┘│                     │
       │                       │                      │                     │
       │  9a. Push notification│                      │                     │
       │ <─────────────────────│                      │                     │
       │                       │                      │                     │
       │  10a. Redirect to     │                      │                     │
       │       onboarding      │                      │                     │
       │                       │                      │                     │
       │                       │  8b. If Declined:    │                     │
       │                       │  ┌──────────────────┐│                     │
       │                       │  │ status:"declined"││                     │
       │                       │  │ declineReason    ││                     │
       │                       │  │ Send email       ││                     │
       │                       │  │ Create audit log ││                     │
       │                       │  └──────────────────┘│                     │
       │                       │                      │                     │
       │  9b. Email with reason│                      │                     │
       │ <─────────────────────│                      │                     │
       │                       │                      │                     │
       │  10b. "Declined"      │                      │                     │
       │       screen shown    │                      │                     │
```

### Registration Status State Machine

```
                    ┌─────────┐
                    │  Start  │
                    └────┬────┘
                         │
                    User registers
                         │
                         ▼
                   ┌───────────┐
            ┌──────│  Pending  │──────┐
            │      └───────────┘      │
            │                         │
       Admin approves            Admin declines
            │                         │
            ▼                         ▼
      ┌───────────┐           ┌───────────┐
      │  Active   │           │ Declined  │
      └───────────┘           └─────┬─────┘
                                    │
                              Admin re-approves
                              (or user re-registers)
                                    │
                                    ▼
                              ┌───────────┐
                              │  Active   │
                              └───────────┘
```

## Rules Engine Architecture

### Rule Evaluation Pipeline

```
┌──────────────────────────────────────────────────────────────────────┐
│                     Rule Evaluation Pipeline                           │
└──────────────────────────────────────────────────────────────────────┘

  Incoming Request         Rule Engine              Action Executor
       │                       │                         │
       │  1. Request data      │                         │
       │ ─────────────────────>│                         │
       │                       │                         │
       │                       │  2. Fetch active rules  │
       │                       │     (cached, sorted     │
       │                       │      by priority)       │
       │                       │                         │
       │                       │  3. For each rule:      │
       │                       │  ┌────────────────────┐ │
       │                       │  │ a. Check scope     │ │
       │                       │  │    (global/service/ │ │
       │                       │  │     user_segment)  │ │
       │                       │  │ b. Evaluate        │ │
       │                       │  │    condition       │ │
       │                       │  │ c. If match:       │ │
       │                       │  │    queue action    │ │
       │                       │  └────────────────────┘ │
       │                       │                         │
       │                       │  4. Execute actions     │
       │                       │ ───────────────────────>│
       │                       │                         │
       │                       │                         │  5. Apply action
       │                       │                         │     (allow/deny/
       │                       │                         │      modify/alert/
       │  6. Response          │                         │      log)
       │ <─────────────────────│                         │
```

### Rule Builder UI Components

```
┌─────────────────────────────────────────────────────────────┐
│                      Rule Builder                             │
├─────────────────────────────────────────────────────────────┤
│                                                               │
│  ┌─────────────────────┐                                     │
│  │  Step Indicator     │  [1]─[2]─[3]─[4]─[5]─[Review]     │
│  └─────────────────────┘                                     │
│                                                               │
│  ┌─────────────────────────────────────────────────────┐    │
│  │  Step Content Area                                    │    │
│  │                                                       │    │
│  │  Step 1: Basic Info (name, description, category,    │    │
│  │          type)                                        │    │
│  │  Step 2: Scope & Target (global/service/segment)     │    │
│  │  Step 3: Condition (field, operator, value)          │    │
│  │  Step 4: Action (type, parameters)                   │    │
│  │  Step 5: Priority & Schedule (priority, dates, tags) │    │
│  │  Review: Summary with test option                    │    │
│  │                                                       │    │
│  └─────────────────────────────────────────────────────┘    │
│                                                               │
│  ┌──────────┐  ┌──────────┐  ┌──────────────────────┐      │
│  │  Back    │  │  Next    │  │  Save as Inactive    │      │
│  └──────────┘  └──────────┘  └──────────────────────┘      │
│                                                               │
└─────────────────────────────────────────────────────────────┘
```

### AI Fitness Coach State Management for Rules

```typescript
// Rule list query with React Query
const { data: rules, isLoading } = useQuery({
  queryKey: ['rules', { category, status, search }],
  queryFn: () => rulesService.getRules({ category, status, search }),
  staleTime: 2 * 60 * 1000, // 2 minutes
});

// Rule mutation with optimistic update
const toggleRule = useMutation({
  mutationFn: ({ ruleId, isActive }) =>
    rulesService.updateRule(ruleId, { isActive }),
  onMutate: async ({ ruleId, isActive }) => {
    await queryClient.cancelQueries({ queryKey: ['rules'] });
    const previous = queryClient.getQueryData(['rules']);
    queryClient.setQueryData(['rules'], (old) =>
      old.map((r) => r.id === ruleId ? { ...r, isActive } : r)
    );
    return { previous };
  },
  onError: (err, vars, context) => {
    queryClient.setQueryData(['rules'], context.previous);
  },
  onSettled: () => {
    queryClient.invalidateQueries({ queryKey: ['rules'] });
  },
});
```

### AI Fitness Coach State Management for Registration Approval

```typescript
// Pending registrations query
const { data: pendingUsers, isLoading } = useQuery({
  queryKey: ['users', 'pending'],
  queryFn: () => userService.getUsers({ status: 'pending' }),
  refetchInterval: 30_000, // Poll every 30 seconds for new registrations
});

// Approve mutation
const approveRegistration = useMutation({
  mutationFn: ({ userId, welcomeNote }) =>
    userService.approveRegistration(userId, { welcomeNote }),
  onSuccess: () => {
    queryClient.invalidateQueries({ queryKey: ['users', 'pending'] });
    queryClient.invalidateQueries({ queryKey: ['users'] });
  },
});

// Decline mutation
const declineRegistration = useMutation({
  mutationFn: ({ userId, reason, notes }) =>
    userService.declineRegistration(userId, { reason, notes }),
  onSuccess: () => {
    queryClient.invalidateQueries({ queryKey: ['users', 'pending'] });
    queryClient.invalidateQueries({ queryKey: ['users'] });
  },
});
```

## API Integration Patterns

### API Client Configuration

```typescript
// Axios instance with interceptors (see src/services/api-client.ts)
const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_URL || '/api',
  timeout: 30000,
});

// Request interceptor - attach auth token
apiClient.interceptors.request.use(async (config) => {
  const token = await auth.currentUser?.getIdToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Response interceptor - handle errors
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      // Handle token expiration
      auth.signOut();
    }
    return Promise.reject(error);
  }
);
```

### Service Layer Pattern

```typescript
// User service example
export const userService = {
  getUsers: (params: UserQueryParams) =>
    apiClient.get<PaginatedResponse<User>>('/admin/users', { params }),

  getUser: (id: string) =>
    apiClient.get<User>(`/admin/users/${id}`),

  updateUser: (id: string, data: UpdateUserDto) =>
    apiClient.patch<User>(`/admin/users/${id}`, data),

  deleteUser: (id: string) =>
    apiClient.delete(`/admin/users/${id}`),

  // Registration approval endpoints
  getPendingRegistrations: (params: PaginationParams) =>
    apiClient.get<PaginatedResponse<PendingUser>>('/admin/users/pending', { params }),

  approveRegistration: (id: string, data: { welcomeNote?: string }) =>
    apiClient.post(`/admin/users/${id}/approve`, data),

  declineRegistration: (id: string, data: { reason: string; notes?: string }) =>
    apiClient.post(`/admin/users/${id}/decline`, data),

  bulkApprove: (userIds: string[]) =>
    apiClient.post('/admin/users/bulk-approve', { userIds }),

  bulkDecline: (userIds: string[], reason: string) =>
    apiClient.post('/admin/users/bulk-decline', { userIds, reason }),
};

// Rules engine service
export const rulesService = {
  getRules: (params: RuleQueryParams) =>
    apiClient.get<PaginatedResponse<Rule>>('/admin/rules', { params }),

  getRule: (id: string) =>
    apiClient.get<Rule>(`/admin/rules/${id}`),

  createRule: (data: CreateRuleDto) =>
    apiClient.post<Rule>('/admin/rules', data),

  updateRule: (id: string, data: UpdateRuleDto) =>
    apiClient.patch<Rule>(`/admin/rules/${id}`, data),

  deleteRule: (id: string) =>
    apiClient.delete(`/admin/rules/${id}`),

  toggleRule: (id: string, isActive: boolean) =>
    apiClient.patch(`/admin/rules/${id}/toggle`, { isActive }),

  testRule: (id: string, testData: RuleTestInput) =>
    apiClient.post<RuleTestResult>(`/admin/rules/${id}/test`, testData),

  getRuleHistory: (id: string) =>
    apiClient.get<RuleVersion[]>(`/admin/rules/${id}/history`),

  rollbackRule: (id: string, version: number) =>
    apiClient.post(`/admin/rules/${id}/rollback`, { version }),
};
```

## Key Features

### 1. User Management

- View all platform users with filtering and pagination
- Edit user profiles and subscription status
- Manage user roles and permissions
- View user activity history
- Suspend or delete user accounts
- **Registration Approval Queue**: Review, approve, or decline pending user registrations
- **Bulk Registration Actions**: Process multiple pending registrations at once
- **Decline Management**: View declined registrations with reasons, re-approve if needed

### 2. Rules Engine UI

- **Visual Rule Builder**: Step-by-step wizard for creating rules (basic info → scope → condition → action → schedule)
- **Rule Categories**: Safety, Content, Rate Limiting, Feature Flags, AI Behavior, Compliance
- **Condition Configuration**: Field selection, operator choice, value input with validation
- **Action Configuration**: Allow, Deny, Modify, Alert, Log with configurable parameters
- **Rule Priority Management**: Drag-and-drop priority ordering, conflict detection
- **Rule Testing & Simulation**: Test rules with simulated data before activation
- **Version History & Rollback**: Compare versions, rollback to any previous version
- **Rule Monitoring Dashboard**: Execution statistics, trigger counts, inactive rule alerts

### 3. Knowledge Base Management

- CRUD operations for fitness articles
- Rich text editor for content creation
- Category and tag management
- Media asset management
- Content scheduling and publishing

### 4. Analytics Dashboard

- User engagement metrics
- Subscription analytics
- Feature usage statistics
- Performance monitoring
- Custom date range selection
- Export capabilities

### 5. Audit Logs Viewer

- Comprehensive activity logging
- Filterable by user, action, resource
- Detailed change history
- Export audit reports
- Retention policy management

## Build and Deployment

### Development

```bash
# Install dependencies
npm install

# Start development server
npm run dev

# Run tests
npm run test

# Type checking
npm run type-check

# Linting
npm run lint
```

### Production Build

```bash
# Create production build
npm run build

# Preview production build
npm run preview
```

### Deployment Pipeline

```
┌─────────────┐    ┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│   Commit    │───>│   CI/CD     │───>│   Build     │───>│   Deploy    │
│   to main   │    │   Trigger   │    │   & Test    │    │   to CDN    │
└─────────────┘    └─────────────┘    └─────────────┘    └─────────────┘
                                             │
                                             ▼
                                    ┌─────────────────┐
                                    │  - Lint check   │
                                    │  - Type check   │
                                    │  - Unit tests   │
                                    │  - E2E tests    │
                                    │  - Build        │
                                    └─────────────────┘
```

### Environment Variables

```bash
# .env.example (Vite uses VITE_ prefix)
VITE_API_URL=https://api.example.com
VITE_FIREBASE_API_KEY=xxx
VITE_FIREBASE_AUTH_DOMAIN=xxx.firebaseapp.com
VITE_FIREBASE_PROJECT_ID=xxx
VITE_ENVIRONMENT=production
```

### Hosting

The AI Fitness Coach is deployed as a static site to:
- Firebase Hosting (primary)
- CDN distribution for global performance
- SSL/TLS encryption enabled
- Custom domain configuration

## Security Considerations

1. **Authentication**: Firebase Auth with admin custom claims
2. **Authorization**: Role-based access control (RBAC)
3. **API Security**: JWT tokens with short expiration
4. **Input Validation**: Zod schemas for all form inputs
5. **XSS Prevention**: React's built-in escaping + CSP headers
6. **CSRF Protection**: Same-origin policy + token validation
