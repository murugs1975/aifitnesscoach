# Mobile App Architecture

This document describes the architecture of the AI Fitness Coach mobile application built with Flutter.

---

## Overview

The mobile app follows Clean Architecture principles, ensuring separation of concerns, testability, and maintainability. The architecture is designed to support offline-first functionality and seamless integration with AI coaching services.

---

## 1. Clean Architecture Pattern

### Layer Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                     Presentation Layer                       │
│  (Widgets, Pages, Controllers, View Models)                 │
├─────────────────────────────────────────────────────────────┤
│                      Application Layer                       │
│  (Use Cases, Application Services, DTOs)                    │
├─────────────────────────────────────────────────────────────┤
│                       Domain Layer                          │
│  (Entities, Repository Interfaces, Value Objects)           │
├─────────────────────────────────────────────────────────────┤
│                   Infrastructure Layer                       │
│  (Repository Implementations, API Clients, Local Storage)   │
└─────────────────────────────────────────────────────────────┘
```

### Layer Responsibilities

#### Presentation Layer
- **Widgets**: Reusable UI components
- **Pages**: Full-screen views that compose widgets
- **Controllers**: Handle user input and UI state
- **View Models**: Transform domain data for display

```dart
// Example: Workout Page
class WorkoutPage extends ConsumerWidget {
  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final workoutState = ref.watch(workoutControllerProvider);
    return workoutState.when(
      data: (workout) => WorkoutView(workout: workout),
      loading: () => const LoadingView(),
      error: (e, _) => ErrorView(error: e),
    );
  }
}
```

#### Application Layer
- **Use Cases**: Single-purpose business operations
- **Application Services**: Orchestrate multiple use cases
- **DTOs**: Data transfer between layers

```dart
// Example: Get Today's Workout Use Case
class GetTodayWorkoutUseCase {
  final WorkoutRepository _repository;
  final UserRepository _userRepository;

  Future<Workout> execute() async {
    final user = await _userRepository.getCurrentUser();
    return await _repository.getWorkoutForDate(
      userId: user.id,
      date: DateTime.now(),
    );
  }
}
```

#### Domain Layer
- **Entities**: Core business objects
- **Repository Interfaces**: Abstract data access
- **Value Objects**: Immutable domain values

```dart
// Example: Workout Entity
class Workout {
  final String id;
  final String name;
  final List<Exercise> exercises;
  final Duration estimatedDuration;
  final WorkoutType type;
  final DateTime scheduledDate;

  // Domain logic
  bool get isCompleted => exercises.every((e) => e.isCompleted);
  int get totalSets => exercises.fold(0, (sum, e) => sum + e.sets.length);
}
```

#### Infrastructure Layer
- **Repository Implementations**: Concrete data access
- **API Clients**: Remote service communication
- **Local Storage**: Offline data persistence

```dart
// Example: Workout Repository Implementation
class WorkoutRepositoryImpl implements WorkoutRepository {
  final ApiClient _apiClient;
  final LocalDatabase _database;

  @override
  Future<Workout> getWorkoutForDate({
    required String userId,
    required DateTime date,
  }) async {
    try {
      // Try remote first
      final response = await _apiClient.get('/workouts/$userId/${date.toIso8601String()}');
      final workout = Workout.fromJson(response.data);
      await _database.cacheWorkout(workout);
      return workout;
    } catch (e) {
      // Fallback to local cache
      return await _database.getWorkout(userId, date);
    }
  }
}
```

---

## 2. State Management with Riverpod

### Provider Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        UI Widgets                            │
│              (Consumer, ConsumerWidget, ref.watch)          │
├─────────────────────────────────────────────────────────────┤
│                    State Notifiers                           │
│  (AsyncNotifier, Notifier, StateNotifier)                   │
├─────────────────────────────────────────────────────────────┤
│                       Providers                              │
│  (Provider, FutureProvider, StreamProvider)                 │
├─────────────────────────────────────────────────────────────┤
│                      Repositories                            │
│  (Injected via Provider)                                    │
└─────────────────────────────────────────────────────────────┘
```

### Provider Types Used

#### Service Providers
```dart
// Repository providers
final workoutRepositoryProvider = Provider<WorkoutRepository>((ref) {
  final apiClient = ref.watch(apiClientProvider);
  final database = ref.watch(localDatabaseProvider);
  return WorkoutRepositoryImpl(apiClient, database);
});
```

#### State Notifier Providers
```dart
// Feature state management
@riverpod
class WorkoutController extends _$WorkoutController {
  @override
  Future<WorkoutState> build() async {
    final repository = ref.watch(workoutRepositoryProvider);
    final workout = await repository.getTodayWorkout();
    return WorkoutState(workout: workout);
  }

  Future<void> completeExercise(String exerciseId) async {
    state = const AsyncLoading();
    state = await AsyncValue.guard(() async {
      // Business logic here
    });
  }
}
```

#### Computed Providers
```dart
// Derived state
final completedExercisesProvider = Provider<List<Exercise>>((ref) {
  final workout = ref.watch(currentWorkoutProvider);
  return workout.exercises.where((e) => e.isCompleted).toList();
});
```

### State Management Best Practices

1. **Immutable State**: All state objects are immutable using `freezed`
2. **Single Source of Truth**: Each piece of state has one authoritative source
3. **Unidirectional Data Flow**: State flows down, events flow up
4. **Async State Handling**: Use `AsyncValue` for loading/error states

---

## 3. API Layer with Dio

### API Client Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Feature Services                         │
│  (WorkoutService, ChatService, ProfileService)              │
├─────────────────────────────────────────────────────────────┤
│                      API Client                              │
│  (Dio instance with interceptors)                           │
├─────────────────────────────────────────────────────────────┤
│                      Interceptors                            │
│  (Auth, Logging, Error Handling, Retry)                     │
└─────────────────────────────────────────────────────────────┘
```

### Dio Configuration

```dart
class ApiClient {
  late final Dio _dio;

  ApiClient({required String baseUrl, required TokenStorage tokenStorage}) {
    _dio = Dio(BaseOptions(
      baseUrl: baseUrl,
      connectTimeout: const Duration(seconds: 30),
      receiveTimeout: const Duration(seconds: 30),
      headers: {
        'Content-Type': 'application/json',
        'Accept': 'application/json',
      },
    ));

    // Add interceptors
    _dio.interceptors.addAll([
      AuthInterceptor(tokenStorage),
      LoggingInterceptor(),
      RetryInterceptor(),
      ErrorHandlingInterceptor(),
    ]);
  }
}
```

### Interceptors

#### Authentication Interceptor
```dart
class AuthInterceptor extends Interceptor {
  final TokenStorage _tokenStorage;

  @override
  Future<void> onRequest(
    RequestOptions options,
    RequestInterceptorHandler handler,
  ) async {
    final token = await _tokenStorage.getAccessToken();
    if (token != null) {
      options.headers['Authorization'] = 'Bearer $token';
    }
    handler.next(options);
  }

  @override
  Future<void> onError(
    DioException err,
    ErrorInterceptorHandler handler,
  ) async {
    if (err.response?.statusCode == 401) {
      // Handle token refresh
      try {
        await _refreshToken();
        // Retry original request
        final response = await _dio.fetch(err.requestOptions);
        handler.resolve(response);
        return;
      } catch (e) {
        // Refresh failed, logout user
      }
    }
    handler.next(err);
  }
}
```

#### Error Handling
```dart
class ErrorHandlingInterceptor extends Interceptor {
  @override
  void onError(DioException err, ErrorInterceptorHandler handler) {
    final apiError = switch (err.type) {
      DioExceptionType.connectionTimeout => ApiError.timeout(),
      DioExceptionType.receiveTimeout => ApiError.timeout(),
      DioExceptionType.badResponse => _parseErrorResponse(err.response),
      DioExceptionType.connectionError => ApiError.noConnection(),
      _ => ApiError.unknown(err.message),
    };
    handler.reject(err.copyWith(error: apiError));
  }
}
```

---

## 4. Feature-Based Folder Structure

### Project Structure

```
lib/
├── core/
│   ├── config/
│   │   ├── app_config.dart
│   │   └── environment.dart
│   ├── constants/
│   │   ├── api_constants.dart
│   │   └── app_constants.dart
│   ├── errors/
│   │   ├── app_exception.dart
│   │   └── failure.dart
│   ├── network/
│   │   ├── api_client.dart
│   │   ├── interceptors/
│   │   │   ├── auth_interceptor.dart
│   │   │   ├── logging_interceptor.dart
│   │   │   └── retry_interceptor.dart
│   │   └── network_info.dart
│   ├── storage/
│   │   ├── local_database.dart
│   │   ├── secure_storage.dart
│   │   └── preferences.dart
│   ├── theme/
│   │   ├── app_theme.dart
│   │   ├── colors.dart
│   │   └── typography.dart
│   └── utils/
│       ├── date_utils.dart
│       ├── validators.dart
│       └── extensions.dart
│
├── features/
│   ├── auth/
│   │   ├── data/
│   │   │   ├── datasources/
│   │   │   │   ├── auth_remote_datasource.dart
│   │   │   │   └── auth_local_datasource.dart
│   │   │   ├── models/
│   │   │   │   └── user_model.dart
│   │   │   └── repositories/
│   │   │       └── auth_repository_impl.dart
│   │   ├── domain/
│   │   │   ├── entities/
│   │   │   │   └── user.dart
│   │   │   ├── repositories/
│   │   │   │   └── auth_repository.dart
│   │   │   └── usecases/
│   │   │       ├── login_usecase.dart
│   │   │       ├── logout_usecase.dart
│   │   │       └── register_usecase.dart
│   │   └── presentation/
│   │       ├── controllers/
│   │       │   └── auth_controller.dart
│   │       ├── pages/
│   │       │   ├── login_page.dart
│   │       │   └── register_page.dart
│   │       └── widgets/
│   │           └── auth_form.dart
│   │
│   ├── workout/
│   │   ├── data/
│   │   │   ├── datasources/
│   │   │   ├── models/
│   │   │   └── repositories/
│   │   ├── domain/
│   │   │   ├── entities/
│   │   │   │   ├── workout.dart
│   │   │   │   ├── exercise.dart
│   │   │   │   └── set.dart
│   │   │   ├── repositories/
│   │   │   └── usecases/
│   │   └── presentation/
│   │       ├── controllers/
│   │       ├── pages/
│   │       └── widgets/
│   │
│   ├── chat/
│   │   ├── data/
│   │   ├── domain/
│   │   └── presentation/
│   │
│   ├── progress/
│   │   ├── data/
│   │   ├── domain/
│   │   └── presentation/
│   │
│   ├── profile/
│   │   ├── data/
│   │   ├── domain/
│   │   └── presentation/
│   │
│   └── onboarding/
│       ├── data/
│       ├── domain/
│       └── presentation/
│
├── shared/
│   ├── widgets/
│   │   ├── buttons/
│   │   │   ├── primary_button.dart
│   │   │   └── icon_button.dart
│   │   ├── cards/
│   │   │   ├── workout_card.dart
│   │   │   └── stat_card.dart
│   │   ├── inputs/
│   │   │   ├── text_field.dart
│   │   │   └── dropdown.dart
│   │   └── layouts/
│   │       ├── page_scaffold.dart
│   │       └── loading_overlay.dart
│   ├── models/
│   │   └── result.dart
│   └── services/
│       ├── analytics_service.dart
│       ├── notification_service.dart
│       └── health_service.dart
│
├── app.dart                    # App widget with MaterialApp
├── router.dart                 # GoRouter configuration
└── main.dart                   # Entry point
```

### Feature Module Structure

Each feature follows this internal structure:

```
feature_name/
├── data/                       # Data layer
│   ├── datasources/           # Remote and local data sources
│   ├── models/                # Data models (JSON serialization)
│   └── repositories/          # Repository implementations
│
├── domain/                    # Domain layer
│   ├── entities/              # Business entities
│   ├── repositories/          # Repository interfaces
│   └── usecases/              # Use case classes
│
└── presentation/              # Presentation layer
    ├── controllers/           # State management (Riverpod)
    ├── pages/                 # Full-screen views
    └── widgets/               # Feature-specific widgets
```

---

## 5. Dependency Injection

### Provider Setup

```dart
// Core providers
final dioProvider = Provider<Dio>((ref) {
  return Dio(BaseOptions(baseUrl: Environment.apiBaseUrl));
});

final apiClientProvider = Provider<ApiClient>((ref) {
  final dio = ref.watch(dioProvider);
  final tokenStorage = ref.watch(tokenStorageProvider);
  return ApiClient(dio: dio, tokenStorage: tokenStorage);
});

// Feature providers are scoped to their feature
```

---

## 6. Navigation with GoRouter

### Router Configuration

```dart
final routerProvider = Provider<GoRouter>((ref) {
  final authState = ref.watch(authStateProvider);

  return GoRouter(
    initialLocation: '/',
    redirect: (context, state) {
      final isLoggedIn = authState.isLoggedIn;
      final registrationStatus = authState.registrationStatus;
      final isOnboarding = state.matchedLocation.startsWith('/onboarding');
      final isAuth = state.matchedLocation.startsWith('/auth');
      final isPending = state.matchedLocation == '/registration-pending';
      final isDeclined = state.matchedLocation == '/registration-declined';

      // Not logged in → login screen
      if (!isLoggedIn && !isAuth) {
        return '/auth/login';
      }
      // Logged in but registration pending → pending screen
      if (isLoggedIn && registrationStatus == 'pending' && !isPending) {
        return '/registration-pending';
      }
      // Logged in but registration declined → declined screen
      if (isLoggedIn && registrationStatus == 'declined' && !isDeclined) {
        return '/registration-declined';
      }
      // Logged in and approved → redirect away from auth/pending screens
      if (isLoggedIn && registrationStatus == 'active' && (isAuth || isPending)) {
        return '/';
      }
      return null;
    },
    routes: [
      GoRoute(
        path: '/',
        builder: (context, state) => const HomePage(),
        routes: [
          GoRoute(
            path: 'workout/:id',
            builder: (context, state) => WorkoutPage(
              workoutId: state.pathParameters['id']!,
            ),
          ),
        ],
      ),
      // Registration approval screens
      GoRoute(
        path: '/registration-pending',
        builder: (context, state) => const RegistrationPendingPage(),
      ),
      GoRoute(
        path: '/registration-declined',
        builder: (context, state) => const RegistrationDeclinedPage(),
      ),
      // More routes...
    ],
  );
});
```

### Registration Status Flow

The router enforces a strict gate based on the user's `registrationStatus`:

```
User opens app
      │
      ▼
[Check Auth State]
      │
      ├─ Not logged in ──→ /auth/login
      │
      ├─ Logged in, status: "pending" ──→ /registration-pending
      │     (listens for push notification or polls status)
      │
      ├─ Logged in, status: "declined" ──→ /registration-declined
      │     (shows reason, offers re-register)
      │
      └─ Logged in, status: "active" ──→ / (home) or /onboarding (if first time)
```

The `authStateProvider` fetches `registrationStatus` from the user profile via the backend API and polls for changes periodically, so the app automatically navigates when an admin approves or declines the registration.

---

## 7. Testing Strategy

### Test Structure

```
test/
├── unit/
│   ├── features/
│   │   └── workout/
│   │       ├── domain/
│   │       │   └── usecases/
│   │       └── data/
│   │           └── repositories/
│   └── core/
│
├── widget/
│   └── features/
│       └── workout/
│           └── presentation/
│
└── integration/
    └── features/
```

### Testing Patterns

```dart
// Use case test
void main() {
  late GetTodayWorkoutUseCase useCase;
  late MockWorkoutRepository mockRepository;

  setUp(() {
    mockRepository = MockWorkoutRepository();
    useCase = GetTodayWorkoutUseCase(mockRepository);
  });

  test('should return workout for today', () async {
    // Arrange
    when(mockRepository.getWorkoutForDate(any, any))
        .thenAnswer((_) async => tWorkout);

    // Act
    final result = await useCase.execute();

    // Assert
    expect(result, equals(tWorkout));
    verify(mockRepository.getWorkoutForDate(any, any));
  });
}
```

---

## 8. Offline Support Architecture

### Sync Strategy

```
┌─────────────────────────────────────────────────────────────┐
│                    Sync Manager                              │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐         │
│  │ Operation   │  │ Conflict    │  │ Sync        │         │
│  │ Queue       │  │ Resolver    │  │ Status      │         │
│  └─────────────┘  └─────────────┘  └─────────────┘         │
├─────────────────────────────────────────────────────────────┤
│                  Local Database                              │
│  (SQLite via drift)                                         │
└─────────────────────────────────────────────────────────────┘
```

---

## Conclusion

This architecture provides:
- **Separation of Concerns**: Clear boundaries between layers
- **Testability**: Each layer can be tested in isolation
- **Scalability**: New features follow established patterns
- **Maintainability**: Changes are localized to specific areas
- **Offline Support**: Built-in from the ground up
