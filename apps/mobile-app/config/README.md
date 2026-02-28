# Configuration

This directory contains environment-specific configuration files for the AI Fitness Coach mobile app.

## Environment Configuration

The app supports multiple environments, each with its own configuration:

### Environments

| Environment | Description | Use Case |
|-------------|-------------|----------|
| `development` | Local development | Day-to-day development work |
| `staging` | Pre-production testing | QA testing, UAT |
| `production` | Live production | End users |

### Configuration Files

```
config/
├── README.md                 # This file
├── .env.example             # Template for environment variables
├── .env.local               # Local development (not committed)
├── firebase/
│   ├── google-services.json.example    # Android Firebase config template
│   └── GoogleService-Info.plist.example # iOS Firebase config template
└── flavors/
    ├── development/
    ├── staging/
    └── production/
```

## Environment Variables

Copy `.env.example` to `.env.local` and configure the following variables:

```env
# API Configuration
API_BASE_URL=http://localhost:8080/api/v1
WS_URL=ws://localhost:8080/ws

# Firebase Configuration
FIREBASE_PROJECT_ID=your-project-id

# Feature Flags
ENABLE_ANALYTICS=false
ENABLE_CRASH_REPORTING=false
ENABLE_DEBUG_LOGGING=true

# Third-party Services
OPENAI_API_KEY=your-api-key (server-side only)
```

## Firebase Configuration

### Android Setup

1. Create a Firebase project at [Firebase Console](https://console.firebase.google.com)
2. Add an Android app with package name: `com.aifitnesscoach.app`
3. Download `google-services.json`
4. Place it in `android/app/google-services.json`

### iOS Setup

1. Add an iOS app in the same Firebase project
2. Use bundle ID: `com.aifitnesscoach.app`
3. Download `GoogleService-Info.plist`
4. Place it in `ios/Runner/GoogleService-Info.plist`

## Build Flavors

The app uses Flutter flavors to manage different environments:

### Running with Flavors

```bash
# Development
flutter run --flavor development --dart-define=ENVIRONMENT=development

# Staging
flutter run --flavor staging --dart-define=ENVIRONMENT=staging

# Production
flutter run --flavor production --dart-define=ENVIRONMENT=production
```

### Building with Flavors

```bash
# Android APK
flutter build apk --flavor production --dart-define=ENVIRONMENT=production

# Android App Bundle
flutter build appbundle --flavor production --dart-define=ENVIRONMENT=production

# iOS
flutter build ios --flavor production --dart-define=ENVIRONMENT=production
```

## Sensitive Data Guidelines

### Never Commit

- API keys
- Firebase configuration files with production credentials
- `.env.local` files
- Signing keys or keystores
- Any credentials or secrets

### Use Secrets Management

For CI/CD pipelines, use secrets management:

- **GitHub Actions**: Repository secrets
- **Bitrise**: Secret environment variables
- **Codemagic**: Encrypted environment variables

## Configuration Priority

Configuration values are loaded in this order (later overrides earlier):

1. Default values in code
2. Environment-specific config class
3. Runtime environment variables (`--dart-define`)

## Adding New Configuration

1. Add the variable to `EnvironmentConfig` class in `lib/core/config/environment.dart`
2. Update all environment factory constructors
3. Add to `.env.example`
4. Document in this README
5. Update CI/CD secrets if needed
