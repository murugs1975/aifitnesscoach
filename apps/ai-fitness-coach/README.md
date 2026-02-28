# AI Fitness Coach

## Overview

The AI Fitness Coach app is a comprehensive dashboard for managing the AI Fitness Coach platform. It provides administrators with tools to manage users, configure AI behavior, curate content, and monitor system analytics.

### Key Features

- **User Management**: View, search, filter, and manage user accounts with status/tier/platform indicators
- **Registration Approval**: Dedicated pending queue with bulk approve/decline, SLA alerting (>24h), and re-approval
- **Rules Engine**: 6-step wizard builder, 6 rule categories, testing panel, version history with rollback
- **AI Configuration**: Manage AI prompts, fine-tune responses, and configure behavior (Super Admin)
- **Knowledge Base**: Upload and organize knowledge base documents
- **Analytics Dashboard**: Recharts-powered charts for user growth and AI response time metrics
- **Audit Logs**: Searchable, filterable log viewer with expandable details and CSV export (Super Admin)
- **System Health**: Real-time monitoring of platform status and performance metrics

## Tech Stack

- **React 18** - Modern UI library with concurrent features
- **TypeScript** - Type-safe JavaScript development
- **TailwindCSS** - Utility-first CSS framework
- **React Query (@tanstack/react-query)** - Server state management and caching
- **React Router** - Client-side routing
- **Axios** - HTTP client for API requests
- **Firebase** - Authentication and hosting

## Prerequisites

- Node.js >= 18.x
- npm >= 9.x or yarn >= 1.22.x
- Firebase CLI (for deployment)

## Setup

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd apps/ai-fitness-coach
   ```

2. **Install dependencies**
   ```bash
   npm install
   ```

3. **Configure environment variables**
   ```bash
   cp config/.env.example .env.local
   ```
   Edit `.env.local` with your configuration values.

4. **Start the development server**
   ```bash
   npm run dev
   ```
   The application will be available at `http://localhost:3000`

## Development

### Available Scripts

- `npm run dev` - Start development server with hot reload
- `npm run build` - Build production bundle
- `npm run preview` - Preview production build locally
- `npm run lint` - Run ESLint for code quality
- `npm run test` - Run test suite
- `npm run test:coverage` - Run tests with coverage report

### Code Structure

```
src/
├── components/             # Shared UI components
│   ├── AuthProvider.tsx    # Firebase auth context with role-based access
│   ├── Layout.tsx          # Sidebar navigation with pending badge, header
│   ├── ProtectedRoute.tsx  # Route guard with role checking
│   └── LoadingSpinner.tsx  # Loading state indicator
├── pages/                  # Page components (lazy-loaded, code-split)
│   ├── DashboardPage.tsx           # Stats cards, Recharts charts, activity feed
│   ├── UsersPage.tsx               # User table with search, status/tier filters
│   ├── UserDetailPage.tsx          # Individual user profile view
│   ├── PendingRegistrationsPage.tsx # Approval queue with bulk actions, SLA alerts
│   ├── RulesEnginePage.tsx         # Rules list with category filters and actions
│   ├── RuleBuilderPage.tsx         # 6-step rule creation/edit wizard
│   ├── RuleTestPage.tsx            # Rule testing with simulated data
│   ├── RuleHistoryPage.tsx         # Version timeline with rollback
│   ├── AuditLogsPage.tsx           # Log viewer with expandable rows, CSV export
│   ├── AIPromptsPage.tsx           # AI prompt management
│   ├── KnowledgeBasePage.tsx       # Document management
│   ├── AnalyticsPage.tsx           # Analytics dashboard
│   ├── SystemHealthPage.tsx        # System monitoring
│   ├── SettingsPage.tsx            # Admin settings
│   ├── LoginPage.tsx               # Firebase auth login
│   └── NotFoundPage.tsx            # 404 page
├── hooks/                  # React Query hooks for data fetching
│   ├── useUsers.ts         # User CRUD, approval, bulk actions
│   ├── useRules.ts         # Rule CRUD, toggle, test, history, rollback
│   ├── useAuditLogs.ts     # Audit log queries
│   └── useAnalytics.ts     # Dashboard stats and analytics
├── services/               # API service layer (mock data for development)
│   ├── api-client.ts       # Axios instance with auth interceptor
│   ├── mock-data.ts        # 50 users, 8 rules, 100 audit logs
│   ├── user-service.ts     # User management + registration approval
│   ├── rules-service.ts    # Rules CRUD + test + history + rollback
│   ├── audit-service.ts    # Audit log queries + CSV export
│   └── analytics-service.ts # Dashboard stats + time series
├── types/                  # TypeScript type definitions
│   ├── user.ts             # User, PendingUser, DTOs, decline reasons
│   ├── rule.ts             # Rule, RuleVersion, conditions, actions
│   ├── audit.ts            # AuditLog, actors, resources, actions
│   ├── api.ts              # PaginatedResponse<T>, ApiError
│   └── analytics.ts        # DashboardStats, TimeSeriesData
└── utils/                  # Utility functions
    ├── formatters.ts       # Date, time, number, duration formatting
    ├── cn.ts               # Class name helper (clsx wrapper)
    └── download.ts         # Blob/JSON file download helpers
```

### Coding Standards

- Follow TypeScript strict mode guidelines
- Use functional components with hooks
- Implement proper error handling
- Write unit tests for critical functionality
- Follow the established folder structure

## Deployment

### Firebase Hosting

1. **Build the application**
   ```bash
   npm run build
   ```

2. **Deploy to Firebase**
   ```bash
   ./scripts/deploy.sh
   ```

### Docker

Build and run the containerized application:
```bash
docker build -t ai-fitness-coach .
docker run -p 80:80 ai-fitness-coach
```

### State Management

- **Server state**: React Query (`@tanstack/react-query`) with 5-minute stale time, optimistic updates for rule toggling, automatic cache invalidation on mutations
- **Client state**: React Context for auth (AuthProvider) and UI state (sidebar, menus)
- **Mock services**: All services use in-memory mock data with simulated delays; designed for drop-in replacement with real API calls via the Axios-based `api-client.ts`

## Documentation

- [Requirements](docs/REQUIREMENTS.md) - Detailed feature requirements
- [Architecture](docs/architecture/ARCHITECTURE.md) - System architecture and patterns
- [Data Model](docs/architecture/DATA-MODEL.md) - PostgreSQL data model
- [User Journeys](docs/user-journeys/USERJOURNEY.md) - User flow documentation
- [Deployment](docs/DEPLOYMENT.md) - Deployment guide
- [Configuration](config/README.md) - Environment configuration guide

## Contributing

1. Create a feature branch from `main`
2. Make your changes following the coding standards
3. Write/update tests as needed
4. Submit a pull request for review

## License

Proprietary - AI Fitness Coach Platform
