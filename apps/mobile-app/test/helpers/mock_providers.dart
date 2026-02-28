import 'dart:async';

import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:mocktail/mocktail.dart';

import 'package:ai_fitness_coach/router.dart';

// ============================================================================
// Mock Models
// ============================================================================

/// Represents a user profile in the application.
class UserProfile {
  final String id;
  final String email;
  final String? displayName;
  final String? photoUrl;
  final DateTime createdAt;
  final DateTime updatedAt;
  final UserGoals? goals;
  final UserPreferences? preferences;

  const UserProfile({
    required this.id,
    required this.email,
    this.displayName,
    this.photoUrl,
    required this.createdAt,
    required this.updatedAt,
    this.goals,
    this.preferences,
  });

  UserProfile copyWith({
    String? id,
    String? email,
    String? displayName,
    String? photoUrl,
    DateTime? createdAt,
    DateTime? updatedAt,
    UserGoals? goals,
    UserPreferences? preferences,
  }) {
    return UserProfile(
      id: id ?? this.id,
      email: email ?? this.email,
      displayName: displayName ?? this.displayName,
      photoUrl: photoUrl ?? this.photoUrl,
      createdAt: createdAt ?? this.createdAt,
      updatedAt: updatedAt ?? this.updatedAt,
      goals: goals ?? this.goals,
      preferences: preferences ?? this.preferences,
    );
  }

  factory UserProfile.fromJson(Map<String, dynamic> json) {
    return UserProfile(
      id: json['id'] as String,
      email: json['email'] as String,
      displayName: json['displayName'] as String?,
      photoUrl: json['photoUrl'] as String?,
      createdAt: DateTime.parse(json['createdAt'] as String),
      updatedAt: DateTime.parse(json['updatedAt'] as String),
      goals: json['goals'] != null
          ? UserGoals.fromJson(json['goals'] as Map<String, dynamic>)
          : null,
      preferences: json['preferences'] != null
          ? UserPreferences.fromJson(json['preferences'] as Map<String, dynamic>)
          : null,
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'email': email,
      'displayName': displayName,
      'photoUrl': photoUrl,
      'createdAt': createdAt.toIso8601String(),
      'updatedAt': updatedAt.toIso8601String(),
      'goals': goals?.toJson(),
      'preferences': preferences?.toJson(),
    };
  }

  @override
  bool operator ==(Object other) {
    if (identical(this, other)) return true;
    return other is UserProfile &&
        other.id == id &&
        other.email == email &&
        other.displayName == displayName;
  }

  @override
  int get hashCode => Object.hash(id, email, displayName);
}

/// User fitness goals.
class UserGoals {
  final double? targetWeight;
  final int? weeklyWorkouts;
  final int? dailyCalories;
  final int? dailySteps;

  const UserGoals({
    this.targetWeight,
    this.weeklyWorkouts,
    this.dailyCalories,
    this.dailySteps,
  });

  factory UserGoals.fromJson(Map<String, dynamic> json) {
    return UserGoals(
      targetWeight: json['targetWeight'] as double?,
      weeklyWorkouts: json['weeklyWorkouts'] as int?,
      dailyCalories: json['dailyCalories'] as int?,
      dailySteps: json['dailySteps'] as int?,
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'targetWeight': targetWeight,
      'weeklyWorkouts': weeklyWorkouts,
      'dailyCalories': dailyCalories,
      'dailySteps': dailySteps,
    };
  }
}

/// User preferences.
class UserPreferences {
  final bool darkMode;
  final bool notifications;
  final String measurementUnit;
  final String language;

  const UserPreferences({
    this.darkMode = false,
    this.notifications = true,
    this.measurementUnit = 'metric',
    this.language = 'en',
  });

  factory UserPreferences.fromJson(Map<String, dynamic> json) {
    return UserPreferences(
      darkMode: json['darkMode'] as bool? ?? false,
      notifications: json['notifications'] as bool? ?? true,
      measurementUnit: json['measurementUnit'] as String? ?? 'metric',
      language: json['language'] as String? ?? 'en',
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'darkMode': darkMode,
      'notifications': notifications,
      'measurementUnit': measurementUnit,
      'language': language,
    };
  }
}

/// Represents a health metric data point.
class HealthMetric {
  final String id;
  final HealthMetricType type;
  final double value;
  final String unit;
  final DateTime timestamp;
  final String? source;

  const HealthMetric({
    required this.id,
    required this.type,
    required this.value,
    required this.unit,
    required this.timestamp,
    this.source,
  });

  factory HealthMetric.fromJson(Map<String, dynamic> json) {
    return HealthMetric(
      id: json['id'] as String,
      type: HealthMetricType.values.firstWhere(
        (e) => e.name == json['type'],
        orElse: () => HealthMetricType.steps,
      ),
      value: (json['value'] as num).toDouble(),
      unit: json['unit'] as String,
      timestamp: DateTime.parse(json['timestamp'] as String),
      source: json['source'] as String?,
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'type': type.name,
      'value': value,
      'unit': unit,
      'timestamp': timestamp.toIso8601String(),
      'source': source,
    };
  }

  @override
  bool operator ==(Object other) {
    if (identical(this, other)) return true;
    return other is HealthMetric && other.id == id;
  }

  @override
  int get hashCode => id.hashCode;
}

/// Types of health metrics.
enum HealthMetricType {
  steps,
  heartRate,
  calories,
  distance,
  activeMinutes,
  sleep,
  weight,
  bloodPressure,
  bloodGlucose,
  bodyFat,
  hydration,
}

/// Represents a workout session.
class Workout {
  final String id;
  final String name;
  final WorkoutType type;
  final int durationMinutes;
  final int? caloriesBurned;
  final DateTime scheduledAt;
  final DateTime? completedAt;
  final List<Exercise> exercises;
  final WorkoutStatus status;
  final String? notes;

  const Workout({
    required this.id,
    required this.name,
    required this.type,
    required this.durationMinutes,
    this.caloriesBurned,
    required this.scheduledAt,
    this.completedAt,
    this.exercises = const [],
    this.status = WorkoutStatus.scheduled,
    this.notes,
  });

  bool get isCompleted => status == WorkoutStatus.completed;
  bool get isInProgress => status == WorkoutStatus.inProgress;

  factory Workout.fromJson(Map<String, dynamic> json) {
    return Workout(
      id: json['id'] as String,
      name: json['name'] as String,
      type: WorkoutType.values.firstWhere(
        (e) => e.name == json['type'],
        orElse: () => WorkoutType.strength,
      ),
      durationMinutes: json['durationMinutes'] as int,
      caloriesBurned: json['caloriesBurned'] as int?,
      scheduledAt: DateTime.parse(json['scheduledAt'] as String),
      completedAt: json['completedAt'] != null
          ? DateTime.parse(json['completedAt'] as String)
          : null,
      exercises: (json['exercises'] as List<dynamic>?)
              ?.map((e) => Exercise.fromJson(e as Map<String, dynamic>))
              .toList() ??
          [],
      status: WorkoutStatus.values.firstWhere(
        (e) => e.name == json['status'],
        orElse: () => WorkoutStatus.scheduled,
      ),
      notes: json['notes'] as String?,
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'name': name,
      'type': type.name,
      'durationMinutes': durationMinutes,
      'caloriesBurned': caloriesBurned,
      'scheduledAt': scheduledAt.toIso8601String(),
      'completedAt': completedAt?.toIso8601String(),
      'exercises': exercises.map((e) => e.toJson()).toList(),
      'status': status.name,
      'notes': notes,
    };
  }

  Workout copyWith({
    String? id,
    String? name,
    WorkoutType? type,
    int? durationMinutes,
    int? caloriesBurned,
    DateTime? scheduledAt,
    DateTime? completedAt,
    List<Exercise>? exercises,
    WorkoutStatus? status,
    String? notes,
  }) {
    return Workout(
      id: id ?? this.id,
      name: name ?? this.name,
      type: type ?? this.type,
      durationMinutes: durationMinutes ?? this.durationMinutes,
      caloriesBurned: caloriesBurned ?? this.caloriesBurned,
      scheduledAt: scheduledAt ?? this.scheduledAt,
      completedAt: completedAt ?? this.completedAt,
      exercises: exercises ?? this.exercises,
      status: status ?? this.status,
      notes: notes ?? this.notes,
    );
  }

  @override
  bool operator ==(Object other) {
    if (identical(this, other)) return true;
    return other is Workout && other.id == id;
  }

  @override
  int get hashCode => id.hashCode;
}

/// Workout types.
enum WorkoutType {
  strength,
  cardio,
  hiit,
  yoga,
  pilates,
  cycling,
  running,
  swimming,
  stretching,
  custom,
}

/// Workout status.
enum WorkoutStatus {
  scheduled,
  inProgress,
  completed,
  skipped,
  cancelled,
}

/// Represents an exercise within a workout.
class Exercise {
  final String id;
  final String name;
  final int? sets;
  final int? reps;
  final int? durationSeconds;
  final double? weight;
  final String? instructions;
  final String? videoUrl;

  const Exercise({
    required this.id,
    required this.name,
    this.sets,
    this.reps,
    this.durationSeconds,
    this.weight,
    this.instructions,
    this.videoUrl,
  });

  factory Exercise.fromJson(Map<String, dynamic> json) {
    return Exercise(
      id: json['id'] as String,
      name: json['name'] as String,
      sets: json['sets'] as int?,
      reps: json['reps'] as int?,
      durationSeconds: json['durationSeconds'] as int?,
      weight: (json['weight'] as num?)?.toDouble(),
      instructions: json['instructions'] as String?,
      videoUrl: json['videoUrl'] as String?,
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'name': name,
      'sets': sets,
      'reps': reps,
      'durationSeconds': durationSeconds,
      'weight': weight,
      'instructions': instructions,
      'videoUrl': videoUrl,
    };
  }
}

/// Chat message model.
class ChatMessage {
  final String id;
  final String content;
  final bool isUser;
  final DateTime timestamp;
  final MessageStatus status;

  const ChatMessage({
    required this.id,
    required this.content,
    required this.isUser,
    required this.timestamp,
    this.status = MessageStatus.sent,
  });

  factory ChatMessage.fromJson(Map<String, dynamic> json) {
    return ChatMessage(
      id: json['id'] as String,
      content: json['content'] as String,
      isUser: json['isUser'] as bool,
      timestamp: DateTime.parse(json['timestamp'] as String),
      status: MessageStatus.values.firstWhere(
        (e) => e.name == json['status'],
        orElse: () => MessageStatus.sent,
      ),
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'content': content,
      'isUser': isUser,
      'timestamp': timestamp.toIso8601String(),
      'status': status.name,
    };
  }
}

enum MessageStatus {
  sending,
  sent,
  delivered,
  error,
}

// ============================================================================
// Authentication State
// ============================================================================

/// Authentication state for the app.
class AuthState {
  final UserProfile? user;
  final bool isLoading;
  final String? error;
  final bool isAuthenticated;

  const AuthState({
    this.user,
    this.isLoading = false,
    this.error,
    this.isAuthenticated = false,
  });

  const AuthState.initial()
      : user = null,
        isLoading = false,
        error = null,
        isAuthenticated = false;

  const AuthState.loading()
      : user = null,
        isLoading = true,
        error = null,
        isAuthenticated = false;

  AuthState.authenticated(this.user)
      : isLoading = false,
        error = null,
        isAuthenticated = true;

  AuthState.error(this.error)
      : user = null,
        isLoading = false,
        isAuthenticated = false;

  AuthState copyWith({
    UserProfile? user,
    bool? isLoading,
    String? error,
    bool? isAuthenticated,
  }) {
    return AuthState(
      user: user ?? this.user,
      isLoading: isLoading ?? this.isLoading,
      error: error ?? this.error,
      isAuthenticated: isAuthenticated ?? this.isAuthenticated,
    );
  }
}

// ============================================================================
// Mock Services
// ============================================================================

/// Abstract class for authentication service.
abstract class AuthService {
  Future<UserProfile?> signInWithEmail(String email, String password);
  Future<UserProfile?> signUpWithEmail(String email, String password, String displayName);
  Future<UserProfile?> signInWithGoogle();
  Future<UserProfile?> signInWithApple();
  Future<void> signOut();
  Future<void> resetPassword(String email);
  Future<UserProfile?> getCurrentUser();
  Stream<UserProfile?> get authStateChanges;
}

/// Mock implementation of AuthService for testing.
class MockAuthService extends Mock implements AuthService {}

/// Abstract class for API service.
abstract class ApiService {
  Future<Map<String, dynamic>> get(String endpoint, {Map<String, dynamic>? params});
  Future<Map<String, dynamic>> post(String endpoint, {Map<String, dynamic>? body});
  Future<Map<String, dynamic>> put(String endpoint, {Map<String, dynamic>? body});
  Future<Map<String, dynamic>> delete(String endpoint);
}

/// Mock implementation of ApiService for testing.
class MockApiService extends Mock implements ApiService {}

/// Abstract class for workout service.
abstract class WorkoutService {
  Future<List<Workout>> getWorkouts({DateTime? from, DateTime? to});
  Future<Workout> getWorkoutById(String id);
  Future<Workout> createWorkout(Workout workout);
  Future<Workout> updateWorkout(Workout workout);
  Future<void> deleteWorkout(String id);
  Future<Workout> startWorkout(String id);
  Future<Workout> completeWorkout(String id);
}

/// Mock implementation of WorkoutService for testing.
class MockWorkoutService extends Mock implements WorkoutService {}

/// Abstract class for health service.
abstract class HealthService {
  Future<List<HealthMetric>> getMetrics({
    required HealthMetricType type,
    DateTime? from,
    DateTime? to,
  });
  Future<HealthMetric> addMetric(HealthMetric metric);
  Future<void> syncWithDevice();
  Stream<HealthMetric> get metricStream;
}

/// Mock implementation of HealthService for testing.
class MockHealthService extends Mock implements HealthService {}

/// Abstract class for chat service.
abstract class ChatService {
  Future<ChatMessage> sendMessage(String content);
  Future<List<ChatMessage>> getHistory({int limit = 50, String? before});
  Stream<ChatMessage> get messageStream;
}

/// Mock implementation of ChatService for testing.
class MockChatService extends Mock implements ChatService {}

// ============================================================================
// Mock Providers
// ============================================================================

/// Provider for authentication state.
final authStateProvider = StateNotifierProvider<AuthStateNotifier, AuthState>((ref) {
  return AuthStateNotifier();
});

/// State notifier for authentication.
class AuthStateNotifier extends StateNotifier<AuthState> {
  AuthStateNotifier() : super(const AuthState.initial());

  void setAuthenticated(UserProfile user) {
    state = AuthState.authenticated(user);
  }

  void setLoading() {
    state = const AuthState.loading();
  }

  void setError(String error) {
    state = AuthState.error(error);
  }

  void setUnauthenticated() {
    state = const AuthState.initial();
  }
}

/// Provider for the auth service.
final authServiceProvider = Provider<AuthService>((ref) {
  throw UnimplementedError('Provide a mock in tests');
});

/// Provider for the API service.
final apiServiceProvider = Provider<ApiService>((ref) {
  throw UnimplementedError('Provide a mock in tests');
});

/// Provider for the workout service.
final workoutServiceProvider = Provider<WorkoutService>((ref) {
  throw UnimplementedError('Provide a mock in tests');
});

/// Provider for the health service.
final healthServiceProvider = Provider<HealthService>((ref) {
  throw UnimplementedError('Provide a mock in tests');
});

/// Provider for the chat service.
final chatServiceProvider = Provider<ChatService>((ref) {
  throw UnimplementedError('Provide a mock in tests');
});

/// Provider for workouts list.
final workoutsProvider = FutureProvider<List<Workout>>((ref) async {
  final workoutService = ref.watch(workoutServiceProvider);
  return workoutService.getWorkouts();
});

/// Provider for a single workout by ID.
final workoutByIdProvider = FutureProvider.family<Workout, String>((ref, id) async {
  final workoutService = ref.watch(workoutServiceProvider);
  return workoutService.getWorkoutById(id);
});

/// Provider for health metrics.
final healthMetricsProvider = FutureProvider.family<List<HealthMetric>, HealthMetricType>(
  (ref, type) async {
    final healthService = ref.watch(healthServiceProvider);
    return healthService.getMetrics(type: type);
  },
);

/// Provider for chat messages.
final chatMessagesProvider = FutureProvider<List<ChatMessage>>((ref) async {
  final chatService = ref.watch(chatServiceProvider);
  return chatService.getHistory();
});

/// Provider for user profile.
final userProfileProvider = FutureProvider<UserProfile?>((ref) async {
  final authService = ref.watch(authServiceProvider);
  return authService.getCurrentUser();
});

// ============================================================================
// Test Data Factory
// ============================================================================

/// Factory for creating mock test data.
class MockDataFactory {
  MockDataFactory._();

  /// Creates a mock user profile.
  static UserProfile createUserProfile({
    String id = 'test-user-123',
    String email = 'test@example.com',
    String? displayName = 'Test User',
    String? photoUrl,
    DateTime? createdAt,
    DateTime? updatedAt,
    UserGoals? goals,
    UserPreferences? preferences,
  }) {
    final now = DateTime.now();
    return UserProfile(
      id: id,
      email: email,
      displayName: displayName,
      photoUrl: photoUrl,
      createdAt: createdAt ?? now.subtract(const Duration(days: 30)),
      updatedAt: updatedAt ?? now,
      goals: goals ?? createUserGoals(),
      preferences: preferences ?? const UserPreferences(),
    );
  }

  /// Creates mock user goals.
  static UserGoals createUserGoals({
    double? targetWeight = 70.0,
    int? weeklyWorkouts = 4,
    int? dailyCalories = 2000,
    int? dailySteps = 10000,
  }) {
    return UserGoals(
      targetWeight: targetWeight,
      weeklyWorkouts: weeklyWorkouts,
      dailyCalories: dailyCalories,
      dailySteps: dailySteps,
    );
  }

  /// Creates a mock workout.
  static Workout createWorkout({
    String id = 'workout-123',
    String name = 'Morning Strength Training',
    WorkoutType type = WorkoutType.strength,
    int durationMinutes = 45,
    int? caloriesBurned = 300,
    DateTime? scheduledAt,
    DateTime? completedAt,
    List<Exercise>? exercises,
    WorkoutStatus status = WorkoutStatus.scheduled,
    String? notes,
  }) {
    return Workout(
      id: id,
      name: name,
      type: type,
      durationMinutes: durationMinutes,
      caloriesBurned: caloriesBurned,
      scheduledAt: scheduledAt ?? DateTime.now().add(const Duration(hours: 2)),
      completedAt: completedAt,
      exercises: exercises ?? createExercises(),
      status: status,
      notes: notes,
    );
  }

  /// Creates a list of mock exercises.
  static List<Exercise> createExercises({int count = 5}) {
    final exerciseTemplates = [
      ('Squats', 3, 12, null, 60.0),
      ('Bench Press', 3, 10, null, 40.0),
      ('Deadlifts', 3, 8, null, 80.0),
      ('Pull-ups', 3, 10, null, null),
      ('Plank', null, null, 60, null),
      ('Lunges', 3, 12, null, 20.0),
      ('Shoulder Press', 3, 10, null, 25.0),
      ('Bicep Curls', 3, 12, null, 15.0),
    ];

    return List.generate(
      count.clamp(0, exerciseTemplates.length),
      (index) {
        final template = exerciseTemplates[index];
        return Exercise(
          id: 'exercise-$index',
          name: template.$1,
          sets: template.$2,
          reps: template.$3,
          durationSeconds: template.$4,
          weight: template.$5,
          instructions: 'Perform ${template.$1} with proper form.',
        );
      },
    );
  }

  /// Creates a mock health metric.
  static HealthMetric createHealthMetric({
    String id = 'metric-123',
    HealthMetricType type = HealthMetricType.steps,
    double value = 8500,
    String? unit,
    DateTime? timestamp,
    String? source,
  }) {
    return HealthMetric(
      id: id,
      type: type,
      value: value,
      unit: unit ?? _getDefaultUnit(type),
      timestamp: timestamp ?? DateTime.now(),
      source: source ?? 'Apple Health',
    );
  }

  /// Creates a list of mock health metrics.
  static List<HealthMetric> createHealthMetrics({
    HealthMetricType type = HealthMetricType.steps,
    int count = 7,
    DateTime? startDate,
  }) {
    final start = startDate ?? DateTime.now().subtract(Duration(days: count - 1));
    return List.generate(
      count,
      (index) => createHealthMetric(
        id: 'metric-$index',
        type: type,
        value: _generateValueForType(type),
        timestamp: start.add(Duration(days: index)),
      ),
    );
  }

  /// Creates a mock chat message.
  static ChatMessage createChatMessage({
    String id = 'message-123',
    String content = 'Hello, how can I help you today?',
    bool isUser = false,
    DateTime? timestamp,
    MessageStatus status = MessageStatus.sent,
  }) {
    return ChatMessage(
      id: id,
      content: content,
      isUser: isUser,
      timestamp: timestamp ?? DateTime.now(),
      status: status,
    );
  }

  /// Creates a list of mock chat messages.
  static List<ChatMessage> createChatConversation({int messageCount = 10}) {
    final messages = <ChatMessage>[];
    final now = DateTime.now();

    for (var i = 0; i < messageCount; i++) {
      messages.add(ChatMessage(
        id: 'message-$i',
        content: i % 2 == 0
            ? 'User message ${i ~/ 2 + 1}'
            : 'AI response ${i ~/ 2 + 1}',
        isUser: i % 2 == 0,
        timestamp: now.subtract(Duration(minutes: (messageCount - i) * 2)),
        status: MessageStatus.sent,
      ));
    }

    return messages;
  }

  static String _getDefaultUnit(HealthMetricType type) {
    return switch (type) {
      HealthMetricType.steps => 'steps',
      HealthMetricType.heartRate => 'bpm',
      HealthMetricType.calories => 'kcal',
      HealthMetricType.distance => 'km',
      HealthMetricType.activeMinutes => 'min',
      HealthMetricType.sleep => 'hours',
      HealthMetricType.weight => 'kg',
      HealthMetricType.bloodPressure => 'mmHg',
      HealthMetricType.bloodGlucose => 'mg/dL',
      HealthMetricType.bodyFat => '%',
      HealthMetricType.hydration => 'ml',
    };
  }

  static double _generateValueForType(HealthMetricType type) {
    return switch (type) {
      HealthMetricType.steps => 5000 + (5000 * (DateTime.now().millisecond / 1000)),
      HealthMetricType.heartRate => 60 + (40 * (DateTime.now().millisecond / 1000)),
      HealthMetricType.calories => 1500 + (1000 * (DateTime.now().millisecond / 1000)),
      HealthMetricType.distance => 3 + (7 * (DateTime.now().millisecond / 1000)),
      HealthMetricType.activeMinutes => 20 + (40 * (DateTime.now().millisecond / 1000)),
      HealthMetricType.sleep => 5 + (4 * (DateTime.now().millisecond / 1000)),
      HealthMetricType.weight => 60 + (30 * (DateTime.now().millisecond / 1000)),
      HealthMetricType.bloodPressure => 110 + (30 * (DateTime.now().millisecond / 1000)),
      HealthMetricType.bloodGlucose => 80 + (40 * (DateTime.now().millisecond / 1000)),
      HealthMetricType.bodyFat => 15 + (20 * (DateTime.now().millisecond / 1000)),
      HealthMetricType.hydration => 1500 + (1500 * (DateTime.now().millisecond / 1000)),
    };
  }
}

// ============================================================================
// Provider Override Helpers
// ============================================================================

/// Creates a list of provider overrides for common test scenarios.
class ProviderOverrides {
  ProviderOverrides._();

  /// Creates overrides for authenticated user state.
  static List<Override> authenticated({UserProfile? user}) {
    final mockAuthService = MockAuthService();
    final testUser = user ?? MockDataFactory.createUserProfile();

    when(() => mockAuthService.getCurrentUser())
        .thenAnswer((_) async => testUser);
    when(() => mockAuthService.authStateChanges)
        .thenAnswer((_) => Stream.value(testUser));

    return [
      authServiceProvider.overrideWithValue(mockAuthService),
      authStateProvider.overrideWith((ref) {
        final notifier = AuthStateNotifier();
        notifier.setAuthenticated(testUser);
        return notifier;
      }),
    ];
  }

  /// Creates overrides for unauthenticated state.
  static List<Override> unauthenticated() {
    final mockAuthService = MockAuthService();

    when(() => mockAuthService.getCurrentUser()).thenAnswer((_) async => null);
    when(() => mockAuthService.authStateChanges)
        .thenAnswer((_) => Stream.value(null));

    return [
      authServiceProvider.overrideWithValue(mockAuthService),
      authStateProvider.overrideWith((ref) => AuthStateNotifier()),
    ];
  }

  /// Creates overrides with mock workouts.
  static List<Override> withWorkouts({List<Workout>? workouts}) {
    final mockWorkoutService = MockWorkoutService();
    final testWorkouts = workouts ??
        [
          MockDataFactory.createWorkout(id: 'workout-1', name: 'Morning Run'),
          MockDataFactory.createWorkout(
            id: 'workout-2',
            name: 'Strength Training',
            type: WorkoutType.strength,
          ),
          MockDataFactory.createWorkout(
            id: 'workout-3',
            name: 'Yoga Session',
            type: WorkoutType.yoga,
          ),
        ];

    when(() => mockWorkoutService.getWorkouts(
          from: any(named: 'from'),
          to: any(named: 'to'),
        )).thenAnswer((_) async => testWorkouts);

    for (final workout in testWorkouts) {
      when(() => mockWorkoutService.getWorkoutById(workout.id))
          .thenAnswer((_) async => workout);
    }

    return [
      workoutServiceProvider.overrideWithValue(mockWorkoutService),
    ];
  }

  /// Creates overrides with mock health metrics.
  static List<Override> withHealthMetrics({List<HealthMetric>? metrics}) {
    final mockHealthService = MockHealthService();
    final testMetrics = metrics ?? MockDataFactory.createHealthMetrics();

    when(() => mockHealthService.getMetrics(
          type: any(named: 'type'),
          from: any(named: 'from'),
          to: any(named: 'to'),
        )).thenAnswer((_) async => testMetrics);

    when(() => mockHealthService.metricStream)
        .thenAnswer((_) => Stream.fromIterable(testMetrics));

    return [
      healthServiceProvider.overrideWithValue(mockHealthService),
    ];
  }

  /// Creates overrides with mock chat messages.
  static List<Override> withChatMessages({List<ChatMessage>? messages}) {
    final mockChatService = MockChatService();
    final testMessages = messages ?? MockDataFactory.createChatConversation();

    when(() => mockChatService.getHistory(
          limit: any(named: 'limit'),
          before: any(named: 'before'),
        )).thenAnswer((_) async => testMessages);

    when(() => mockChatService.messageStream)
        .thenAnswer((_) => Stream.fromIterable(testMessages));

    return [
      chatServiceProvider.overrideWithValue(mockChatService),
    ];
  }

  /// Combines multiple override lists.
  static List<Override> combine(List<List<Override>> overrideLists) {
    return overrideLists.expand((list) => list).toList();
  }
}
