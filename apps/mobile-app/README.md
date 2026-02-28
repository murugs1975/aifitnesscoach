# AI Fitness Coach - Mobile App

End-user facing mobile application for iOS and Android platforms, providing personalized AI-powered fitness coaching.

## Overview

The AI Fitness Coach mobile app delivers a comprehensive health and fitness experience directly to users' smartphones. The app connects with wearable devices, provides AI-driven coaching, and helps users achieve their fitness goals through personalized workout plans, nutrition guidance, and real-time feedback.

## Tech Stack

- **Framework**: Flutter 3.19+
- **Language**: Dart
- **State Management**: Riverpod
- **HTTP Client**: Dio
- **Charts**: fl_chart
- **Authentication**: Firebase Auth
- **Routing**: go_router
- **Minimum iOS Version**: 13.0
- **Minimum Android API**: 24 (Android 7.0)

## Prerequisites

- Flutter SDK 3.19 or higher
- Dart SDK (included with Flutter)
- Android Studio (for Android development)
- Xcode 15+ (for iOS development, macOS only)
- CocoaPods (for iOS dependencies)

## Setup Instructions

### 1. Install Flutter

```bash
# Download Flutter SDK from https://flutter.dev/docs/get-started/install
# Add Flutter to your PATH

# Verify installation
flutter doctor
```

### 2. Clone and Setup

```bash
# Navigate to project directory
cd apps/mobile-app

# Install dependencies
flutter pub get

# Generate code (if using code generation)
flutter pub run build_runner build --delete-conflicting-outputs
```

### 3. Configure Environment

```bash
# Copy environment template
cp config/.env.example config/.env.local

# Edit configuration with your API keys and endpoints
```

### 4. Run the App

```bash
# Run in debug mode
flutter run

# Run on specific device
flutter run -d <device_id>

# List available devices
flutter devices
```

## Build Commands

### Android

```bash
# Debug APK
flutter build apk --debug

# Release APK
flutter build apk --release

# App Bundle (for Play Store)
flutter build appbundle --release

# Build with specific flavor
flutter build apk --release --flavor production
```

### iOS

```bash
# Debug build
flutter build ios --debug

# Release build
flutter build ios --release

# Archive for App Store
flutter build ipa --release
```

### Running Build Scripts

```bash
# Android build script
./scripts/build-android.sh

# iOS build script (macOS only)
./scripts/build-ios.sh
```

## Project Structure

```
mobile-app/
├── lib/
│   ├── core/           # Core utilities, constants, themes
│   ├── features/       # Feature modules (auth, coaching, etc.)
│   ├── shared/         # Shared widgets, models, services
│   └── main.dart       # App entry point
├── docs/               # Documentation
├── config/             # Environment configurations
├── scripts/            # Build and deployment scripts
├── test/               # Unit and widget tests
└── integration_test/   # Integration tests
```

## Testing

```bash
# Run unit tests
flutter test

# Run integration tests
flutter test integration_test

# Run tests with coverage
flutter test --coverage
```

## Contributing

Please read the main repository's contributing guidelines before submitting pull requests.

## License

Proprietary - AI Fitness Coach
