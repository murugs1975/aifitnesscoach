# Configuration Guide

This document describes the environment variables and configuration options for the AI Fitness Coach app.

## Environment Variables

Create a `.env.local` file in the root directory with the following variables:

### Required Variables

```env
# Firebase Configuration
VITE_FIREBASE_API_KEY=your_firebase_api_key
VITE_FIREBASE_AUTH_DOMAIN=your_project.firebaseapp.com
VITE_FIREBASE_PROJECT_ID=your_project_id
VITE_FIREBASE_STORAGE_BUCKET=your_project.appspot.com
VITE_FIREBASE_MESSAGING_SENDER_ID=your_sender_id
VITE_FIREBASE_APP_ID=your_app_id

# API Configuration
VITE_API_BASE_URL=https://api.your-domain.com
VITE_API_VERSION=v1
```

### Optional Variables

```env
# Feature Flags
VITE_ENABLE_ANALYTICS=true
VITE_ENABLE_DEBUG_MODE=false
VITE_ENABLE_MOCK_DATA=false

# Session Configuration
VITE_SESSION_TIMEOUT_MINUTES=30
VITE_REMEMBER_ME_DAYS=7

# Analytics (optional)
VITE_GA_MEASUREMENT_ID=G-XXXXXXXXXX
VITE_SENTRY_DSN=https://xxx@sentry.io/xxx

# Performance Monitoring
VITE_FIREBASE_PERFORMANCE_ENABLED=true
```

## Environment Files

| File | Purpose | Git Tracked |
|------|---------|-------------|
| `.env` | Default values | Yes |
| `.env.local` | Local overrides | No |
| `.env.development` | Development environment | Yes |
| `.env.staging` | Staging environment | No |
| `.env.production` | Production environment | No |

## Configuration Files

### Firebase Configuration (Authentication Only)

Create `src/config/firebase.ts`:

```typescript
import { initializeApp } from 'firebase/app';
import { getAuth } from 'firebase/auth';

const firebaseConfig = {
  apiKey: import.meta.env.VITE_FIREBASE_API_KEY,
  authDomain: import.meta.env.VITE_FIREBASE_AUTH_DOMAIN,
  projectId: import.meta.env.VITE_FIREBASE_PROJECT_ID,
  storageBucket: import.meta.env.VITE_FIREBASE_STORAGE_BUCKET,
  messagingSenderId: import.meta.env.VITE_FIREBASE_MESSAGING_SENDER_ID,
  appId: import.meta.env.VITE_FIREBASE_APP_ID,
};

export const app = initializeApp(firebaseConfig);
export const auth = getAuth(app);

// Note: The AI Fitness Coach communicates with backend services via REST API
// (using the Axios-based api-client.ts). It does not access PostgreSQL
// or any database directly. All data operations go through the backend
// service endpoints defined by VITE_API_BASE_URL.
```

### API Client Configuration

Create `src/config/api.ts`:

```typescript
import axios from 'axios';

export const apiClient = axios.create({
  baseURL: `${import.meta.env.VITE_API_BASE_URL}/${import.meta.env.VITE_API_VERSION}`,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor for auth token
apiClient.interceptors.request.use(async (config) => {
  const token = await getAuthToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});
```

## Security Notes

1. **Never commit secrets** - All `.env.local` and production env files should be in `.gitignore`
2. **Use environment-specific configs** - Different API endpoints for dev/staging/prod
3. **Rotate secrets regularly** - Update Firebase and API keys periodically
4. **Limit API key scope** - Configure Firebase security rules appropriately

## Deployment Configuration

### Firebase Hosting

See `firebase.json` for hosting configuration:

```json
{
  "hosting": {
    "public": "dist",
    "ignore": ["firebase.json", "**/.*", "**/node_modules/**"],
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
      }
    ]
  }
}
```

### Docker Configuration

Environment variables for Docker deployment can be passed at runtime:

```bash
docker run -p 80:80 \
  -e VITE_FIREBASE_API_KEY=xxx \
  -e VITE_API_BASE_URL=https://api.example.com \
  ai-fitness-coach
```

## Troubleshooting

### Common Issues

1. **Environment variables not loading**
   - Ensure variables are prefixed with `VITE_`
   - Restart the development server after changes

2. **Firebase authentication errors**
   - Verify Firebase project configuration
   - Check authorized domains in Firebase Console

3. **API connection issues**
   - Verify CORS configuration on the API
   - Check network connectivity and firewall rules
