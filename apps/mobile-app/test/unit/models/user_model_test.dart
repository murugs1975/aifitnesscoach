import 'package:flutter_test/flutter_test.dart';

import '../../helpers/mock_providers.dart';

void main() {
  group('UserProfile', () {
    group('constructor', () {
      test('creates user profile with required fields', () {
        final now = DateTime.now();
        final user = UserProfile(
          id: 'user-123',
          email: 'test@example.com',
          createdAt: now,
          updatedAt: now,
        );

        expect(user.id, equals('user-123'));
        expect(user.email, equals('test@example.com'));
        expect(user.displayName, isNull);
        expect(user.photoUrl, isNull);
        expect(user.createdAt, equals(now));
        expect(user.updatedAt, equals(now));
        expect(user.goals, isNull);
        expect(user.preferences, isNull);
      });

      test('creates user profile with all fields', () {
        final now = DateTime.now();
        final goals = const UserGoals(
          targetWeight: 70.0,
          weeklyWorkouts: 4,
          dailyCalories: 2000,
          dailySteps: 10000,
        );
        final preferences = const UserPreferences(
          darkMode: true,
          notifications: false,
          measurementUnit: 'imperial',
          language: 'es',
        );

        final user = UserProfile(
          id: 'user-456',
          email: 'john@example.com',
          displayName: 'John Doe',
          photoUrl: 'https://example.com/photo.jpg',
          createdAt: now,
          updatedAt: now,
          goals: goals,
          preferences: preferences,
        );

        expect(user.displayName, equals('John Doe'));
        expect(user.photoUrl, equals('https://example.com/photo.jpg'));
        expect(user.goals, equals(goals));
        expect(user.preferences, equals(preferences));
      });
    });

    group('copyWith', () {
      test('creates copy with updated fields', () {
        final original = MockDataFactory.createUserProfile();
        final updated = original.copyWith(
          displayName: 'New Name',
          email: 'new@example.com',
        );

        expect(updated.displayName, equals('New Name'));
        expect(updated.email, equals('new@example.com'));
        expect(updated.id, equals(original.id));
        expect(updated.createdAt, equals(original.createdAt));
      });

      test('preserves original values when not specified', () {
        final original = MockDataFactory.createUserProfile(
          displayName: 'Original Name',
          photoUrl: 'https://original.com/photo.jpg',
        );
        final updated = original.copyWith(displayName: 'Updated Name');

        expect(updated.photoUrl, equals('https://original.com/photo.jpg'));
        expect(updated.email, equals(original.email));
      });

      test('can update goals and preferences', () {
        final original = MockDataFactory.createUserProfile();
        final newGoals = const UserGoals(targetWeight: 80.0);
        final newPrefs = const UserPreferences(darkMode: true);

        final updated = original.copyWith(
          goals: newGoals,
          preferences: newPrefs,
        );

        expect(updated.goals?.targetWeight, equals(80.0));
        expect(updated.preferences?.darkMode, isTrue);
      });
    });

    group('fromJson', () {
      test('parses valid JSON with all fields', () {
        final json = {
          'id': 'user-789',
          'email': 'json@example.com',
          'displayName': 'JSON User',
          'photoUrl': 'https://json.com/photo.jpg',
          'createdAt': '2024-01-01T10:00:00.000Z',
          'updatedAt': '2024-01-15T12:30:00.000Z',
          'goals': {
            'targetWeight': 65.0,
            'weeklyWorkouts': 5,
            'dailyCalories': 1800,
            'dailySteps': 12000,
          },
          'preferences': {
            'darkMode': true,
            'notifications': true,
            'measurementUnit': 'metric',
            'language': 'en',
          },
        };

        final user = UserProfile.fromJson(json);

        expect(user.id, equals('user-789'));
        expect(user.email, equals('json@example.com'));
        expect(user.displayName, equals('JSON User'));
        expect(user.photoUrl, equals('https://json.com/photo.jpg'));
        expect(user.createdAt, equals(DateTime.parse('2024-01-01T10:00:00.000Z')));
        expect(user.goals?.targetWeight, equals(65.0));
        expect(user.preferences?.darkMode, isTrue);
      });

      test('parses JSON with minimal fields', () {
        final json = {
          'id': 'user-min',
          'email': 'minimal@example.com',
          'createdAt': '2024-01-01T00:00:00.000Z',
          'updatedAt': '2024-01-01T00:00:00.000Z',
        };

        final user = UserProfile.fromJson(json);

        expect(user.id, equals('user-min'));
        expect(user.email, equals('minimal@example.com'));
        expect(user.displayName, isNull);
        expect(user.photoUrl, isNull);
        expect(user.goals, isNull);
        expect(user.preferences, isNull);
      });

      test('handles null optional fields', () {
        final json = {
          'id': 'user-null',
          'email': 'null@example.com',
          'displayName': null,
          'photoUrl': null,
          'createdAt': '2024-01-01T00:00:00.000Z',
          'updatedAt': '2024-01-01T00:00:00.000Z',
          'goals': null,
          'preferences': null,
        };

        final user = UserProfile.fromJson(json);

        expect(user.displayName, isNull);
        expect(user.photoUrl, isNull);
        expect(user.goals, isNull);
        expect(user.preferences, isNull);
      });
    });

    group('toJson', () {
      test('serializes all fields correctly', () {
        final user = MockDataFactory.createUserProfile(
          id: 'user-serialize',
          email: 'serialize@example.com',
          displayName: 'Serialize User',
          photoUrl: 'https://serialize.com/photo.jpg',
        );

        final json = user.toJson();

        expect(json['id'], equals('user-serialize'));
        expect(json['email'], equals('serialize@example.com'));
        expect(json['displayName'], equals('Serialize User'));
        expect(json['photoUrl'], equals('https://serialize.com/photo.jpg'));
        expect(json['createdAt'], isA<String>());
        expect(json['updatedAt'], isA<String>());
        expect(json['goals'], isA<Map<String, dynamic>>());
        expect(json['preferences'], isA<Map<String, dynamic>>());
      });

      test('roundtrip serialization preserves data', () {
        final original = MockDataFactory.createUserProfile();
        final json = original.toJson();
        final restored = UserProfile.fromJson(json);

        expect(restored.id, equals(original.id));
        expect(restored.email, equals(original.email));
        expect(restored.displayName, equals(original.displayName));
        expect(restored.goals?.targetWeight, equals(original.goals?.targetWeight));
      });
    });

    group('equality', () {
      test('users with same id, email, and displayName are equal', () {
        final now = DateTime.now();
        final user1 = UserProfile(
          id: 'same-id',
          email: 'same@example.com',
          displayName: 'Same Name',
          createdAt: now,
          updatedAt: now,
        );
        final user2 = UserProfile(
          id: 'same-id',
          email: 'same@example.com',
          displayName: 'Same Name',
          createdAt: now.add(const Duration(days: 1)),
          updatedAt: now.add(const Duration(days: 1)),
        );

        expect(user1, equals(user2));
        expect(user1.hashCode, equals(user2.hashCode));
      });

      test('users with different ids are not equal', () {
        final now = DateTime.now();
        final user1 = UserProfile(
          id: 'id-1',
          email: 'same@example.com',
          createdAt: now,
          updatedAt: now,
        );
        final user2 = UserProfile(
          id: 'id-2',
          email: 'same@example.com',
          createdAt: now,
          updatedAt: now,
        );

        expect(user1, isNot(equals(user2)));
      });

      test('identical users are equal', () {
        final user = MockDataFactory.createUserProfile();
        expect(user, equals(user));
      });
    });
  });

  group('UserGoals', () {
    test('creates goals with all fields', () {
      const goals = UserGoals(
        targetWeight: 70.0,
        weeklyWorkouts: 4,
        dailyCalories: 2000,
        dailySteps: 10000,
      );

      expect(goals.targetWeight, equals(70.0));
      expect(goals.weeklyWorkouts, equals(4));
      expect(goals.dailyCalories, equals(2000));
      expect(goals.dailySteps, equals(10000));
    });

    test('creates goals with partial fields', () {
      const goals = UserGoals(
        targetWeight: 75.0,
      );

      expect(goals.targetWeight, equals(75.0));
      expect(goals.weeklyWorkouts, isNull);
      expect(goals.dailyCalories, isNull);
      expect(goals.dailySteps, isNull);
    });

    test('fromJson parses correctly', () {
      final json = {
        'targetWeight': 68.5,
        'weeklyWorkouts': 5,
        'dailyCalories': 2200,
        'dailySteps': 8000,
      };

      final goals = UserGoals.fromJson(json);

      expect(goals.targetWeight, equals(68.5));
      expect(goals.weeklyWorkouts, equals(5));
      expect(goals.dailyCalories, equals(2200));
      expect(goals.dailySteps, equals(8000));
    });

    test('toJson serializes correctly', () {
      const goals = UserGoals(
        targetWeight: 72.0,
        weeklyWorkouts: 3,
        dailyCalories: 1900,
        dailySteps: 9000,
      );

      final json = goals.toJson();

      expect(json['targetWeight'], equals(72.0));
      expect(json['weeklyWorkouts'], equals(3));
      expect(json['dailyCalories'], equals(1900));
      expect(json['dailySteps'], equals(9000));
    });
  });

  group('UserPreferences', () {
    test('creates preferences with default values', () {
      const prefs = UserPreferences();

      expect(prefs.darkMode, isFalse);
      expect(prefs.notifications, isTrue);
      expect(prefs.measurementUnit, equals('metric'));
      expect(prefs.language, equals('en'));
    });

    test('creates preferences with custom values', () {
      const prefs = UserPreferences(
        darkMode: true,
        notifications: false,
        measurementUnit: 'imperial',
        language: 'fr',
      );

      expect(prefs.darkMode, isTrue);
      expect(prefs.notifications, isFalse);
      expect(prefs.measurementUnit, equals('imperial'));
      expect(prefs.language, equals('fr'));
    });

    test('fromJson parses with defaults for missing fields', () {
      final json = <String, dynamic>{};
      final prefs = UserPreferences.fromJson(json);

      expect(prefs.darkMode, isFalse);
      expect(prefs.notifications, isTrue);
      expect(prefs.measurementUnit, equals('metric'));
      expect(prefs.language, equals('en'));
    });

    test('toJson roundtrip preserves values', () {
      const original = UserPreferences(
        darkMode: true,
        notifications: false,
        measurementUnit: 'imperial',
        language: 'de',
      );

      final json = original.toJson();
      final restored = UserPreferences.fromJson(json);

      expect(restored.darkMode, equals(original.darkMode));
      expect(restored.notifications, equals(original.notifications));
      expect(restored.measurementUnit, equals(original.measurementUnit));
      expect(restored.language, equals(original.language));
    });
  });

  group('MockDataFactory.createUserProfile', () {
    test('creates user profile with default values', () {
      final user = MockDataFactory.createUserProfile();

      expect(user.id, equals('test-user-123'));
      expect(user.email, equals('test@example.com'));
      expect(user.displayName, equals('Test User'));
      expect(user.goals, isNotNull);
      expect(user.preferences, isNotNull);
    });

    test('creates user profile with custom values', () {
      final user = MockDataFactory.createUserProfile(
        id: 'custom-id',
        email: 'custom@test.com',
        displayName: 'Custom User',
      );

      expect(user.id, equals('custom-id'));
      expect(user.email, equals('custom@test.com'));
      expect(user.displayName, equals('Custom User'));
    });
  });
}
