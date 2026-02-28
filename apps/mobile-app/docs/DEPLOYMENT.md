# AI Fitness Coach - Mobile App Deployment Guide

This comprehensive guide covers the deployment process for the AI Fitness Coach Flutter mobile application for both Android and iOS platforms.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Environment Configuration](#environment-configuration)
3. [Building for Android](#building-for-android)
4. [Building for iOS](#building-for-ios)
5. [App Store Deployment](#app-store-deployment)
6. [Firebase App Distribution](#firebase-app-distribution)
7. [CI/CD with GitHub Actions](#cicd-with-github-actions)
8. [Version Management](#version-management)
9. [Over-the-Air Updates](#over-the-air-updates)
10. [Troubleshooting](#troubleshooting)

---

## Prerequisites

### Required Software

| Software | Version | Purpose |
|----------|---------|---------|
| Flutter SDK | 3.16+ | Cross-platform development |
| Dart SDK | 3.2+ | Programming language (bundled with Flutter) |
| Android Studio | 2023.1+ | Android development and emulation |
| Xcode | 15.0+ | iOS development (macOS only) |
| CocoaPods | 1.14+ | iOS dependency management |
| Java JDK | 17 | Android build tools |

### Installation

#### Flutter SDK

```bash
# Download Flutter SDK
git clone https://github.com/flutter/flutter.git -b stable

# Add to PATH (add to ~/.bashrc or ~/.zshrc)
export PATH="$PATH:`pwd`/flutter/bin"

# Verify installation
flutter doctor
```

#### Android Studio Setup

1. Download and install [Android Studio](https://developer.android.com/studio)
2. Install Flutter and Dart plugins:
   - Open Android Studio > Settings > Plugins
   - Search and install "Flutter" (Dart plugin installs automatically)
3. Configure Android SDK:
   - Settings > Appearance & Behavior > System Settings > Android SDK
   - Install Android SDK Platform 34 (Android 14)
   - Install Android SDK Build-Tools 34.0.0
   - Install Android SDK Command-line Tools

#### Xcode Setup (macOS only)

```bash
# Install Xcode from App Store, then:
sudo xcode-select --switch /Applications/Xcode.app/Contents/Developer
sudo xcodebuild -runFirstLaunch

# Install CocoaPods
sudo gem install cocoapods

# Accept Xcode license
sudo xcodebuild -license accept
```

### Verify Installation

```bash
flutter doctor -v
```

Expected output should show all checkmarks for:
- Flutter
- Android toolchain
- Xcode (on macOS)
- Android Studio
- VS Code (optional)

---

## Environment Configuration

### Firebase Configuration

#### Android Setup

1. Go to [Firebase Console](https://console.firebase.google.com/)
2. Select your project > Project Settings > Add App > Android
3. Register app with package name: `com.aifitnesscoach.mobile`
4. Download `google-services.json`
5. Place in `android/app/google-services.json`

#### iOS Setup

1. Firebase Console > Add App > iOS
2. Register app with bundle ID: `com.aifitnesscoach.mobile`
3. Download `GoogleService-Info.plist`
4. Place in `ios/Runner/GoogleService-Info.plist`

### Environment Variables

Create environment configuration files for different environments:

#### `lib/config/env/development.dart`

```dart
class DevConfig {
  static const String apiBaseUrl = 'https://api-dev.aifitnesscoach.com';
  static const String firebaseProjectId = 'ai-fitness-coach-dev';
  static const String sentryDsn = 'https://xxx@sentry.io/dev';
  static const bool enableAnalytics = false;
  static const bool enableCrashlytics = true;
}
```

#### `lib/config/env/staging.dart`

```dart
class StagingConfig {
  static const String apiBaseUrl = 'https://api-staging.aifitnesscoach.com';
  static const String firebaseProjectId = 'ai-fitness-coach-staging';
  static const String sentryDsn = 'https://xxx@sentry.io/staging';
  static const bool enableAnalytics = true;
  static const bool enableCrashlytics = true;
}
```

#### `lib/config/env/production.dart`

```dart
class ProdConfig {
  static const String apiBaseUrl = 'https://api.aifitnesscoach.com';
  static const String firebaseProjectId = 'ai-fitness-coach-prod';
  static const String sentryDsn = 'https://xxx@sentry.io/prod';
  static const bool enableAnalytics = true;
  static const bool enableCrashlytics = true;
}
```

### Dart Define Variables

Use compile-time variables for environment selection:

```bash
# Development
flutter run --dart-define=ENV=development

# Staging
flutter run --dart-define=ENV=staging

# Production
flutter run --dart-define=ENV=production
```

### API Keys Management

Create `lib/config/secrets.dart` (git-ignored):

```dart
class Secrets {
  static const String googleMapsApiKey = 'YOUR_GOOGLE_MAPS_KEY';
  static const String stripePublishableKey = 'YOUR_STRIPE_KEY';
  static const String revenueCatApiKey = 'YOUR_REVENUECAT_KEY';
}
```

**Important:** Never commit API keys to version control. Use CI/CD secrets.

---

## Building for Android

### Debug Build

```bash
# Run on connected device
flutter run

# Run with specific flavor
flutter run --flavor development
```

### Release APK

```bash
# Build APK for all ABIs
flutter build apk --release

# Build APK for specific ABI (smaller size)
flutter build apk --release --split-per-abi

# Output location: build/app/outputs/flutter-apk/
```

### App Bundle (AAB) - Recommended for Play Store

```bash
# Build Android App Bundle
flutter build appbundle --release

# With environment
flutter build appbundle --release --dart-define=ENV=production

# Output location: build/app/outputs/bundle/release/app-release.aab
```

### Signing Configuration

#### Generate Keystore

```bash
keytool -genkey -v -keystore ~/upload-keystore.jks -keyalg RSA \
  -keysize 2048 -validity 10000 -alias upload
```

#### Configure `android/key.properties`

```properties
storePassword=<password>
keyPassword=<password>
keyAlias=upload
storeFile=<path-to-keystore>/upload-keystore.jks
```

#### Update `android/app/build.gradle`

```groovy
def keystoreProperties = new Properties()
def keystorePropertiesFile = rootProject.file('key.properties')
if (keystorePropertiesFile.exists()) {
    keystoreProperties.load(new FileInputStream(keystorePropertiesFile))
}

android {
    signingConfigs {
        release {
            keyAlias keystoreProperties['keyAlias']
            keyPassword keystoreProperties['keyPassword']
            storeFile keystoreProperties['storeFile'] ? file(keystoreProperties['storeFile']) : null
            storePassword keystoreProperties['storePassword']
        }
    }
    buildTypes {
        release {
            signingConfig signingConfigs.release
        }
    }
}
```

### ProGuard Configuration

Create `android/app/proguard-rules.pro`:

```proguard
# Flutter
-keep class io.flutter.** { *; }
-keep class io.flutter.plugins.** { *; }

# Firebase
-keep class com.google.firebase.** { *; }

# Gson
-keepattributes Signature
-keepattributes *Annotation*
```

---

## Building for iOS

### Debug Build

```bash
# Run on iOS Simulator
flutter run -d "iPhone 15 Pro"

# Run on physical device
flutter run -d <device-id>
```

### Release Build

```bash
# Build iOS app
flutter build ios --release

# Build without code signing (for CI)
flutter build ios --release --no-codesign
```

### Archive for App Store

```bash
# Build IPA
flutter build ipa --release

# With export options
flutter build ipa --release --export-options-plist=ios/ExportOptions.plist

# Output location: build/ios/ipa/
```

### Code Signing

#### Automatic Signing (Recommended for Development)

1. Open `ios/Runner.xcworkspace` in Xcode
2. Select Runner target > Signing & Capabilities
3. Enable "Automatically manage signing"
4. Select your Team

#### Manual Signing (Recommended for CI/CD)

Create `ios/ExportOptions.plist`:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>method</key>
    <string>app-store</string>
    <key>teamID</key>
    <string>YOUR_TEAM_ID</string>
    <key>uploadBitcode</key>
    <false/>
    <key>uploadSymbols</key>
    <true/>
    <key>signingStyle</key>
    <string>manual</string>
    <key>provisioningProfiles</key>
    <dict>
        <key>com.aifitnesscoach.mobile</key>
        <string>AI Fitness Coach Distribution</string>
    </dict>
</dict>
</plist>
```

### CocoaPods

```bash
cd ios
pod install --repo-update
cd ..
```

---

## App Store Deployment

### Google Play Store

#### Prerequisites

1. [Google Play Developer Account](https://play.google.com/console) ($25 one-time fee)
2. App signing key enrolled in Google Play App Signing
3. Completed store listing

#### Deployment Steps

1. **Create App in Play Console**
   - Go to Play Console > Create App
   - Fill in app details, content rating, pricing

2. **Upload AAB**
   ```bash
   flutter build appbundle --release
   ```
   - Go to Production > Create new release
   - Upload `app-release.aab`

3. **Complete Store Listing**
   - App name, description, screenshots
   - Feature graphic (1024x500)
   - App icon (512x512)
   - Privacy policy URL

4. **Content Rating**
   - Complete IARC questionnaire

5. **Submit for Review**
   - Review typically takes 1-3 days

#### Release Tracks

| Track | Purpose | Users |
|-------|---------|-------|
| Internal testing | Quick testing | Up to 100 |
| Closed testing | Beta users | Invite-only |
| Open testing | Public beta | Anyone |
| Production | Live release | All users |

### Apple App Store

#### Prerequisites

1. [Apple Developer Program](https://developer.apple.com/programs/) ($99/year)
2. App Store Connect account
3. Valid provisioning profiles

#### Deployment Steps

1. **Create App in App Store Connect**
   - Go to App Store Connect > My Apps > "+"
   - Select bundle ID, enter app name

2. **Build and Upload**
   ```bash
   flutter build ipa --release

   # Upload using Transporter or xcrun
   xcrun altool --upload-app -f build/ios/ipa/*.ipa \
     -t ios -u "email@example.com" -p "@keychain:AC_PASSWORD"
   ```

3. **Configure App Information**
   - Screenshots for all device sizes
   - App preview videos (optional)
   - Description, keywords, support URL
   - Privacy policy URL

4. **Submit for Review**
   - Review typically takes 1-2 days
   - Respond promptly to reviewer questions

#### TestFlight

```bash
# Build for TestFlight
flutter build ipa --release

# Upload to TestFlight
xcrun altool --upload-app -f build/ios/ipa/*.ipa \
  -t ios -u "email@example.com" -p "@keychain:AC_PASSWORD"
```

---

## Firebase App Distribution

Firebase App Distribution enables quick testing distribution without app store review.

### Setup

```bash
# Install Firebase CLI
npm install -g firebase-tools

# Login
firebase login

# Install FlutterFire CLI
dart pub global activate flutterfire_cli
```

### Android Distribution

```bash
# Build APK
flutter build apk --release

# Distribute
firebase appdistribution:distribute build/app/outputs/flutter-apk/app-release.apk \
  --app YOUR_ANDROID_APP_ID \
  --groups "qa-testers, beta-users" \
  --release-notes "Bug fixes and performance improvements"
```

### iOS Distribution

```bash
# Build IPA
flutter build ipa --release --export-options-plist=ios/ExportOptions-AdHoc.plist

# Distribute
firebase appdistribution:distribute build/ios/ipa/Runner.ipa \
  --app YOUR_IOS_APP_ID \
  --groups "qa-testers" \
  --release-notes "New features for testing"
```

### Tester Groups

Create tester groups in Firebase Console:
- `internal` - Development team
- `qa-testers` - QA team
- `beta-users` - External beta testers

---

## CI/CD with GitHub Actions

### Workflow File: `.github/workflows/mobile-deploy.yml`

```yaml
name: Mobile App CI/CD

on:
  push:
    branches: [main, develop]
    paths:
      - 'apps/mobile-app/**'
  pull_request:
    branches: [main]
    paths:
      - 'apps/mobile-app/**'
  workflow_dispatch:
    inputs:
      platform:
        description: 'Platform to build'
        required: true
        default: 'both'
        type: choice
        options:
          - android
          - ios
          - both
      track:
        description: 'Release track'
        required: true
        default: 'internal'
        type: choice
        options:
          - internal
          - beta
          - production

env:
  FLUTTER_VERSION: '3.16.0'
  JAVA_VERSION: '17'

jobs:
  analyze:
    name: Analyze & Test
    runs-on: ubuntu-latest
    defaults:
      run:
        working-directory: apps/mobile-app
    steps:
      - uses: actions/checkout@v4

      - uses: subosito/flutter-action@v2
        with:
          flutter-version: ${{ env.FLUTTER_VERSION }}
          cache: true

      - name: Install dependencies
        run: flutter pub get

      - name: Analyze code
        run: flutter analyze

      - name: Run tests
        run: flutter test --coverage

      - name: Upload coverage
        uses: codecov/codecov-action@v3
        with:
          files: coverage/lcov.info

  build-android:
    name: Build Android
    needs: analyze
    runs-on: ubuntu-latest
    if: github.event_name == 'push' || github.event.inputs.platform != 'ios'
    defaults:
      run:
        working-directory: apps/mobile-app
    steps:
      - uses: actions/checkout@v4

      - uses: actions/setup-java@v4
        with:
          distribution: 'temurin'
          java-version: ${{ env.JAVA_VERSION }}

      - uses: subosito/flutter-action@v2
        with:
          flutter-version: ${{ env.FLUTTER_VERSION }}
          cache: true

      - name: Configure signing
        env:
          KEYSTORE_BASE64: ${{ secrets.ANDROID_KEYSTORE_BASE64 }}
          KEY_PROPERTIES: ${{ secrets.ANDROID_KEY_PROPERTIES }}
        run: |
          echo "$KEYSTORE_BASE64" | base64 -d > android/app/upload-keystore.jks
          echo "$KEY_PROPERTIES" > android/key.properties

      - name: Create google-services.json
        env:
          GOOGLE_SERVICES_JSON: ${{ secrets.GOOGLE_SERVICES_JSON }}
        run: echo "$GOOGLE_SERVICES_JSON" > android/app/google-services.json

      - name: Build AAB
        run: |
          flutter build appbundle --release \
            --dart-define=ENV=production \
            --build-number=${{ github.run_number }}

      - name: Upload artifact
        uses: actions/upload-artifact@v4
        with:
          name: android-release
          path: apps/mobile-app/build/app/outputs/bundle/release/app-release.aab

      - name: Deploy to Firebase App Distribution
        if: github.ref == 'refs/heads/develop'
        uses: wzieba/Firebase-Distribution-Github-Action@v1
        with:
          appId: ${{ secrets.FIREBASE_ANDROID_APP_ID }}
          serviceCredentialsFileContent: ${{ secrets.FIREBASE_SERVICE_ACCOUNT }}
          groups: qa-testers
          file: apps/mobile-app/build/app/outputs/bundle/release/app-release.aab
          releaseNotes: "Build ${{ github.run_number }} from commit ${{ github.sha }}"

      - name: Deploy to Play Store
        if: github.ref == 'refs/heads/main'
        uses: r0adkll/upload-google-play@v1
        with:
          serviceAccountJsonPlainText: ${{ secrets.GOOGLE_PLAY_SERVICE_ACCOUNT }}
          packageName: com.aifitnesscoach.mobile
          releaseFiles: apps/mobile-app/build/app/outputs/bundle/release/app-release.aab
          track: ${{ github.event.inputs.track || 'internal' }}
          status: completed

  build-ios:
    name: Build iOS
    needs: analyze
    runs-on: macos-latest
    if: github.event_name == 'push' || github.event.inputs.platform != 'android'
    defaults:
      run:
        working-directory: apps/mobile-app
    steps:
      - uses: actions/checkout@v4

      - uses: subosito/flutter-action@v2
        with:
          flutter-version: ${{ env.FLUTTER_VERSION }}
          cache: true

      - name: Install CocoaPods
        run: |
          cd ios
          pod install --repo-update

      - name: Install Apple certificate
        env:
          BUILD_CERTIFICATE_BASE64: ${{ secrets.APPLE_CERTIFICATE_BASE64 }}
          P12_PASSWORD: ${{ secrets.APPLE_CERTIFICATE_PASSWORD }}
          KEYCHAIN_PASSWORD: ${{ secrets.KEYCHAIN_PASSWORD }}
        run: |
          CERTIFICATE_PATH=$RUNNER_TEMP/build_certificate.p12
          KEYCHAIN_PATH=$RUNNER_TEMP/app-signing.keychain-db

          echo -n "$BUILD_CERTIFICATE_BASE64" | base64 --decode -o $CERTIFICATE_PATH

          security create-keychain -p "$KEYCHAIN_PASSWORD" $KEYCHAIN_PATH
          security set-keychain-settings -lut 21600 $KEYCHAIN_PATH
          security unlock-keychain -p "$KEYCHAIN_PASSWORD" $KEYCHAIN_PATH

          security import $CERTIFICATE_PATH -P "$P12_PASSWORD" -A -t cert -f pkcs12 -k $KEYCHAIN_PATH
          security list-keychain -d user -s $KEYCHAIN_PATH

      - name: Install provisioning profile
        env:
          PROVISIONING_PROFILE_BASE64: ${{ secrets.APPLE_PROVISIONING_PROFILE_BASE64 }}
        run: |
          PP_PATH=$RUNNER_TEMP/build_pp.mobileprovision
          echo -n "$PROVISIONING_PROFILE_BASE64" | base64 --decode -o $PP_PATH
          mkdir -p ~/Library/MobileDevice/Provisioning\ Profiles
          cp $PP_PATH ~/Library/MobileDevice/Provisioning\ Profiles

      - name: Create GoogleService-Info.plist
        env:
          GOOGLE_SERVICE_INFO_PLIST: ${{ secrets.GOOGLE_SERVICE_INFO_PLIST }}
        run: echo "$GOOGLE_SERVICE_INFO_PLIST" > ios/Runner/GoogleService-Info.plist

      - name: Build IPA
        run: |
          flutter build ipa --release \
            --dart-define=ENV=production \
            --build-number=${{ github.run_number }} \
            --export-options-plist=ios/ExportOptions.plist

      - name: Upload artifact
        uses: actions/upload-artifact@v4
        with:
          name: ios-release
          path: apps/mobile-app/build/ios/ipa/*.ipa

      - name: Deploy to Firebase App Distribution
        if: github.ref == 'refs/heads/develop'
        uses: wzieba/Firebase-Distribution-Github-Action@v1
        with:
          appId: ${{ secrets.FIREBASE_IOS_APP_ID }}
          serviceCredentialsFileContent: ${{ secrets.FIREBASE_SERVICE_ACCOUNT }}
          groups: qa-testers
          file: apps/mobile-app/build/ios/ipa/Runner.ipa
          releaseNotes: "Build ${{ github.run_number }} from commit ${{ github.sha }}"

      - name: Deploy to TestFlight
        if: github.ref == 'refs/heads/main'
        env:
          APP_STORE_CONNECT_API_KEY_ID: ${{ secrets.APP_STORE_CONNECT_API_KEY_ID }}
          APP_STORE_CONNECT_ISSUER_ID: ${{ secrets.APP_STORE_CONNECT_ISSUER_ID }}
          APP_STORE_CONNECT_API_KEY: ${{ secrets.APP_STORE_CONNECT_API_KEY }}
        run: |
          xcrun altool --upload-app \
            -f build/ios/ipa/*.ipa \
            -t ios \
            --apiKey $APP_STORE_CONNECT_API_KEY_ID \
            --apiIssuer $APP_STORE_CONNECT_ISSUER_ID

      - name: Cleanup keychain
        if: always()
        run: security delete-keychain $RUNNER_TEMP/app-signing.keychain-db
```

### Required Secrets

| Secret | Description |
|--------|-------------|
| `ANDROID_KEYSTORE_BASE64` | Base64-encoded keystore file |
| `ANDROID_KEY_PROPERTIES` | Contents of key.properties |
| `GOOGLE_SERVICES_JSON` | Firebase Android config |
| `GOOGLE_PLAY_SERVICE_ACCOUNT` | Play Console service account JSON |
| `FIREBASE_ANDROID_APP_ID` | Firebase Android app ID |
| `FIREBASE_IOS_APP_ID` | Firebase iOS app ID |
| `FIREBASE_SERVICE_ACCOUNT` | Firebase service account JSON |
| `APPLE_CERTIFICATE_BASE64` | Base64-encoded .p12 certificate |
| `APPLE_CERTIFICATE_PASSWORD` | Certificate password |
| `APPLE_PROVISIONING_PROFILE_BASE64` | Base64-encoded provisioning profile |
| `GOOGLE_SERVICE_INFO_PLIST` | Firebase iOS config |
| `APP_STORE_CONNECT_API_KEY_ID` | App Store Connect API key ID |
| `APP_STORE_CONNECT_ISSUER_ID` | App Store Connect issuer ID |
| `APP_STORE_CONNECT_API_KEY` | App Store Connect private key |

---

## Version Management

### Semantic Versioning

Follow semantic versioning: `MAJOR.MINOR.PATCH+BUILD`

- **MAJOR**: Breaking changes, major features
- **MINOR**: New features, backward compatible
- **PATCH**: Bug fixes, minor improvements
- **BUILD**: CI build number (auto-incremented)

### Version in `pubspec.yaml`

```yaml
version: 1.2.3+45
```

### Automated Version Bumping

```bash
# Bump patch version
flutter pub run version_bumper patch

# Bump minor version
flutter pub run version_bumper minor

# Bump major version
flutter pub run version_bumper major
```

### Version Script

Create `scripts/bump_version.sh`:

```bash
#!/bin/bash

BUMP_TYPE=${1:-patch}
PUBSPEC="pubspec.yaml"

CURRENT_VERSION=$(grep 'version:' $PUBSPEC | sed 's/version: //')
VERSION_NUMBER=$(echo $CURRENT_VERSION | cut -d'+' -f1)
BUILD_NUMBER=$(echo $CURRENT_VERSION | cut -d'+' -f2)

MAJOR=$(echo $VERSION_NUMBER | cut -d'.' -f1)
MINOR=$(echo $VERSION_NUMBER | cut -d'.' -f2)
PATCH=$(echo $VERSION_NUMBER | cut -d'.' -f3)

case $BUMP_TYPE in
  major)
    MAJOR=$((MAJOR + 1))
    MINOR=0
    PATCH=0
    ;;
  minor)
    MINOR=$((MINOR + 1))
    PATCH=0
    ;;
  patch)
    PATCH=$((PATCH + 1))
    ;;
esac

NEW_BUILD=$((BUILD_NUMBER + 1))
NEW_VERSION="$MAJOR.$MINOR.$PATCH+$NEW_BUILD"

sed -i '' "s/version: .*/version: $NEW_VERSION/" $PUBSPEC
echo "Version bumped to $NEW_VERSION"
```

---

## Over-the-Air Updates

### Shorebird (Recommended)

[Shorebird](https://shorebird.dev/) provides code push for Flutter.

#### Setup

```bash
# Install Shorebird CLI
curl --proto '=https' --tlsv1.2 https://raw.githubusercontent.com/shorebirdtech/install/main/install.sh -sSf | bash

# Login
shorebird login

# Initialize in project
shorebird init
```

#### Release

```bash
# Create initial release
shorebird release android
shorebird release ios

# Push patch (OTA update)
shorebird patch android
shorebird patch ios
```

#### CI Integration

```yaml
- name: Shorebird Patch
  if: github.event_name == 'push' && github.ref == 'refs/heads/hotfix/*'
  run: |
    shorebird patch android --release-version=${{ env.RELEASE_VERSION }}
    shorebird patch ios --release-version=${{ env.RELEASE_VERSION }}
  env:
    SHOREBIRD_TOKEN: ${{ secrets.SHOREBIRD_TOKEN }}
```

### Firebase Remote Config

For feature flags and configuration updates:

```dart
final remoteConfig = FirebaseRemoteConfig.instance;
await remoteConfig.setConfigSettings(RemoteConfigSettings(
  fetchTimeout: const Duration(minutes: 1),
  minimumFetchInterval: const Duration(hours: 1),
));

await remoteConfig.fetchAndActivate();
final featureEnabled = remoteConfig.getBool('new_feature_enabled');
```

---

## Troubleshooting

### Common Android Issues

#### Gradle Build Failures

```bash
# Clean and rebuild
flutter clean
cd android && ./gradlew clean && cd ..
flutter pub get
flutter build apk
```

#### SDK Version Mismatch

Update `android/app/build.gradle`:
```groovy
android {
    compileSdkVersion 34
    defaultConfig {
        minSdkVersion 21
        targetSdkVersion 34
    }
}
```

#### Multidex Issues

```groovy
defaultConfig {
    multiDexEnabled true
}

dependencies {
    implementation 'androidx.multidex:multidex:2.0.1'
}
```

### Common iOS Issues

#### Pod Install Failures

```bash
cd ios
rm -rf Pods Podfile.lock
pod cache clean --all
pod install --repo-update
cd ..
```

#### Code Signing Issues

```bash
# Reset signing
cd ios
rm -rf ~/Library/MobileDevice/Provisioning\ Profiles/*
open Runner.xcworkspace
# Manually configure signing in Xcode
```

#### Bitcode Issues

Disable bitcode in `ios/Runner.xcodeproj`:
```
ENABLE_BITCODE = NO
```

### General Flutter Issues

#### Package Conflicts

```bash
flutter pub upgrade --major-versions
flutter pub outdated
```

#### Cache Issues

```bash
flutter clean
flutter pub cache repair
flutter pub get
```

#### Build Number Issues

Ensure build number is always incrementing:
```bash
# Get current build number from stores and increment
flutter build apk --build-number=$(($CURRENT_BUILD + 1))
```

### Debug Checklist

1. [ ] Flutter SDK version matches CI
2. [ ] All dependencies resolved (`flutter pub get`)
3. [ ] Firebase config files present
4. [ ] Signing keys configured
5. [ ] Environment variables set
6. [ ] Clean build attempted
7. [ ] Device/simulator compatible with target SDK

---

## Quick Reference

### Build Commands

```bash
# Development
flutter run --flavor development --dart-define=ENV=development

# Staging
flutter build apk --flavor staging --dart-define=ENV=staging
flutter build ipa --flavor staging --dart-define=ENV=staging

# Production
flutter build appbundle --release --dart-define=ENV=production
flutter build ipa --release --dart-define=ENV=production
```

### Deployment Commands

```bash
# Firebase App Distribution
firebase appdistribution:distribute <file> --app <app-id> --groups testers

# Play Store (via CI)
# Configured in GitHub Actions workflow

# TestFlight (via CI)
# Configured in GitHub Actions workflow
```

---

## Support

For deployment issues:
- Check [Flutter Deployment Docs](https://docs.flutter.dev/deployment)
- Review [Firebase Documentation](https://firebase.google.com/docs)
- Contact DevOps team: devops@aifitnesscoach.com
