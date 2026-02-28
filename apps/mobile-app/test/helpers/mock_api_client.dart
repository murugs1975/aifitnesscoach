import 'dart:convert';

import 'package:mocktail/mocktail.dart';

/// Mock API client for testing HTTP interactions.
///
/// This class provides mock responses for various API endpoints
/// used throughout the AI Fitness Coach application.

/// Represents an HTTP response structure.
class MockResponse {
  final int statusCode;
  final Map<String, dynamic>? data;
  final String? errorMessage;
  final Map<String, String> headers;

  const MockResponse({
    this.statusCode = 200,
    this.data,
    this.errorMessage,
    this.headers = const {'content-type': 'application/json'},
  });

  bool get isSuccess => statusCode >= 200 && statusCode < 300;

  factory MockResponse.success(Map<String, dynamic> data) {
    return MockResponse(statusCode: 200, data: data);
  }

  factory MockResponse.created(Map<String, dynamic> data) {
    return MockResponse(statusCode: 201, data: data);
  }

  factory MockResponse.noContent() {
    return const MockResponse(statusCode: 204);
  }

  factory MockResponse.badRequest(String message) {
    return MockResponse(
      statusCode: 400,
      errorMessage: message,
      data: {'error': message, 'code': 'BAD_REQUEST'},
    );
  }

  factory MockResponse.unauthorized([String message = 'Unauthorized']) {
    return MockResponse(
      statusCode: 401,
      errorMessage: message,
      data: {'error': message, 'code': 'UNAUTHORIZED'},
    );
  }

  factory MockResponse.forbidden([String message = 'Forbidden']) {
    return MockResponse(
      statusCode: 403,
      errorMessage: message,
      data: {'error': message, 'code': 'FORBIDDEN'},
    );
  }

  factory MockResponse.notFound([String message = 'Not found']) {
    return MockResponse(
      statusCode: 404,
      errorMessage: message,
      data: {'error': message, 'code': 'NOT_FOUND'},
    );
  }

  factory MockResponse.serverError([String message = 'Internal server error']) {
    return MockResponse(
      statusCode: 500,
      errorMessage: message,
      data: {'error': message, 'code': 'INTERNAL_ERROR'},
    );
  }

  factory MockResponse.networkError() {
    return const MockResponse(
      statusCode: 0,
      errorMessage: 'Network error',
    );
  }

  String toJsonString() => jsonEncode(data);
}

/// Abstract class representing the API client interface.
abstract class ApiClient {
  Future<MockResponse> get(
    String path, {
    Map<String, dynamic>? queryParameters,
    Map<String, String>? headers,
  });

  Future<MockResponse> post(
    String path, {
    Map<String, dynamic>? body,
    Map<String, String>? headers,
  });

  Future<MockResponse> put(
    String path, {
    Map<String, dynamic>? body,
    Map<String, String>? headers,
  });

  Future<MockResponse> patch(
    String path, {
    Map<String, dynamic>? body,
    Map<String, String>? headers,
  });

  Future<MockResponse> delete(
    String path, {
    Map<String, String>? headers,
  });
}

/// Mock implementation of the API client.
class MockApiClient extends Mock implements ApiClient {}

/// Provides predefined mock responses for different API endpoints.
class MockApiResponses {
  MockApiResponses._();

  // =========================================================================
  // Authentication Endpoints
  // =========================================================================

  static MockResponse loginSuccess({
    String userId = 'user-123',
    String email = 'test@example.com',
    String displayName = 'Test User',
    String token = 'mock-jwt-token-12345',
    String refreshToken = 'mock-refresh-token-12345',
  }) {
    return MockResponse.success({
      'user': {
        'id': userId,
        'email': email,
        'displayName': displayName,
        'photoUrl': null,
        'createdAt': DateTime.now().subtract(const Duration(days: 30)).toIso8601String(),
        'updatedAt': DateTime.now().toIso8601String(),
      },
      'token': token,
      'refreshToken': refreshToken,
      'expiresIn': 3600,
    });
  }

  static MockResponse loginFailure({
    String message = 'Invalid email or password',
  }) {
    return MockResponse.unauthorized(message);
  }

  static MockResponse registerSuccess({
    String userId = 'user-new-123',
    String email = 'newuser@example.com',
    String displayName = 'New User',
  }) {
    return MockResponse.created({
      'user': {
        'id': userId,
        'email': email,
        'displayName': displayName,
        'photoUrl': null,
        'createdAt': DateTime.now().toIso8601String(),
        'updatedAt': DateTime.now().toIso8601String(),
      },
      'message': 'Registration successful. Please verify your email.',
    });
  }

  static MockResponse registerFailure({
    String message = 'Email already in use',
  }) {
    return MockResponse.badRequest(message);
  }

  static MockResponse refreshTokenSuccess({
    String token = 'new-mock-jwt-token-67890',
    String refreshToken = 'new-mock-refresh-token-67890',
  }) {
    return MockResponse.success({
      'token': token,
      'refreshToken': refreshToken,
      'expiresIn': 3600,
    });
  }

  static MockResponse passwordResetSuccess() {
    return MockResponse.success({
      'message': 'Password reset email sent successfully',
    });
  }

  // =========================================================================
  // User Profile Endpoints
  // =========================================================================

  static MockResponse getUserProfile({
    String userId = 'user-123',
    String email = 'test@example.com',
    String displayName = 'Test User',
  }) {
    return MockResponse.success({
      'id': userId,
      'email': email,
      'displayName': displayName,
      'photoUrl': 'https://example.com/photo.jpg',
      'createdAt': DateTime.now().subtract(const Duration(days: 30)).toIso8601String(),
      'updatedAt': DateTime.now().toIso8601String(),
      'goals': {
        'targetWeight': 70.0,
        'weeklyWorkouts': 4,
        'dailyCalories': 2000,
        'dailySteps': 10000,
      },
      'preferences': {
        'darkMode': false,
        'notifications': true,
        'measurementUnit': 'metric',
        'language': 'en',
      },
    });
  }

  static MockResponse updateUserProfile({
    String userId = 'user-123',
    String displayName = 'Updated User',
  }) {
    return MockResponse.success({
      'id': userId,
      'email': 'test@example.com',
      'displayName': displayName,
      'updatedAt': DateTime.now().toIso8601String(),
    });
  }

  // =========================================================================
  // Workout Endpoints
  // =========================================================================

  static MockResponse getWorkouts({int count = 5}) {
    final workouts = List.generate(count, (index) {
      final scheduledAt = DateTime.now().add(Duration(days: index));
      return {
        'id': 'workout-$index',
        'name': 'Workout ${index + 1}',
        'type': ['strength', 'cardio', 'hiit', 'yoga', 'cycling'][index % 5],
        'durationMinutes': 30 + (index * 5),
        'caloriesBurned': 200 + (index * 50),
        'scheduledAt': scheduledAt.toIso8601String(),
        'completedAt': index < 2 ? scheduledAt.toIso8601String() : null,
        'status': index < 2 ? 'completed' : 'scheduled',
        'exercises': List.generate(
          3,
          (exIndex) => {
            'id': 'exercise-$index-$exIndex',
            'name': 'Exercise ${exIndex + 1}',
            'sets': 3,
            'reps': 12,
            'weight': 20.0 + (exIndex * 5),
          },
        ),
      };
    });

    return MockResponse.success({
      'workouts': workouts,
      'total': count,
      'page': 1,
      'pageSize': 20,
    });
  }

  static MockResponse getWorkoutById(String id) {
    return MockResponse.success({
      'id': id,
      'name': 'Morning Strength Training',
      'type': 'strength',
      'durationMinutes': 45,
      'caloriesBurned': 350,
      'scheduledAt': DateTime.now().toIso8601String(),
      'completedAt': null,
      'status': 'scheduled',
      'exercises': [
        {
          'id': 'exercise-1',
          'name': 'Squats',
          'sets': 3,
          'reps': 12,
          'weight': 60.0,
          'instructions': 'Keep your back straight and go low.',
        },
        {
          'id': 'exercise-2',
          'name': 'Bench Press',
          'sets': 3,
          'reps': 10,
          'weight': 40.0,
          'instructions': 'Control the movement throughout.',
        },
        {
          'id': 'exercise-3',
          'name': 'Deadlifts',
          'sets': 3,
          'reps': 8,
          'weight': 80.0,
          'instructions': 'Engage your core and lift with your legs.',
        },
      ],
      'notes': 'Focus on form over weight.',
    });
  }

  static MockResponse createWorkout(Map<String, dynamic> workout) {
    return MockResponse.created({
      'id': 'workout-new-${DateTime.now().millisecondsSinceEpoch}',
      ...workout,
      'createdAt': DateTime.now().toIso8601String(),
      'updatedAt': DateTime.now().toIso8601String(),
    });
  }

  static MockResponse updateWorkout(String id, Map<String, dynamic> updates) {
    return MockResponse.success({
      'id': id,
      ...updates,
      'updatedAt': DateTime.now().toIso8601String(),
    });
  }

  static MockResponse deleteWorkout() {
    return MockResponse.noContent();
  }

  static MockResponse workoutNotFound() {
    return MockResponse.notFound('Workout not found');
  }

  // =========================================================================
  // Health Metrics Endpoints
  // =========================================================================

  static MockResponse getHealthMetrics({
    String type = 'steps',
    int days = 7,
  }) {
    final metrics = List.generate(days, (index) {
      final date = DateTime.now().subtract(Duration(days: days - 1 - index));
      return {
        'id': 'metric-$index',
        'type': type,
        'value': _generateMetricValue(type),
        'unit': _getMetricUnit(type),
        'timestamp': date.toIso8601String(),
        'source': 'Apple Health',
      };
    });

    return MockResponse.success({
      'metrics': metrics,
      'summary': {
        'average': metrics.fold<double>(
                0, (sum, m) => sum + (m['value'] as double)) /
            metrics.length,
        'min': metrics
            .map((m) => m['value'] as double)
            .reduce((a, b) => a < b ? a : b),
        'max': metrics
            .map((m) => m['value'] as double)
            .reduce((a, b) => a > b ? a : b),
        'total': metrics.fold<double>(0, (sum, m) => sum + (m['value'] as double)),
      },
    });
  }

  static MockResponse addHealthMetric(Map<String, dynamic> metric) {
    return MockResponse.created({
      'id': 'metric-new-${DateTime.now().millisecondsSinceEpoch}',
      ...metric,
      'createdAt': DateTime.now().toIso8601String(),
    });
  }

  static MockResponse syncHealthData() {
    return MockResponse.success({
      'synced': true,
      'metricsAdded': 15,
      'lastSyncAt': DateTime.now().toIso8601String(),
    });
  }

  static double _generateMetricValue(String type) {
    final random = DateTime.now().millisecond / 1000;
    return switch (type) {
      'steps' => 5000 + (random * 10000),
      'heartRate' => 60 + (random * 40),
      'calories' => 1500 + (random * 1000),
      'distance' => 3 + (random * 10),
      'activeMinutes' => 20 + (random * 60),
      'sleep' => 5 + (random * 4),
      'weight' => 65 + (random * 10),
      _ => 100 + (random * 100),
    };
  }

  static String _getMetricUnit(String type) {
    return switch (type) {
      'steps' => 'steps',
      'heartRate' => 'bpm',
      'calories' => 'kcal',
      'distance' => 'km',
      'activeMinutes' => 'min',
      'sleep' => 'hours',
      'weight' => 'kg',
      _ => 'units',
    };
  }

  // =========================================================================
  // Chat Endpoints
  // =========================================================================

  static MockResponse getChatHistory({int count = 20}) {
    final messages = List.generate(count, (index) {
      final isUser = index % 2 == 0;
      return {
        'id': 'message-$index',
        'content': isUser
            ? 'User question ${index ~/ 2 + 1}'
            : 'AI response ${index ~/ 2 + 1}. Here is some helpful advice about your fitness goals.',
        'isUser': isUser,
        'timestamp': DateTime.now()
            .subtract(Duration(minutes: (count - index) * 2))
            .toIso8601String(),
        'status': 'sent',
      };
    });

    return MockResponse.success({
      'messages': messages,
      'hasMore': false,
    });
  }

  static MockResponse sendChatMessage(String content) {
    final userMessageId = 'msg-user-${DateTime.now().millisecondsSinceEpoch}';
    final aiMessageId = 'msg-ai-${DateTime.now().millisecondsSinceEpoch}';

    return MockResponse.success({
      'userMessage': {
        'id': userMessageId,
        'content': content,
        'isUser': true,
        'timestamp': DateTime.now().toIso8601String(),
        'status': 'sent',
      },
      'aiResponse': {
        'id': aiMessageId,
        'content': _generateAIResponse(content),
        'isUser': false,
        'timestamp': DateTime.now().add(const Duration(seconds: 1)).toIso8601String(),
        'status': 'sent',
      },
    });
  }

  static String _generateAIResponse(String userMessage) {
    final lowerMessage = userMessage.toLowerCase();

    if (lowerMessage.contains('workout') || lowerMessage.contains('exercise')) {
      return 'Based on your fitness goals, I recommend a combination of strength training and cardio. '
          'Would you like me to create a personalized workout plan for you?';
    }

    if (lowerMessage.contains('diet') || lowerMessage.contains('nutrition') || lowerMessage.contains('eat')) {
      return 'Nutrition plays a crucial role in achieving your fitness goals. '
          'I suggest focusing on protein-rich foods and complex carbohydrates. '
          'Would you like specific meal recommendations?';
    }

    if (lowerMessage.contains('weight') || lowerMessage.contains('lose') || lowerMessage.contains('gain')) {
      return 'Managing weight effectively requires a balance of proper nutrition and consistent exercise. '
          'Let me help you create a sustainable plan that fits your lifestyle.';
    }

    return 'I understand your question. Based on your fitness profile and goals, '
        'I can provide personalized recommendations. What specific aspect would you like to focus on?';
  }

  // =========================================================================
  // Error Responses
  // =========================================================================

  static MockResponse validationError(Map<String, String> errors) {
    return MockResponse(
      statusCode: 422,
      data: {
        'error': 'Validation failed',
        'code': 'VALIDATION_ERROR',
        'details': errors,
      },
    );
  }

  static MockResponse rateLimitExceeded() {
    return MockResponse(
      statusCode: 429,
      data: {
        'error': 'Rate limit exceeded',
        'code': 'RATE_LIMIT_EXCEEDED',
        'retryAfter': 60,
      },
    );
  }

  static MockResponse maintenanceMode() {
    return MockResponse(
      statusCode: 503,
      data: {
        'error': 'Service temporarily unavailable',
        'code': 'MAINTENANCE',
        'estimatedEndTime': DateTime.now().add(const Duration(hours: 1)).toIso8601String(),
      },
    );
  }
}

/// Helper class for setting up mock API client with predefined responses.
class MockApiClientSetup {
  final MockApiClient client;

  MockApiClientSetup(this.client);

  /// Sets up successful authentication flow.
  void setupSuccessfulAuth() {
    when(() => client.post(
          '/auth/login',
          body: any(named: 'body'),
          headers: any(named: 'headers'),
        )).thenAnswer((_) async => MockApiResponses.loginSuccess());

    when(() => client.post(
          '/auth/register',
          body: any(named: 'body'),
          headers: any(named: 'headers'),
        )).thenAnswer((_) async => MockApiResponses.registerSuccess());

    when(() => client.post(
          '/auth/refresh',
          body: any(named: 'body'),
          headers: any(named: 'headers'),
        )).thenAnswer((_) async => MockApiResponses.refreshTokenSuccess());

    when(() => client.post(
          '/auth/password-reset',
          body: any(named: 'body'),
          headers: any(named: 'headers'),
        )).thenAnswer((_) async => MockApiResponses.passwordResetSuccess());
  }

  /// Sets up failed authentication.
  void setupFailedAuth({String? errorMessage}) {
    when(() => client.post(
          '/auth/login',
          body: any(named: 'body'),
          headers: any(named: 'headers'),
        )).thenAnswer(
      (_) async => MockApiResponses.loginFailure(
        message: errorMessage ?? 'Invalid credentials',
      ),
    );
  }

  /// Sets up user profile endpoints.
  void setupUserProfile() {
    when(() => client.get(
          any(that: startsWith('/users/')),
          queryParameters: any(named: 'queryParameters'),
          headers: any(named: 'headers'),
        )).thenAnswer((_) async => MockApiResponses.getUserProfile());

    when(() => client.put(
          any(that: startsWith('/users/')),
          body: any(named: 'body'),
          headers: any(named: 'headers'),
        )).thenAnswer((_) async => MockApiResponses.updateUserProfile());
  }

  /// Sets up workout endpoints.
  void setupWorkouts() {
    when(() => client.get(
          '/workouts',
          queryParameters: any(named: 'queryParameters'),
          headers: any(named: 'headers'),
        )).thenAnswer((_) async => MockApiResponses.getWorkouts());

    when(() => client.get(
          any(that: startsWith('/workouts/')),
          queryParameters: any(named: 'queryParameters'),
          headers: any(named: 'headers'),
        )).thenAnswer((invocation) async {
      final path = invocation.positionalArguments[0] as String;
      final id = path.split('/').last;
      return MockApiResponses.getWorkoutById(id);
    });

    when(() => client.post(
          '/workouts',
          body: any(named: 'body'),
          headers: any(named: 'headers'),
        )).thenAnswer((invocation) async {
      final body = invocation.namedArguments[#body] as Map<String, dynamic>?;
      return MockApiResponses.createWorkout(body ?? {});
    });

    when(() => client.put(
          any(that: startsWith('/workouts/')),
          body: any(named: 'body'),
          headers: any(named: 'headers'),
        )).thenAnswer((invocation) async {
      final path = invocation.positionalArguments[0] as String;
      final id = path.split('/').last;
      final body = invocation.namedArguments[#body] as Map<String, dynamic>?;
      return MockApiResponses.updateWorkout(id, body ?? {});
    });

    when(() => client.delete(
          any(that: startsWith('/workouts/')),
          headers: any(named: 'headers'),
        )).thenAnswer((_) async => MockApiResponses.deleteWorkout());
  }

  /// Sets up health metrics endpoints.
  void setupHealthMetrics() {
    when(() => client.get(
          '/health-metrics',
          queryParameters: any(named: 'queryParameters'),
          headers: any(named: 'headers'),
        )).thenAnswer((_) async => MockApiResponses.getHealthMetrics());

    when(() => client.post(
          '/health-metrics',
          body: any(named: 'body'),
          headers: any(named: 'headers'),
        )).thenAnswer((invocation) async {
      final body = invocation.namedArguments[#body] as Map<String, dynamic>?;
      return MockApiResponses.addHealthMetric(body ?? {});
    });

    when(() => client.post(
          '/health-metrics/sync',
          body: any(named: 'body'),
          headers: any(named: 'headers'),
        )).thenAnswer((_) async => MockApiResponses.syncHealthData());
  }

  /// Sets up chat endpoints.
  void setupChat() {
    when(() => client.get(
          '/chat/history',
          queryParameters: any(named: 'queryParameters'),
          headers: any(named: 'headers'),
        )).thenAnswer((_) async => MockApiResponses.getChatHistory());

    when(() => client.post(
          '/chat/messages',
          body: any(named: 'body'),
          headers: any(named: 'headers'),
        )).thenAnswer((invocation) async {
      final body = invocation.namedArguments[#body] as Map<String, dynamic>?;
      final content = body?['content'] as String? ?? '';
      return MockApiResponses.sendChatMessage(content);
    });
  }

  /// Sets up all endpoints for a full app test.
  void setupAll() {
    setupSuccessfulAuth();
    setupUserProfile();
    setupWorkouts();
    setupHealthMetrics();
    setupChat();
  }

  /// Sets up network error for all requests.
  void setupNetworkError() {
    when(() => client.get(
          any(),
          queryParameters: any(named: 'queryParameters'),
          headers: any(named: 'headers'),
        )).thenAnswer((_) async => MockResponse.networkError());

    when(() => client.post(
          any(),
          body: any(named: 'body'),
          headers: any(named: 'headers'),
        )).thenAnswer((_) async => MockResponse.networkError());

    when(() => client.put(
          any(),
          body: any(named: 'body'),
          headers: any(named: 'headers'),
        )).thenAnswer((_) async => MockResponse.networkError());

    when(() => client.delete(
          any(),
          headers: any(named: 'headers'),
        )).thenAnswer((_) async => MockResponse.networkError());
  }

  /// Sets up server error for all requests.
  void setupServerError() {
    when(() => client.get(
          any(),
          queryParameters: any(named: 'queryParameters'),
          headers: any(named: 'headers'),
        )).thenAnswer((_) async => MockResponse.serverError());

    when(() => client.post(
          any(),
          body: any(named: 'body'),
          headers: any(named: 'headers'),
        )).thenAnswer((_) async => MockResponse.serverError());
  }
}
