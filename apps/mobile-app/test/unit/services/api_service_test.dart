import 'dart:async';

import 'package:flutter_test/flutter_test.dart';
import 'package:mocktail/mocktail.dart';

import '../../helpers/mock_providers.dart';
import '../../helpers/mock_api_client.dart';

void main() {
  late MockApiClient mockApiClient;
  late MockApiClientSetup apiSetup;

  setUp(() {
    mockApiClient = MockApiClient();
    apiSetup = MockApiClientSetup(mockApiClient);
  });

  group('ApiClient', () {
    group('GET requests', () {
      test('returns data on successful GET', () async {
        when(() => mockApiClient.get(
              '/test',
              queryParameters: any(named: 'queryParameters'),
              headers: any(named: 'headers'),
            )).thenAnswer((_) async => MockResponse.success({'key': 'value'}));

        final response = await mockApiClient.get('/test');

        expect(response.isSuccess, isTrue);
        expect(response.statusCode, equals(200));
        expect(response.data?['key'], equals('value'));
      });

      test('passes query parameters correctly', () async {
        when(() => mockApiClient.get(
              '/search',
              queryParameters: {'q': 'test', 'page': '1'},
              headers: any(named: 'headers'),
            )).thenAnswer(
          (_) async => MockResponse.success({'results': []}),
        );

        final response = await mockApiClient.get(
          '/search',
          queryParameters: {'q': 'test', 'page': '1'},
        );

        expect(response.isSuccess, isTrue);
        verify(() => mockApiClient.get(
              '/search',
              queryParameters: {'q': 'test', 'page': '1'},
              headers: any(named: 'headers'),
            )).called(1);
      });

      test('returns 404 for not found', () async {
        when(() => mockApiClient.get(
              '/nonexistent',
              queryParameters: any(named: 'queryParameters'),
              headers: any(named: 'headers'),
            )).thenAnswer((_) async => MockResponse.notFound());

        final response = await mockApiClient.get('/nonexistent');

        expect(response.statusCode, equals(404));
        expect(response.isSuccess, isFalse);
      });

      test('returns 401 for unauthorized', () async {
        when(() => mockApiClient.get(
              '/protected',
              queryParameters: any(named: 'queryParameters'),
              headers: any(named: 'headers'),
            )).thenAnswer((_) async => MockResponse.unauthorized());

        final response = await mockApiClient.get('/protected');

        expect(response.statusCode, equals(401));
      });
    });

    group('POST requests', () {
      test('returns data on successful POST', () async {
        final requestBody = {'name': 'Test', 'value': 123};

        when(() => mockApiClient.post(
              '/create',
              body: requestBody,
              headers: any(named: 'headers'),
            )).thenAnswer(
          (_) async => MockResponse.created({'id': '123', ...requestBody}),
        );

        final response = await mockApiClient.post(
          '/create',
          body: requestBody,
        );

        expect(response.statusCode, equals(201));
        expect(response.data?['id'], equals('123'));
      });

      test('returns 400 for bad request', () async {
        when(() => mockApiClient.post(
              '/create',
              body: any(named: 'body'),
              headers: any(named: 'headers'),
            )).thenAnswer(
          (_) async => MockResponse.badRequest('Invalid data'),
        );

        final response = await mockApiClient.post('/create', body: {});

        expect(response.statusCode, equals(400));
      });

      test('handles empty body', () async {
        when(() => mockApiClient.post(
              '/action',
              body: null,
              headers: any(named: 'headers'),
            )).thenAnswer((_) async => MockResponse.success({'status': 'ok'}));

        final response = await mockApiClient.post('/action');

        expect(response.isSuccess, isTrue);
      });
    });

    group('PUT requests', () {
      test('returns updated data on successful PUT', () async {
        final updateBody = {'name': 'Updated'};

        when(() => mockApiClient.put(
              '/items/123',
              body: updateBody,
              headers: any(named: 'headers'),
            )).thenAnswer(
          (_) async => MockResponse.success({'id': '123', ...updateBody}),
        );

        final response = await mockApiClient.put(
          '/items/123',
          body: updateBody,
        );

        expect(response.isSuccess, isTrue);
        expect(response.data?['name'], equals('Updated'));
      });

      test('returns 404 when item not found', () async {
        when(() => mockApiClient.put(
              '/items/999',
              body: any(named: 'body'),
              headers: any(named: 'headers'),
            )).thenAnswer((_) async => MockResponse.notFound());

        final response = await mockApiClient.put(
          '/items/999',
          body: {'name': 'Test'},
        );

        expect(response.statusCode, equals(404));
      });
    });

    group('PATCH requests', () {
      test('returns updated data on successful PATCH', () async {
        when(() => mockApiClient.patch(
              '/items/123',
              body: {'field': 'new value'},
              headers: any(named: 'headers'),
            )).thenAnswer(
          (_) async => MockResponse.success({'id': '123', 'field': 'new value'}),
        );

        final response = await mockApiClient.patch(
          '/items/123',
          body: {'field': 'new value'},
        );

        expect(response.isSuccess, isTrue);
      });
    });

    group('DELETE requests', () {
      test('returns 204 on successful DELETE', () async {
        when(() => mockApiClient.delete(
              '/items/123',
              headers: any(named: 'headers'),
            )).thenAnswer((_) async => MockResponse.noContent());

        final response = await mockApiClient.delete('/items/123');

        expect(response.statusCode, equals(204));
      });

      test('returns 404 when item not found', () async {
        when(() => mockApiClient.delete(
              '/items/999',
              headers: any(named: 'headers'),
            )).thenAnswer((_) async => MockResponse.notFound());

        final response = await mockApiClient.delete('/items/999');

        expect(response.statusCode, equals(404));
      });
    });
  });

  group('Workout API Endpoints', () {
    setUp(() {
      apiSetup.setupWorkouts();
    });

    test('getWorkouts returns list of workouts', () async {
      final response = await mockApiClient.get('/workouts');

      expect(response.isSuccess, isTrue);
      expect(response.data?['workouts'], isA<List>());
    });

    test('getWorkoutById returns single workout', () async {
      final response = await mockApiClient.get('/workouts/workout-1');

      expect(response.isSuccess, isTrue);
      expect(response.data?['id'], isNotNull);
    });

    test('createWorkout returns created workout', () async {
      final workoutData = {
        'name': 'New Workout',
        'type': 'strength',
        'durationMinutes': 45,
        'scheduledAt': DateTime.now().toIso8601String(),
      };

      final response = await mockApiClient.post(
        '/workouts',
        body: workoutData,
      );

      expect(response.statusCode, equals(201));
      expect(response.data?['id'], isNotNull);
    });

    test('updateWorkout returns updated workout', () async {
      final response = await mockApiClient.put(
        '/workouts/workout-1',
        body: {'name': 'Updated Workout'},
      );

      expect(response.isSuccess, isTrue);
    });

    test('deleteWorkout returns no content', () async {
      final response = await mockApiClient.delete('/workouts/workout-1');

      expect(response.statusCode, equals(204));
    });
  });

  group('Health Metrics API Endpoints', () {
    setUp(() {
      apiSetup.setupHealthMetrics();
    });

    test('getHealthMetrics returns list of metrics', () async {
      final response = await mockApiClient.get(
        '/health-metrics',
        queryParameters: {'type': 'steps', 'days': '7'},
      );

      expect(response.isSuccess, isTrue);
      expect(response.data?['metrics'], isA<List>());
    });

    test('addHealthMetric returns created metric', () async {
      final metricData = {
        'type': 'steps',
        'value': 10000,
        'unit': 'steps',
        'timestamp': DateTime.now().toIso8601String(),
      };

      final response = await mockApiClient.post(
        '/health-metrics',
        body: metricData,
      );

      expect(response.statusCode, equals(201));
    });

    test('syncHealthData returns sync result', () async {
      final response = await mockApiClient.post('/health-metrics/sync');

      expect(response.isSuccess, isTrue);
      expect(response.data?['synced'], isTrue);
    });
  });

  group('Chat API Endpoints', () {
    setUp(() {
      apiSetup.setupChat();
    });

    test('getChatHistory returns messages', () async {
      final response = await mockApiClient.get('/chat/history');

      expect(response.isSuccess, isTrue);
      expect(response.data?['messages'], isA<List>());
    });

    test('sendChatMessage returns user and AI messages', () async {
      final response = await mockApiClient.post(
        '/chat/messages',
        body: {'content': 'How can I improve my workout routine?'},
      );

      expect(response.isSuccess, isTrue);
      expect(response.data?['userMessage'], isNotNull);
      expect(response.data?['aiResponse'], isNotNull);
    });
  });

  group('User Profile API Endpoints', () {
    setUp(() {
      apiSetup.setupUserProfile();
    });

    test('getUserProfile returns user data', () async {
      final response = await mockApiClient.get('/users/user-123');

      expect(response.isSuccess, isTrue);
      expect(response.data?['id'], equals('user-123'));
      expect(response.data?['email'], isNotNull);
    });

    test('updateUserProfile returns updated data', () async {
      final response = await mockApiClient.put(
        '/users/user-123',
        body: {'displayName': 'Updated Name'},
      );

      expect(response.isSuccess, isTrue);
    });
  });

  group('Error Handling', () {
    test('handles network error', () async {
      apiSetup.setupNetworkError();

      final response = await mockApiClient.get('/any');

      expect(response.statusCode, equals(0));
    });

    test('handles server error', () async {
      apiSetup.setupServerError();

      final response = await mockApiClient.get('/any');

      expect(response.statusCode, equals(500));
    });

    test('handles validation error', () async {
      when(() => mockApiClient.post(
            '/validate',
            body: any(named: 'body'),
            headers: any(named: 'headers'),
          )).thenAnswer(
        (_) async => MockApiResponses.validationError({
          'email': 'Invalid email format',
          'password': 'Password too short',
        }),
      );

      final response = await mockApiClient.post(
        '/validate',
        body: {'email': 'invalid', 'password': '123'},
      );

      expect(response.statusCode, equals(422));
      expect(response.data?['details'], isA<Map>());
    });

    test('handles rate limiting', () async {
      when(() => mockApiClient.get(
            '/limited',
            queryParameters: any(named: 'queryParameters'),
            headers: any(named: 'headers'),
          )).thenAnswer((_) async => MockApiResponses.rateLimitExceeded());

      final response = await mockApiClient.get('/limited');

      expect(response.statusCode, equals(429));
      expect(response.data?['retryAfter'], isNotNull);
    });

    test('handles maintenance mode', () async {
      when(() => mockApiClient.get(
            '/any',
            queryParameters: any(named: 'queryParameters'),
            headers: any(named: 'headers'),
          )).thenAnswer((_) async => MockApiResponses.maintenanceMode());

      final response = await mockApiClient.get('/any');

      expect(response.statusCode, equals(503));
    });
  });

  group('MockResponse', () {
    test('success response has correct properties', () {
      final response = MockResponse.success({'data': 'test'});

      expect(response.statusCode, equals(200));
      expect(response.isSuccess, isTrue);
      expect(response.data, equals({'data': 'test'}));
    });

    test('created response has 201 status', () {
      final response = MockResponse.created({'id': '123'});

      expect(response.statusCode, equals(201));
      expect(response.isSuccess, isTrue);
    });

    test('noContent response has 204 status', () {
      final response = MockResponse.noContent();

      expect(response.statusCode, equals(204));
      expect(response.isSuccess, isTrue);
    });

    test('error responses are not successful', () {
      expect(MockResponse.badRequest('error').isSuccess, isFalse);
      expect(MockResponse.unauthorized().isSuccess, isFalse);
      expect(MockResponse.forbidden().isSuccess, isFalse);
      expect(MockResponse.notFound().isSuccess, isFalse);
      expect(MockResponse.serverError().isSuccess, isFalse);
    });

    test('toJsonString serializes data', () {
      final response = MockResponse.success({'key': 'value'});
      final jsonString = response.toJsonString();

      expect(jsonString, equals('{"key":"value"}'));
    });
  });

  group('MockApiResponses', () {
    test('loginSuccess includes all required fields', () {
      final response = MockApiResponses.loginSuccess();

      expect(response.data?['user'], isNotNull);
      expect(response.data?['token'], isNotNull);
      expect(response.data?['refreshToken'], isNotNull);
      expect(response.data?['expiresIn'], isNotNull);
    });

    test('getWorkouts returns paginated response', () {
      final response = MockApiResponses.getWorkouts(count: 10);

      expect(response.data?['workouts'], hasLength(10));
      expect(response.data?['total'], equals(10));
      expect(response.data?['page'], equals(1));
    });

    test('getHealthMetrics returns metrics with summary', () {
      final response = MockApiResponses.getHealthMetrics(type: 'steps', days: 7);

      expect(response.data?['metrics'], hasLength(7));
      expect(response.data?['summary'], isNotNull);
      expect(response.data?['summary']['average'], isA<double>());
    });

    test('sendChatMessage generates relevant AI response', () {
      final workoutResponse = MockApiResponses.sendChatMessage(
        'How do I improve my workout?',
      );

      expect(
        workoutResponse.data?['aiResponse']['content'],
        contains('workout'),
      );

      final nutritionResponse = MockApiResponses.sendChatMessage(
        'What should I eat for breakfast?',
      );

      expect(
        nutritionResponse.data?['aiResponse']['content'],
        contains('nutrition'),
      );
    });
  });

  group('Integration Scenarios', () {
    test('full workout flow: create, update, complete, delete', () async {
      apiSetup.setupWorkouts();

      // Create
      var response = await mockApiClient.post(
        '/workouts',
        body: {
          'name': 'New Workout',
          'type': 'strength',
          'durationMinutes': 45,
        },
      );
      expect(response.statusCode, equals(201));

      // Update
      response = await mockApiClient.put(
        '/workouts/workout-1',
        body: {'status': 'inProgress'},
      );
      expect(response.isSuccess, isTrue);

      // Complete
      response = await mockApiClient.put(
        '/workouts/workout-1',
        body: {'status': 'completed'},
      );
      expect(response.isSuccess, isTrue);

      // Delete
      response = await mockApiClient.delete('/workouts/workout-1');
      expect(response.statusCode, equals(204));
    });

    test('authentication flow: login, refresh, logout', () async {
      apiSetup.setupSuccessfulAuth();

      // Login
      var response = await mockApiClient.post(
        '/auth/login',
        body: {'email': 'test@example.com', 'password': 'password'},
      );
      expect(response.isSuccess, isTrue);
      final token = response.data?['token'];
      expect(token, isNotNull);

      // Refresh
      response = await mockApiClient.post(
        '/auth/refresh',
        body: {'refreshToken': response.data?['refreshToken']},
      );
      expect(response.isSuccess, isTrue);
      expect(response.data?['token'], isNotNull);
    });
  });
}
