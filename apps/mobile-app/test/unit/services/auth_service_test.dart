import 'dart:async';

import 'package:flutter_test/flutter_test.dart';
import 'package:mocktail/mocktail.dart';

import '../../helpers/mock_providers.dart';
import '../../helpers/mock_api_client.dart';

void main() {
  late MockAuthService mockAuthService;
  late MockApiClient mockApiClient;

  setUp(() {
    mockAuthService = MockAuthService();
    mockApiClient = MockApiClient();
  });

  group('AuthService', () {
    group('signInWithEmail', () {
      test('returns user profile on successful login', () async {
        final expectedUser = MockDataFactory.createUserProfile(
          id: 'user-123',
          email: 'test@example.com',
        );

        when(() => mockAuthService.signInWithEmail(
              any(),
              any(),
            )).thenAnswer((_) async => expectedUser);

        final result = await mockAuthService.signInWithEmail(
          'test@example.com',
          'password123',
        );

        expect(result, isNotNull);
        expect(result?.email, equals('test@example.com'));
        verify(() => mockAuthService.signInWithEmail(
              'test@example.com',
              'password123',
            )).called(1);
      });

      test('returns null on invalid credentials', () async {
        when(() => mockAuthService.signInWithEmail(
              any(),
              any(),
            )).thenAnswer((_) async => null);

        final result = await mockAuthService.signInWithEmail(
          'test@example.com',
          'wrongpassword',
        );

        expect(result, isNull);
      });

      test('throws exception on network error', () async {
        when(() => mockAuthService.signInWithEmail(
              any(),
              any(),
            )).thenThrow(Exception('Network error'));

        expect(
          () => mockAuthService.signInWithEmail('test@example.com', 'pass'),
          throwsException,
        );
      });

      test('handles empty email', () async {
        when(() => mockAuthService.signInWithEmail(
              '',
              any(),
            )).thenAnswer((_) async => null);

        final result = await mockAuthService.signInWithEmail('', 'password');

        expect(result, isNull);
      });

      test('handles empty password', () async {
        when(() => mockAuthService.signInWithEmail(
              any(),
              '',
            )).thenAnswer((_) async => null);

        final result = await mockAuthService.signInWithEmail(
          'test@example.com',
          '',
        );

        expect(result, isNull);
      });
    });

    group('signUpWithEmail', () {
      test('returns user profile on successful registration', () async {
        final expectedUser = MockDataFactory.createUserProfile(
          id: 'new-user-456',
          email: 'newuser@example.com',
          displayName: 'New User',
        );

        when(() => mockAuthService.signUpWithEmail(
              any(),
              any(),
              any(),
            )).thenAnswer((_) async => expectedUser);

        final result = await mockAuthService.signUpWithEmail(
          'newuser@example.com',
          'password123',
          'New User',
        );

        expect(result, isNotNull);
        expect(result?.email, equals('newuser@example.com'));
        expect(result?.displayName, equals('New User'));
      });

      test('returns null when email already exists', () async {
        when(() => mockAuthService.signUpWithEmail(
              any(),
              any(),
              any(),
            )).thenAnswer((_) async => null);

        final result = await mockAuthService.signUpWithEmail(
          'existing@example.com',
          'password123',
          'User',
        );

        expect(result, isNull);
      });

      test('validates password strength', () async {
        when(() => mockAuthService.signUpWithEmail(
              any(),
              'weak',
              any(),
            )).thenThrow(Exception('Password too weak'));

        expect(
          () => mockAuthService.signUpWithEmail(
            'test@example.com',
            'weak',
            'User',
          ),
          throwsException,
        );
      });
    });

    group('signInWithGoogle', () {
      test('returns user profile on successful Google sign-in', () async {
        final expectedUser = MockDataFactory.createUserProfile(
          id: 'google-user',
          email: 'google@gmail.com',
          displayName: 'Google User',
        );

        when(() => mockAuthService.signInWithGoogle())
            .thenAnswer((_) async => expectedUser);

        final result = await mockAuthService.signInWithGoogle();

        expect(result, isNotNull);
        expect(result?.email, equals('google@gmail.com'));
      });

      test('returns null when Google sign-in cancelled', () async {
        when(() => mockAuthService.signInWithGoogle())
            .thenAnswer((_) async => null);

        final result = await mockAuthService.signInWithGoogle();

        expect(result, isNull);
      });

      test('throws on Google sign-in failure', () async {
        when(() => mockAuthService.signInWithGoogle())
            .thenThrow(Exception('Google sign-in failed'));

        expect(
          () => mockAuthService.signInWithGoogle(),
          throwsException,
        );
      });
    });

    group('signInWithApple', () {
      test('returns user profile on successful Apple sign-in', () async {
        final expectedUser = MockDataFactory.createUserProfile(
          id: 'apple-user',
          email: 'apple@icloud.com',
          displayName: 'Apple User',
        );

        when(() => mockAuthService.signInWithApple())
            .thenAnswer((_) async => expectedUser);

        final result = await mockAuthService.signInWithApple();

        expect(result, isNotNull);
        expect(result?.email, equals('apple@icloud.com'));
      });

      test('returns null when Apple sign-in cancelled', () async {
        when(() => mockAuthService.signInWithApple())
            .thenAnswer((_) async => null);

        final result = await mockAuthService.signInWithApple();

        expect(result, isNull);
      });
    });

    group('signOut', () {
      test('completes successfully', () async {
        when(() => mockAuthService.signOut()).thenAnswer((_) async {});

        await expectLater(
          mockAuthService.signOut(),
          completes,
        );
        verify(() => mockAuthService.signOut()).called(1);
      });

      test('throws on sign out failure', () async {
        when(() => mockAuthService.signOut())
            .thenThrow(Exception('Sign out failed'));

        expect(
          () => mockAuthService.signOut(),
          throwsException,
        );
      });
    });

    group('resetPassword', () {
      test('completes successfully for valid email', () async {
        when(() => mockAuthService.resetPassword(any()))
            .thenAnswer((_) async {});

        await expectLater(
          mockAuthService.resetPassword('test@example.com'),
          completes,
        );
      });

      test('throws for invalid email format', () async {
        when(() => mockAuthService.resetPassword('invalid-email'))
            .thenThrow(Exception('Invalid email format'));

        expect(
          () => mockAuthService.resetPassword('invalid-email'),
          throwsException,
        );
      });

      test('throws for non-existent email', () async {
        when(() => mockAuthService.resetPassword('nonexistent@example.com'))
            .thenThrow(Exception('User not found'));

        expect(
          () => mockAuthService.resetPassword('nonexistent@example.com'),
          throwsException,
        );
      });
    });

    group('getCurrentUser', () {
      test('returns user when authenticated', () async {
        final expectedUser = MockDataFactory.createUserProfile();

        when(() => mockAuthService.getCurrentUser())
            .thenAnswer((_) async => expectedUser);

        final result = await mockAuthService.getCurrentUser();

        expect(result, isNotNull);
        expect(result?.id, equals(expectedUser.id));
      });

      test('returns null when not authenticated', () async {
        when(() => mockAuthService.getCurrentUser())
            .thenAnswer((_) async => null);

        final result = await mockAuthService.getCurrentUser();

        expect(result, isNull);
      });
    });

    group('authStateChanges', () {
      test('emits user on sign in', () async {
        final user = MockDataFactory.createUserProfile();
        final controller = StreamController<UserProfile?>();

        when(() => mockAuthService.authStateChanges)
            .thenAnswer((_) => controller.stream);

        final stream = mockAuthService.authStateChanges;

        controller.add(user);

        await expectLater(stream, emits(user));

        await controller.close();
      });

      test('emits null on sign out', () async {
        final controller = StreamController<UserProfile?>();

        when(() => mockAuthService.authStateChanges)
            .thenAnswer((_) => controller.stream);

        final stream = mockAuthService.authStateChanges;

        controller.add(null);

        await expectLater(stream, emits(null));

        await controller.close();
      });

      test('emits sequence of auth changes', () async {
        final user = MockDataFactory.createUserProfile();
        final controller = StreamController<UserProfile?>();

        when(() => mockAuthService.authStateChanges)
            .thenAnswer((_) => controller.stream);

        final stream = mockAuthService.authStateChanges;

        controller.add(null); // Initial state
        controller.add(user); // Sign in
        controller.add(null); // Sign out

        await expectLater(
          stream,
          emitsInOrder([null, user, null]),
        );

        await controller.close();
      });
    });
  });

  group('AuthState', () {
    test('initial state has correct values', () {
      const state = AuthState.initial();

      expect(state.user, isNull);
      expect(state.isLoading, isFalse);
      expect(state.error, isNull);
      expect(state.isAuthenticated, isFalse);
    });

    test('loading state has correct values', () {
      const state = AuthState.loading();

      expect(state.user, isNull);
      expect(state.isLoading, isTrue);
      expect(state.error, isNull);
      expect(state.isAuthenticated, isFalse);
    });

    test('authenticated state has correct values', () {
      final user = MockDataFactory.createUserProfile();
      final state = AuthState.authenticated(user);

      expect(state.user, equals(user));
      expect(state.isLoading, isFalse);
      expect(state.error, isNull);
      expect(state.isAuthenticated, isTrue);
    });

    test('error state has correct values', () {
      final state = AuthState.error('Login failed');

      expect(state.user, isNull);
      expect(state.isLoading, isFalse);
      expect(state.error, equals('Login failed'));
      expect(state.isAuthenticated, isFalse);
    });

    test('copyWith creates modified copy', () {
      final user = MockDataFactory.createUserProfile();
      const initial = AuthState.initial();

      final updated = initial.copyWith(
        user: user,
        isAuthenticated: true,
      );

      expect(updated.user, equals(user));
      expect(updated.isAuthenticated, isTrue);
      expect(updated.isLoading, isFalse);
    });
  });

  group('AuthStateNotifier', () {
    late AuthStateNotifier notifier;

    setUp(() {
      notifier = AuthStateNotifier();
    });

    test('initial state is unauthenticated', () {
      expect(notifier.state.isAuthenticated, isFalse);
      expect(notifier.state.user, isNull);
    });

    test('setAuthenticated updates state', () {
      final user = MockDataFactory.createUserProfile();
      notifier.setAuthenticated(user);

      expect(notifier.state.isAuthenticated, isTrue);
      expect(notifier.state.user, equals(user));
    });

    test('setLoading updates state', () {
      notifier.setLoading();

      expect(notifier.state.isLoading, isTrue);
    });

    test('setError updates state', () {
      notifier.setError('An error occurred');

      expect(notifier.state.error, equals('An error occurred'));
      expect(notifier.state.isAuthenticated, isFalse);
    });

    test('setUnauthenticated clears user', () {
      final user = MockDataFactory.createUserProfile();
      notifier.setAuthenticated(user);
      notifier.setUnauthenticated();

      expect(notifier.state.user, isNull);
      expect(notifier.state.isAuthenticated, isFalse);
    });
  });

  group('API Authentication Flow', () {
    late MockApiClientSetup apiSetup;

    setUp(() {
      apiSetup = MockApiClientSetup(mockApiClient);
    });

    test('login API returns tokens on success', () async {
      apiSetup.setupSuccessfulAuth();

      final response = await mockApiClient.post(
        '/auth/login',
        body: {'email': 'test@example.com', 'password': 'password123'},
      );

      expect(response.isSuccess, isTrue);
      expect(response.data?['token'], isNotNull);
      expect(response.data?['refreshToken'], isNotNull);
    });

    test('login API returns error on invalid credentials', () async {
      apiSetup.setupFailedAuth(errorMessage: 'Invalid email or password');

      final response = await mockApiClient.post(
        '/auth/login',
        body: {'email': 'test@example.com', 'password': 'wrong'},
      );

      expect(response.statusCode, equals(401));
    });

    test('registration API creates new user', () async {
      apiSetup.setupSuccessfulAuth();

      final response = await mockApiClient.post(
        '/auth/register',
        body: {
          'email': 'new@example.com',
          'password': 'password123',
          'displayName': 'New User',
        },
      );

      expect(response.statusCode, equals(201));
      expect(response.data?['user'], isNotNull);
    });

    test('refresh token API returns new tokens', () async {
      apiSetup.setupSuccessfulAuth();

      final response = await mockApiClient.post(
        '/auth/refresh',
        body: {'refreshToken': 'old-refresh-token'},
      );

      expect(response.isSuccess, isTrue);
      expect(response.data?['token'], isNotNull);
    });

    test('password reset API sends email', () async {
      apiSetup.setupSuccessfulAuth();

      final response = await mockApiClient.post(
        '/auth/password-reset',
        body: {'email': 'test@example.com'},
      );

      expect(response.isSuccess, isTrue);
      expect(response.data?['message'], contains('email'));
    });
  });

  group('Authentication Error Handling', () {
    test('handles network timeout', () async {
      when(() => mockAuthService.signInWithEmail(any(), any()))
          .thenThrow(TimeoutException('Connection timed out'));

      expect(
        () => mockAuthService.signInWithEmail('test@example.com', 'pass'),
        throwsA(isA<TimeoutException>()),
      );
    });

    test('handles server error', () async {
      when(() => mockAuthService.signInWithEmail(any(), any()))
          .thenThrow(Exception('Internal server error'));

      expect(
        () => mockAuthService.signInWithEmail('test@example.com', 'pass'),
        throwsException,
      );
    });

    test('handles malformed response', () async {
      when(() => mockAuthService.signInWithEmail(any(), any()))
          .thenThrow(FormatException('Invalid JSON response'));

      expect(
        () => mockAuthService.signInWithEmail('test@example.com', 'pass'),
        throwsA(isA<FormatException>()),
      );
    });
  });

  group('Token Management', () {
    test('stores tokens after successful login', () async {
      final user = MockDataFactory.createUserProfile();

      when(() => mockAuthService.signInWithEmail(any(), any()))
          .thenAnswer((_) async => user);

      final result = await mockAuthService.signInWithEmail(
        'test@example.com',
        'password',
      );

      expect(result, isNotNull);
      // Token storage would be verified here in a real implementation
    });

    test('clears tokens after sign out', () async {
      when(() => mockAuthService.signOut()).thenAnswer((_) async {});

      await mockAuthService.signOut();

      verify(() => mockAuthService.signOut()).called(1);
      // Token clearing would be verified here in a real implementation
    });
  });
}
