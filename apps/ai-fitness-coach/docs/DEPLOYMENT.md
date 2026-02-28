# AI Fitness Coach - Deployment Guide

This comprehensive guide covers the deployment process for the AI Fitness Coach app, a React application built with Vite.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Environment Variables](#environment-variables)
3. [Local Development](#local-development)
4. [Production Build](#production-build)
5. [Firebase Hosting Deployment](#firebase-hosting-deployment)
6. [Custom Domain Configuration](#custom-domain-configuration)
7. [CI/CD with GitHub Actions](#cicd-with-github-actions)
8. [CDN and Caching Configuration](#cdn-and-caching-configuration)
9. [Rollback Procedures](#rollback-procedures)
10. [Backend Dependencies for Admin Features](#backend-dependencies-for-admin-features)

---

## Prerequisites

### Required Software

| Software | Version | Purpose |
|----------|---------|---------|
| Node.js | 20.x LTS | JavaScript runtime |
| npm | 10.x | Package manager |
| Firebase CLI | Latest | Firebase deployment |
| Git | Latest | Version control |

### Installation

#### Node.js (via nvm - Recommended)

```bash
# Install nvm
curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.39.0/install.sh | bash

# Install Node.js 20
nvm install 20
nvm use 20
nvm alias default 20

# Verify installation
node --version  # Should show v20.x.x
npm --version   # Should show 10.x.x
```

#### Firebase CLI

```bash
# Install globally
npm install -g firebase-tools

# Login to Firebase
firebase login

# Verify installation
firebase --version
```

### Project Setup

```bash
# Clone repository
git clone https://github.com/your-org/ai-fitness-coach.git
cd ai-fitness-coach/apps/ai-fitness-coach

# Install dependencies
npm install

# Verify setup
npm run type-check
```

---

## Environment Variables

### Environment Files

Create environment files for each deployment environment:

#### `.env.development`

```env
# API Configuration
VITE_API_BASE_URL=http://localhost:3001/api
VITE_WS_URL=ws://localhost:3001

# Firebase Configuration
VITE_FIREBASE_API_KEY=AIzaSy...development
VITE_FIREBASE_AUTH_DOMAIN=ai-fitness-coach-dev.firebaseapp.com
VITE_FIREBASE_PROJECT_ID=ai-fitness-coach-dev
VITE_FIREBASE_STORAGE_BUCKET=ai-fitness-coach-dev.appspot.com
VITE_FIREBASE_MESSAGING_SENDER_ID=123456789
VITE_FIREBASE_APP_ID=1:123456789:web:abcdef

# Feature Flags
VITE_ENABLE_ANALYTICS=false
VITE_ENABLE_DEBUG_MODE=true
VITE_ENABLE_MOCK_DATA=true

# Sentry (optional in development)
VITE_SENTRY_DSN=
VITE_SENTRY_ENVIRONMENT=development
```

#### `.env.staging`

```env
# API Configuration
VITE_API_BASE_URL=https://api-staging.aifitnesscoach.com/api
VITE_WS_URL=wss://api-staging.aifitnesscoach.com

# Firebase Configuration
VITE_FIREBASE_API_KEY=AIzaSy...staging
VITE_FIREBASE_AUTH_DOMAIN=ai-fitness-coach-staging.firebaseapp.com
VITE_FIREBASE_PROJECT_ID=ai-fitness-coach-staging
VITE_FIREBASE_STORAGE_BUCKET=ai-fitness-coach-staging.appspot.com
VITE_FIREBASE_MESSAGING_SENDER_ID=234567890
VITE_FIREBASE_APP_ID=1:234567890:web:ghijkl

# Feature Flags
VITE_ENABLE_ANALYTICS=true
VITE_ENABLE_DEBUG_MODE=true
VITE_ENABLE_MOCK_DATA=false

# Sentry
VITE_SENTRY_DSN=https://xxx@sentry.io/staging
VITE_SENTRY_ENVIRONMENT=staging
```

#### `.env.production`

```env
# API Configuration
VITE_API_BASE_URL=https://api.aifitnesscoach.com/api
VITE_WS_URL=wss://api.aifitnesscoach.com

# Firebase Configuration
VITE_FIREBASE_API_KEY=AIzaSy...production
VITE_FIREBASE_AUTH_DOMAIN=ai-fitness-coach.firebaseapp.com
VITE_FIREBASE_PROJECT_ID=ai-fitness-coach
VITE_FIREBASE_STORAGE_BUCKET=ai-fitness-coach.appspot.com
VITE_FIREBASE_MESSAGING_SENDER_ID=345678901
VITE_FIREBASE_APP_ID=1:345678901:web:mnopqr

# Feature Flags
VITE_ENABLE_ANALYTICS=true
VITE_ENABLE_DEBUG_MODE=false
VITE_ENABLE_MOCK_DATA=false

# Sentry
VITE_SENTRY_DSN=https://xxx@sentry.io/production
VITE_SENTRY_ENVIRONMENT=production

# Additional Production Settings
VITE_RATE_LIMIT_REQUESTS=100
VITE_SESSION_TIMEOUT=3600000
```

### Environment Variable Reference

| Variable | Required | Description |
|----------|----------|-------------|
| `VITE_API_BASE_URL` | Yes | Backend API base URL |
| `VITE_WS_URL` | Yes | WebSocket server URL |
| `VITE_FIREBASE_*` | Yes | Firebase configuration |
| `VITE_ENABLE_ANALYTICS` | No | Enable/disable analytics |
| `VITE_SENTRY_DSN` | No | Sentry error tracking DSN |
| `VITE_ENABLE_REGISTRATION_APPROVAL` | No | Enable registration approval workflow (default: true) |
| `VITE_REGISTRATION_POLL_INTERVAL` | No | Polling interval for pending registrations in ms (default: 30000) |
| `VITE_PENDING_REGISTRATION_ALERT_THRESHOLD` | No | Alert when pending count exceeds this (default: 50) |

### Accessing Environment Variables

```typescript
// In application code
const apiUrl = import.meta.env.VITE_API_BASE_URL;
const isProduction = import.meta.env.PROD;
const isDevelopment = import.meta.env.DEV;

// Type-safe environment variables
// src/vite-env.d.ts
interface ImportMetaEnv {
  readonly VITE_API_BASE_URL: string;
  readonly VITE_FIREBASE_API_KEY: string;
  // ... add all variables
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
```

---

## Local Development

### Starting Development Server

```bash
# Start development server
npm run dev

# Start with specific environment
npm run dev -- --mode staging

# Start with host exposure (for mobile testing)
npm run dev -- --host 0.0.0.0
```

### Development URLs

- **Local**: http://localhost:5173
- **Network**: http://192.168.x.x:5173 (with --host flag)

### Available Scripts

```bash
# Development
npm run dev           # Start dev server
npm run dev:staging   # Start with staging env

# Building
npm run build         # Production build
npm run build:staging # Staging build
npm run preview       # Preview production build

# Code Quality
npm run lint          # ESLint check
npm run lint:fix      # Fix ESLint issues
npm run type-check    # TypeScript check
npm run format        # Prettier format

# Testing
npm run test          # Run tests
npm run test:coverage # Run with coverage
npm run test:e2e      # Run E2E tests
```

### Vite Configuration

`vite.config.ts`:

```typescript
import { defineConfig, loadEnv } from 'vite';
import react from '@vitejs/plugin-react';
import path from 'path';

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '');

  return {
    plugins: [react()],
    resolve: {
      alias: {
        '@': path.resolve(__dirname, './src'),
        '@components': path.resolve(__dirname, './src/components'),
        '@pages': path.resolve(__dirname, './src/pages'),
        '@hooks': path.resolve(__dirname, './src/hooks'),
        '@utils': path.resolve(__dirname, './src/utils'),
      },
    },
    server: {
      port: 5173,
      proxy: {
        '/api': {
          target: env.VITE_API_BASE_URL,
          changeOrigin: true,
          rewrite: (path) => path.replace(/^\/api/, ''),
        },
      },
    },
    build: {
      outDir: 'dist',
      sourcemap: mode !== 'production',
      rollupOptions: {
        output: {
          manualChunks: {
            vendor: ['react', 'react-dom', 'react-router-dom'],
            firebase: ['firebase/app', 'firebase/auth', 'firebase/firestore'],
            charts: ['recharts'],
          },
        },
      },
    },
  };
});
```

---

## Production Build

### Build Process

```bash
# Install dependencies (CI environments)
npm ci

# Build for production
npm run build

# Build for staging
npm run build -- --mode staging
```

### Build Output

```
dist/
├── assets/
│   ├── index-[hash].js      # Main bundle
│   ├── vendor-[hash].js     # Vendor chunks
│   ├── firebase-[hash].js   # Firebase chunk
│   ├── index-[hash].css     # Styles
│   └── [images, fonts...]   # Static assets
├── index.html               # Entry HTML
└── favicon.ico              # Favicon
```

### Build Optimization

#### Analyze Bundle Size

```bash
# Install analyzer
npm install -D rollup-plugin-visualizer

# Add to vite.config.ts
import { visualizer } from 'rollup-plugin-visualizer';

plugins: [
  react(),
  visualizer({
    filename: 'bundle-analysis.html',
    open: true,
  }),
],
```

#### Compression

```bash
# Install compression plugin
npm install -D vite-plugin-compression

# Add to vite.config.ts
import viteCompression from 'vite-plugin-compression';

plugins: [
  react(),
  viteCompression({
    algorithm: 'gzip',
    ext: '.gz',
  }),
  viteCompression({
    algorithm: 'brotliCompress',
    ext: '.br',
  }),
],
```

### Preview Production Build

```bash
# Build and preview
npm run build && npm run preview

# Preview at http://localhost:4173
```

---

## Firebase Hosting Deployment

### Initial Setup

```bash
# Initialize Firebase in project
firebase init hosting

# Configuration prompts:
# - Select your Firebase project
# - Public directory: dist
# - Configure as SPA: Yes
# - Set up automatic builds: No (we'll use GitHub Actions)
```

### Firebase Configuration

`firebase.json`:

```json
{
  "hosting": {
    "site": "ai-fitness-coach-admin",
    "public": "dist",
    "ignore": [
      "firebase.json",
      "**/.*",
      "**/node_modules/**"
    ],
    "rewrites": [
      {
        "source": "**",
        "destination": "/index.html"
      }
    ],
    "headers": [
      {
        "source": "**/*.@(js|css)",
        "headers": [
          {
            "key": "Cache-Control",
            "value": "public, max-age=31536000, immutable"
          }
        ]
      },
      {
        "source": "**/*.@(jpg|jpeg|gif|png|svg|webp|ico)",
        "headers": [
          {
            "key": "Cache-Control",
            "value": "public, max-age=31536000, immutable"
          }
        ]
      },
      {
        "source": "**/*.@(woff|woff2|ttf|eot)",
        "headers": [
          {
            "key": "Cache-Control",
            "value": "public, max-age=31536000, immutable"
          }
        ]
      },
      {
        "source": "index.html",
        "headers": [
          {
            "key": "Cache-Control",
            "value": "no-cache, no-store, must-revalidate"
          }
        ]
      },
      {
        "source": "**",
        "headers": [
          {
            "key": "X-Content-Type-Options",
            "value": "nosniff"
          },
          {
            "key": "X-Frame-Options",
            "value": "DENY"
          },
          {
            "key": "X-XSS-Protection",
            "value": "1; mode=block"
          },
          {
            "key": "Referrer-Policy",
            "value": "strict-origin-when-cross-origin"
          },
          {
            "key": "Content-Security-Policy",
            "value": "default-src 'self'; script-src 'self' 'unsafe-inline' https://apis.google.com; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src 'self' https://fonts.gstatic.com; img-src 'self' data: https:; connect-src 'self' https://*.firebaseio.com https://*.googleapis.com wss://*.firebaseio.com https://api.aifitnesscoach.com;"
          }
        ]
      }
    ]
  }
}
```

### Manual Deployment

```bash
# Build and deploy to production
npm run build
firebase deploy --only hosting

# Deploy to specific site
firebase deploy --only hosting:ai-fitness-coach-admin

# Deploy to preview channel
firebase hosting:channel:deploy preview-feature-x

# Deploy with specific project
firebase deploy --only hosting --project ai-fitness-coach-prod
```

### Deployment Targets

`.firebaserc`:

```json
{
  "projects": {
    "default": "ai-fitness-coach-dev",
    "staging": "ai-fitness-coach-staging",
    "production": "ai-fitness-coach-prod"
  },
  "targets": {
    "ai-fitness-coach-prod": {
      "hosting": {
        "admin": ["ai-fitness-coach-admin"]
      }
    }
  }
}
```

---

## Custom Domain Configuration

### Firebase Hosting Custom Domain

1. **Navigate to Firebase Console**
   - Go to Hosting > Add custom domain

2. **Enter Domain**
   - Enter: `admin.aifitnesscoach.com`

3. **Verify Ownership**
   Add TXT record to DNS:
   ```
   Type: TXT
   Host: _acme-challenge.admin
   Value: [provided-by-firebase]
   ```

4. **Configure DNS**
   Add A records:
   ```
   Type: A
   Host: admin
   Value: 151.101.1.195

   Type: A
   Host: admin
   Value: 151.101.65.195
   ```

5. **Wait for SSL**
   - Firebase auto-provisions SSL certificate
   - Usually takes 24-48 hours

### DNS Configuration Example (Cloudflare)

```
# A Records
admin.aifitnesscoach.com    A    151.101.1.195
admin.aifitnesscoach.com    A    151.101.65.195

# Or CNAME (simpler)
admin.aifitnesscoach.com    CNAME    ai-fitness-coach-admin.web.app
```

### Multiple Environments

| Environment | Domain | Firebase Site |
|-------------|--------|---------------|
| Development | admin-dev.aifitnesscoach.com | ai-fitness-coach-admin-dev |
| Staging | admin-staging.aifitnesscoach.com | ai-fitness-coach-admin-staging |
| Production | admin.aifitnesscoach.com | ai-fitness-coach-admin |

---

## CI/CD with GitHub Actions

### Workflow File: `.github/workflows/ai-fitness-coach-deploy.yml`

```yaml
name: AI Fitness Coach CI/CD

on:
  push:
    branches: [main, develop]
    paths:
      - 'apps/ai-fitness-coach/**'
      - '.github/workflows/ai-fitness-coach-deploy.yml'
  pull_request:
    branches: [main]
    paths:
      - 'apps/ai-fitness-coach/**'
  workflow_dispatch:
    inputs:
      environment:
        description: 'Deployment environment'
        required: true
        default: 'staging'
        type: choice
        options:
          - staging
          - production

defaults:
  run:
    working-directory: apps/ai-fitness-coach

env:
  NODE_VERSION: '20'

jobs:
  lint-and-test:
    name: Lint & Test
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Setup Node.js
        uses: actions/setup-node@v4
        with:
          node-version: ${{ env.NODE_VERSION }}
          cache: 'npm'
          cache-dependency-path: apps/ai-fitness-coach/package-lock.json

      - name: Install dependencies
        run: npm ci

      - name: Lint
        run: npm run lint

      - name: Type check
        run: npm run type-check

      - name: Run tests
        run: npm run test -- --coverage

      - name: Upload coverage
        uses: codecov/codecov-action@v3
        with:
          files: apps/ai-fitness-coach/coverage/lcov.info
          flags: ai-fitness-coach

  build:
    name: Build
    needs: lint-and-test
    runs-on: ubuntu-latest
    strategy:
      matrix:
        environment: [staging, production]
    steps:
      - uses: actions/checkout@v4

      - name: Setup Node.js
        uses: actions/setup-node@v4
        with:
          node-version: ${{ env.NODE_VERSION }}
          cache: 'npm'
          cache-dependency-path: apps/ai-fitness-coach/package-lock.json

      - name: Install dependencies
        run: npm ci

      - name: Create .env file
        run: |
          cat << EOF > .env.${{ matrix.environment }}
          VITE_API_BASE_URL=${{ secrets[format('VITE_API_BASE_URL_{0}', matrix.environment)] }}
          VITE_FIREBASE_API_KEY=${{ secrets[format('FIREBASE_API_KEY_{0}', matrix.environment)] }}
          VITE_FIREBASE_AUTH_DOMAIN=${{ secrets[format('FIREBASE_AUTH_DOMAIN_{0}', matrix.environment)] }}
          VITE_FIREBASE_PROJECT_ID=${{ secrets[format('FIREBASE_PROJECT_ID_{0}', matrix.environment)] }}
          VITE_FIREBASE_STORAGE_BUCKET=${{ secrets[format('FIREBASE_STORAGE_BUCKET_{0}', matrix.environment)] }}
          VITE_FIREBASE_MESSAGING_SENDER_ID=${{ secrets[format('FIREBASE_MESSAGING_SENDER_ID_{0}', matrix.environment)] }}
          VITE_FIREBASE_APP_ID=${{ secrets[format('FIREBASE_APP_ID_{0}', matrix.environment)] }}
          VITE_SENTRY_DSN=${{ secrets.SENTRY_DSN }}
          VITE_SENTRY_ENVIRONMENT=${{ matrix.environment }}
          VITE_ENABLE_ANALYTICS=true
          EOF

      - name: Build
        run: npm run build -- --mode ${{ matrix.environment }}

      - name: Upload build artifact
        uses: actions/upload-artifact@v4
        with:
          name: ai-fitness-coach-${{ matrix.environment }}
          path: apps/ai-fitness-coach/dist
          retention-days: 7

  deploy-staging:
    name: Deploy to Staging
    needs: build
    if: github.ref == 'refs/heads/develop' || (github.event_name == 'workflow_dispatch' && github.event.inputs.environment == 'staging')
    runs-on: ubuntu-latest
    environment:
      name: staging
      url: https://admin-staging.aifitnesscoach.com
    steps:
      - uses: actions/checkout@v4

      - name: Download build artifact
        uses: actions/download-artifact@v4
        with:
          name: ai-fitness-coach-staging
          path: apps/ai-fitness-coach/dist

      - name: Deploy to Firebase
        uses: FirebaseExtended/action-hosting-deploy@v0
        with:
          repoToken: ${{ secrets.GITHUB_TOKEN }}
          firebaseServiceAccount: ${{ secrets.FIREBASE_SERVICE_ACCOUNT_STAGING }}
          projectId: ai-fitness-coach-staging
          target: admin
          entryPoint: apps/ai-fitness-coach

      - name: Notify Slack
        if: always()
        uses: 8398a7/action-slack@v3
        with:
          status: ${{ job.status }}
          fields: repo,message,commit,author,action,eventName,ref,workflow
          text: 'AI Fitness Coach deployed to staging'
        env:
          SLACK_WEBHOOK_URL: ${{ secrets.SLACK_WEBHOOK_URL }}

  deploy-production:
    name: Deploy to Production
    needs: build
    if: github.ref == 'refs/heads/main' || (github.event_name == 'workflow_dispatch' && github.event.inputs.environment == 'production')
    runs-on: ubuntu-latest
    environment:
      name: production
      url: https://admin.aifitnesscoach.com
    steps:
      - uses: actions/checkout@v4

      - name: Download build artifact
        uses: actions/download-artifact@v4
        with:
          name: ai-fitness-coach-production
          path: apps/ai-fitness-coach/dist

      - name: Deploy to Firebase
        uses: FirebaseExtended/action-hosting-deploy@v0
        with:
          repoToken: ${{ secrets.GITHUB_TOKEN }}
          firebaseServiceAccount: ${{ secrets.FIREBASE_SERVICE_ACCOUNT_PRODUCTION }}
          projectId: ai-fitness-coach-prod
          target: admin
          channelId: live
          entryPoint: apps/ai-fitness-coach

      - name: Create Sentry release
        uses: getsentry/action-release@v1
        env:
          SENTRY_AUTH_TOKEN: ${{ secrets.SENTRY_AUTH_TOKEN }}
          SENTRY_ORG: ai-fitness-coach
          SENTRY_PROJECT: ai-fitness-coach
        with:
          environment: production
          sourcemaps: apps/ai-fitness-coach/dist/assets

      - name: Notify Slack
        if: always()
        uses: 8398a7/action-slack@v3
        with:
          status: ${{ job.status }}
          fields: repo,message,commit,author,action,eventName,ref,workflow
          text: 'AI Fitness Coach deployed to production'
        env:
          SLACK_WEBHOOK_URL: ${{ secrets.SLACK_WEBHOOK_URL }}

  preview:
    name: Deploy Preview
    if: github.event_name == 'pull_request'
    needs: lint-and-test
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Setup Node.js
        uses: actions/setup-node@v4
        with:
          node-version: ${{ env.NODE_VERSION }}
          cache: 'npm'
          cache-dependency-path: apps/ai-fitness-coach/package-lock.json

      - name: Install dependencies
        run: npm ci

      - name: Build
        run: npm run build -- --mode staging
        env:
          VITE_API_BASE_URL: ${{ secrets.VITE_API_BASE_URL_STAGING }}

      - name: Deploy Preview
        uses: FirebaseExtended/action-hosting-deploy@v0
        with:
          repoToken: ${{ secrets.GITHUB_TOKEN }}
          firebaseServiceAccount: ${{ secrets.FIREBASE_SERVICE_ACCOUNT_STAGING }}
          projectId: ai-fitness-coach-staging
          entryPoint: apps/ai-fitness-coach
        env:
          FIREBASE_CLI_EXPERIMENTS: webframeworks
```

### Required Secrets

| Secret | Description |
|--------|-------------|
| `FIREBASE_SERVICE_ACCOUNT_STAGING` | Firebase service account for staging |
| `FIREBASE_SERVICE_ACCOUNT_PRODUCTION` | Firebase service account for production |
| `VITE_API_BASE_URL_STAGING` | API URL for staging |
| `VITE_API_BASE_URL_PRODUCTION` | API URL for production |
| `FIREBASE_API_KEY_*` | Firebase API keys per environment |
| `SENTRY_AUTH_TOKEN` | Sentry authentication token |
| `SLACK_WEBHOOK_URL` | Slack notification webhook |

---

## CDN and Caching Configuration

### Firebase Hosting CDN

Firebase Hosting automatically serves content via global CDN. Configure caching in `firebase.json`:

```json
{
  "hosting": {
    "headers": [
      {
        "source": "**/*.@(js|css)",
        "headers": [
          {
            "key": "Cache-Control",
            "value": "public, max-age=31536000, immutable"
          }
        ]
      },
      {
        "source": "**/*.@(jpg|jpeg|gif|png|svg|webp|avif)",
        "headers": [
          {
            "key": "Cache-Control",
            "value": "public, max-age=31536000, immutable"
          }
        ]
      },
      {
        "source": "index.html",
        "headers": [
          {
            "key": "Cache-Control",
            "value": "no-cache, no-store, must-revalidate"
          }
        ]
      },
      {
        "source": "**/*.json",
        "headers": [
          {
            "key": "Cache-Control",
            "value": "public, max-age=3600"
          }
        ]
      }
    ]
  }
}
```

### Cache Strategy

| Resource Type | Cache Duration | Rationale |
|---------------|----------------|-----------|
| JS/CSS (hashed) | 1 year | Immutable, hash changes on update |
| Images | 1 year | Rarely change |
| Fonts | 1 year | Never change |
| index.html | No cache | Must always fetch latest |
| JSON configs | 1 hour | May need updates |
| API responses | No cache | Dynamic data |

### Service Worker (Optional PWA)

`vite.config.ts` with PWA:

```typescript
import { VitePWA } from 'vite-plugin-pwa';

plugins: [
  react(),
  VitePWA({
    registerType: 'autoUpdate',
    workbox: {
      globPatterns: ['**/*.{js,css,html,ico,png,svg,woff2}'],
      runtimeCaching: [
        {
          urlPattern: /^https:\/\/api\.aifitnesscoach\.com\/api/,
          handler: 'NetworkFirst',
          options: {
            cacheName: 'api-cache',
            expiration: {
              maxEntries: 100,
              maxAgeSeconds: 300, // 5 minutes
            },
          },
        },
      ],
    },
    manifest: {
      name: 'AI Fitness Coach Admin',
      short_name: 'AI Fitness Coach',
      theme_color: '#1976d2',
      background_color: '#ffffff',
      display: 'standalone',
      icons: [
        {
          src: '/icon-192.png',
          sizes: '192x192',
          type: 'image/png',
        },
        {
          src: '/icon-512.png',
          sizes: '512x512',
          type: 'image/png',
        },
      ],
    },
  }),
],
```

---

## Rollback Procedures

### Firebase Hosting Rollback

#### View Release History

```bash
# List recent releases
firebase hosting:releases:list --limit 10

# Output shows:
# Version     Created                 Status
# v15         2024-01-15 10:30:00    current
# v14         2024-01-14 15:45:00
# v13         2024-01-13 09:20:00
```

#### Rollback to Previous Version

```bash
# Rollback to specific version
firebase hosting:rollback --version v14

# Clone a previous release to current
firebase hosting:clone ai-fitness-coach-admin:v14 ai-fitness-coach-admin:live
```

### GitHub Actions Rollback

#### Re-run Previous Deployment

1. Go to GitHub Actions
2. Find successful deployment workflow run
3. Click "Re-run all jobs"

#### Deploy Specific Commit

```bash
# Checkout specific commit
git checkout <commit-hash>

# Build and deploy
npm run build
firebase deploy --only hosting
```

### Automated Rollback Script

`scripts/rollback.sh`:

```bash
#!/bin/bash

set -e

# Configuration
PROJECT_ID="ai-fitness-coach-prod"
SITE_ID="ai-fitness-coach-admin"

# Get current version
CURRENT_VERSION=$(firebase hosting:releases:list --project $PROJECT_ID --limit 1 --json | jq -r '.[0].version')
echo "Current version: $CURRENT_VERSION"

# Get previous version
PREVIOUS_VERSION=$(firebase hosting:releases:list --project $PROJECT_ID --limit 2 --json | jq -r '.[1].version')
echo "Previous version: $PREVIOUS_VERSION"

# Confirm rollback
read -p "Rollback to $PREVIOUS_VERSION? (y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    firebase hosting:clone $SITE_ID:$PREVIOUS_VERSION $SITE_ID:live --project $PROJECT_ID
    echo "Rollback complete!"
else
    echo "Rollback cancelled"
fi
```

### Rollback Checklist

1. [ ] Identify the issue requiring rollback
2. [ ] Notify team in Slack/Teams
3. [ ] Identify last known good version
4. [ ] Execute rollback command
5. [ ] Verify site is functioning
6. [ ] Clear CDN cache if necessary
7. [ ] Monitor error rates in Sentry
8. [ ] Document incident

### Emergency Contacts

| Role | Contact |
|------|---------|
| DevOps Lead | devops@aifitnesscoach.com |
| Backend Lead | backend@aifitnesscoach.com |
| On-call Engineer | oncall@aifitnesscoach.com |

---

## Monitoring and Alerts

### Firebase Performance Monitoring

```typescript
// src/lib/firebase.ts
import { getPerformance } from 'firebase/performance';

const perf = getPerformance(app);

// Custom trace
const trace = perf.trace('api_call');
trace.start();
// ... API call
trace.stop();
```

### Sentry Error Tracking

```typescript
// src/lib/sentry.ts
import * as Sentry from '@sentry/react';

Sentry.init({
  dsn: import.meta.env.VITE_SENTRY_DSN,
  environment: import.meta.env.VITE_SENTRY_ENVIRONMENT,
  tracesSampleRate: 1.0,
  replaysSessionSampleRate: 0.1,
  replaysOnErrorSampleRate: 1.0,
  integrations: [
    new Sentry.BrowserTracing(),
    new Sentry.Replay(),
  ],
});
```

---

## Quick Reference

### Deployment Commands

```bash
# Local development
npm run dev

# Build for production
npm run build

# Deploy to staging
firebase deploy --only hosting --project ai-fitness-coach-staging

# Deploy to production
firebase deploy --only hosting --project ai-fitness-coach-prod

# Deploy preview channel
firebase hosting:channel:deploy preview-v2

# Rollback
firebase hosting:rollback
```

### Environment URLs

| Environment | URL |
|-------------|-----|
| Development | http://localhost:5173 |
| Staging | https://admin-staging.aifitnesscoach.com |
| Production | https://admin.aifitnesscoach.com |

---

## Backend Dependencies for Admin Features

The following backend services must be deployed and configured for the AI Fitness Coach's registration approval and rules engine features to work correctly.

### User Registration Approval

#### Required Backend Services

| Service | Purpose | Deployment |
|---------|---------|------------|
| Admin API (`/admin/users/pending`) | Fetch pending registrations | Cloud Run / Cloud Functions |
| Admin API (`/admin/users/:id/approve`) | Process registration approval | Cloud Run / Cloud Functions |
| Admin API (`/admin/users/:id/decline`) | Process registration decline | Cloud Run / Cloud Functions |
| Email Notification Service | Send approval/decline emails to users | Cloud Functions + SendGrid/Mailgun |
| Push Notification Service | Send push notifications to user devices | Cloud Functions + Firebase Cloud Messaging (FCM) |

#### Email Notification Templates

The following email templates must be configured in the email service:

| Template | Trigger | Content |
|----------|---------|---------|
| `registration_approved` | Admin approves registration | Welcome message, login instructions, optional admin note |
| `registration_declined` | Admin declines registration | Decline reason, support contact, re-registration instructions |
| `registration_pending_reminder` | Daily cron (if registrations pending > 24h) | Reminder to admins about pending registrations |

#### Firebase Cloud Messaging Setup

```bash
# Ensure FCM is enabled in Firebase Console
# Configure push notification certificates:
# - iOS: Upload APNs key in Firebase Console > Cloud Messaging
# - Android: google-services.json included in mobile app

# Cloud Function for sending approval push notification
firebase deploy --only functions:onRegistrationApproved
firebase deploy --only functions:onRegistrationDeclined
```

#### Access Control Note

> No Firestore rules needed -- access control is handled at the application level via Firebase Auth JWT + FastAPI middleware. PostgreSQL row-level access is enforced by the service layer.

#### PostgreSQL Indexes

> Indexes are managed via `init-db.sql`. Required indexes include:
> - `users`: `registration_status` + `registered_at` (pending queue)
> - `users`: `registration_status` + `registration_source` (filter by platform)
> - `users`: `registration_status` + `decline_reason` (declined list)

### Rules Engine

#### Required Backend Services

| Service | Purpose | Deployment |
|---------|---------|------------|
| Admin API (`/admin/rules/*`) | Full CRUD for rules | Cloud Run / Cloud Functions |
| Rule Evaluation Service | Evaluate rules against requests | Cloud Run (always-on) |

#### Rule Caching (In-Memory)

Rules are cached in-memory on each service instance using backend API polling or WebSocket updates. No external cache (Redis) is required.

When rules are created or modified in the AI Fitness Coach:

1. Backend API updates the rule in PostgreSQL
2. API polling on consuming services detects the change
3. Services update their in-memory rule cache automatically
4. Rule evaluation service picks up the new/modified rule within seconds

```bash
# Deploy rule-related Cloud Functions
firebase deploy --only functions:onRuleCreated
firebase deploy --only functions:onRuleUpdated
firebase deploy --only functions:onRuleDeleted
```

### Deployment Checklist for New Features

When deploying a version that includes registration approval or rules engine features:

1. [ ] Verify PostgreSQL schema and access control are up to date
2. [ ] Deploy PostgreSQL indexes via init-db.sql
3. [ ] Deploy email notification Cloud Functions
4. [ ] Deploy push notification Cloud Functions
5. [ ] Configure email templates in SendGrid/Mailgun
6. [ ] Deploy rule propagation Cloud Functions
7. [ ] Deploy AI Fitness Coach frontend
9. [ ] Verify pending registrations endpoint returns data
10. [ ] Verify rules CRUD endpoints are functional
11. [ ] Test email delivery for approval/decline
12. [ ] Test push notification delivery
13. [ ] Monitor error rates in Sentry for 30 minutes post-deploy

---

## Support

For deployment issues:
- Check [Firebase Hosting Docs](https://firebase.google.com/docs/hosting)
- Review [Vite Documentation](https://vitejs.dev/)
- Contact DevOps team: devops@aifitnesscoach.com
