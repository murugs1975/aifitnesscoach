import 'package:flutter/foundation.dart' show kIsWeb, TargetPlatform, defaultTargetPlatform;

/// Environment configuration for the AI Fitness Coach app.
///
/// This class manages environment-specific settings such as API URLs,
/// feature flags, and other configuration values.
class Environment {
  Environment._();

  static late EnvironmentConfig _config;

  /// Initialize the environment configuration.
  /// Call this before running the app.
  static Future<void> initialize() async {
    // In production, this would read from environment variables or config files
    const environment = String.fromEnvironment(
      'ENVIRONMENT',
      defaultValue: 'development',
    );

    _config = switch (environment) {
      'production' => EnvironmentConfig.production(),
      'staging' => EnvironmentConfig.staging(),
      _ => EnvironmentConfig.development(),
    };
  }

  /// Current environment name
  static String get name => _config.name;

  /// Whether the app is running in production
  static bool get isProduction => _config.name == 'production';

  /// Whether the app is running in development
  static bool get isDevelopment => _config.name == 'development';

  /// Base URL for the API
  static String get apiBaseUrl => _config.apiBaseUrl;

  /// WebSocket URL for real-time features
  static String get wsUrl => _config.wsUrl;

  /// Whether to enable debug logging
  static bool get enableDebugLogging => _config.enableDebugLogging;

  /// Whether to enable analytics
  static bool get enableAnalytics => _config.enableAnalytics;

  /// Whether to enable crash reporting
  static bool get enableCrashReporting => _config.enableCrashReporting;

  /// Request timeout duration
  static Duration get requestTimeout => _config.requestTimeout;

  /// Get the base URL for a specific backend service.
  ///
  /// In development, each service runs on its own port.
  /// In staging/production, all traffic goes through the API gateway.
  static String serviceUrl(String serviceName) {
    return _config.serviceUrls[serviceName] ?? _config.apiBaseUrl;
  }
}

/// Configuration values for a specific environment.
class EnvironmentConfig {
  final String name;
  final String apiBaseUrl;
  final String wsUrl;
  final bool enableDebugLogging;
  final bool enableAnalytics;
  final bool enableCrashReporting;
  final Duration requestTimeout;
  final Map<String, String> serviceUrls;

  const EnvironmentConfig({
    required this.name,
    required this.apiBaseUrl,
    required this.wsUrl,
    required this.enableDebugLogging,
    required this.enableAnalytics,
    required this.enableCrashReporting,
    required this.requestTimeout,
    this.serviceUrls = const {},
  });

  /// Development environment configuration
  factory EnvironmentConfig.development() {
    // Android emulator uses 10.0.2.2 to reach the host machine's localhost.
    // Web and other platforms use localhost directly.
    final host = (!kIsWeb && defaultTargetPlatform == TargetPlatform.android)
        ? '10.0.2.2'
        : 'localhost';
    final gateway = 'http://$host:8080/api/v1';
    return EnvironmentConfig(
      name: 'development',
      apiBaseUrl: gateway,
      wsUrl: 'ws://$host:8080/ws',
      enableDebugLogging: true,
      enableAnalytics: false,
      enableCrashReporting: false,
      requestTimeout: const Duration(seconds: 10),
      serviceUrls: {
        'user': gateway,
        'health': gateway,
        'coaching': gateway,
        'chat': gateway,
        'voice': gateway,
        'ml': gateway,
        'admin': gateway,
        'knowledge': gateway,
        'rules': gateway,
      },
    );
  }

  /// Staging environment configuration
  ///
  /// Replace the base URL with your Cloud Run api-gateway URL:
  ///   gcloud run services describe api-gateway --format='value(status.url)' --project=YOUR_STAGING_PROJECT
  factory EnvironmentConfig.staging() {
    const base = 'https://staging-api.aifitnesscoach.com';
    return const EnvironmentConfig(
      name: 'staging',
      apiBaseUrl: '$base/api/v1',
      wsUrl: 'wss://staging-api.aifitnesscoach.com/ws',
      enableDebugLogging: true,
      enableAnalytics: true,
      enableCrashReporting: true,
      requestTimeout: Duration(seconds: 30),
      serviceUrls: {
        'user': base,
        'health': base,
        'coaching': base,
        'chat': base,
        'voice': base,
        'ml': base,
        'admin': base,
        'knowledge': base,
        'rules': base,
      },
    );
  }

  /// Production environment configuration
  ///
  /// Replace the base URL with your Cloud Run api-gateway URL:
  ///   gcloud run services describe api-gateway --format='value(status.url)' --project=YOUR_PROD_PROJECT
  /// Or use a custom domain mapped to the api-gateway Cloud Run service.
  factory EnvironmentConfig.production() {
    const base = 'https://api.aifitnesscoach.com';
    return const EnvironmentConfig(
      name: 'production',
      apiBaseUrl: '$base/api/v1',
      wsUrl: 'wss://api.aifitnesscoach.com/ws',
      enableDebugLogging: false,
      enableAnalytics: true,
      enableCrashReporting: true,
      requestTimeout: Duration(seconds: 30),
      serviceUrls: {
        'user': base,
        'health': base,
        'coaching': base,
        'chat': base,
        'voice': base,
        'ml': base,
        'admin': base,
        'knowledge': base,
        'rules': base,
      },
    );
  }
}
