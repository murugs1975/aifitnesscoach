import 'package:flutter_test/flutter_test.dart';

import '../../helpers/mock_providers.dart';

void main() {
  group('Workout', () {
    group('constructor', () {
      test('creates workout with required fields', () {
        final scheduledAt = DateTime(2024, 1, 15, 9, 0);
        final workout = Workout(
          id: 'workout-123',
          name: 'Morning Workout',
          type: WorkoutType.strength,
          durationMinutes: 45,
          scheduledAt: scheduledAt,
        );

        expect(workout.id, equals('workout-123'));
        expect(workout.name, equals('Morning Workout'));
        expect(workout.type, equals(WorkoutType.strength));
        expect(workout.durationMinutes, equals(45));
        expect(workout.scheduledAt, equals(scheduledAt));
        expect(workout.caloriesBurned, isNull);
        expect(workout.completedAt, isNull);
        expect(workout.exercises, isEmpty);
        expect(workout.status, equals(WorkoutStatus.scheduled));
        expect(workout.notes, isNull);
      });

      test('creates workout with all fields', () {
        final scheduledAt = DateTime(2024, 1, 15, 9, 0);
        final completedAt = DateTime(2024, 1, 15, 10, 0);
        final exercises = [
          const Exercise(id: 'ex-1', name: 'Squats', sets: 3, reps: 12),
        ];

        final workout = Workout(
          id: 'workout-full',
          name: 'Full Workout',
          type: WorkoutType.hiit,
          durationMinutes: 60,
          caloriesBurned: 500,
          scheduledAt: scheduledAt,
          completedAt: completedAt,
          exercises: exercises,
          status: WorkoutStatus.completed,
          notes: 'Great session!',
        );

        expect(workout.caloriesBurned, equals(500));
        expect(workout.completedAt, equals(completedAt));
        expect(workout.exercises.length, equals(1));
        expect(workout.status, equals(WorkoutStatus.completed));
        expect(workout.notes, equals('Great session!'));
      });
    });

    group('computed properties', () {
      test('isCompleted returns true when status is completed', () {
        final workout = MockDataFactory.createWorkout(
          status: WorkoutStatus.completed,
        );

        expect(workout.isCompleted, isTrue);
        expect(workout.isInProgress, isFalse);
      });

      test('isInProgress returns true when status is inProgress', () {
        final workout = MockDataFactory.createWorkout(
          status: WorkoutStatus.inProgress,
        );

        expect(workout.isInProgress, isTrue);
        expect(workout.isCompleted, isFalse);
      });

      test('scheduled workout is neither completed nor in progress', () {
        final workout = MockDataFactory.createWorkout(
          status: WorkoutStatus.scheduled,
        );

        expect(workout.isCompleted, isFalse);
        expect(workout.isInProgress, isFalse);
      });
    });

    group('WorkoutType', () {
      test('contains all expected workout types', () {
        expect(WorkoutType.values, contains(WorkoutType.strength));
        expect(WorkoutType.values, contains(WorkoutType.cardio));
        expect(WorkoutType.values, contains(WorkoutType.hiit));
        expect(WorkoutType.values, contains(WorkoutType.yoga));
        expect(WorkoutType.values, contains(WorkoutType.pilates));
        expect(WorkoutType.values, contains(WorkoutType.cycling));
        expect(WorkoutType.values, contains(WorkoutType.running));
        expect(WorkoutType.values, contains(WorkoutType.swimming));
        expect(WorkoutType.values, contains(WorkoutType.stretching));
        expect(WorkoutType.values, contains(WorkoutType.custom));
      });
    });

    group('WorkoutStatus', () {
      test('contains all expected statuses', () {
        expect(WorkoutStatus.values, contains(WorkoutStatus.scheduled));
        expect(WorkoutStatus.values, contains(WorkoutStatus.inProgress));
        expect(WorkoutStatus.values, contains(WorkoutStatus.completed));
        expect(WorkoutStatus.values, contains(WorkoutStatus.skipped));
        expect(WorkoutStatus.values, contains(WorkoutStatus.cancelled));
      });
    });

    group('fromJson', () {
      test('parses valid JSON with all fields', () {
        final json = {
          'id': 'workout-json',
          'name': 'JSON Workout',
          'type': 'cardio',
          'durationMinutes': 30,
          'caloriesBurned': 250,
          'scheduledAt': '2024-01-15T09:00:00.000Z',
          'completedAt': '2024-01-15T09:35:00.000Z',
          'exercises': [
            {
              'id': 'ex-1',
              'name': 'Running',
              'durationSeconds': 1800,
            },
          ],
          'status': 'completed',
          'notes': 'Good pace!',
        };

        final workout = Workout.fromJson(json);

        expect(workout.id, equals('workout-json'));
        expect(workout.name, equals('JSON Workout'));
        expect(workout.type, equals(WorkoutType.cardio));
        expect(workout.durationMinutes, equals(30));
        expect(workout.caloriesBurned, equals(250));
        expect(workout.exercises.length, equals(1));
        expect(workout.status, equals(WorkoutStatus.completed));
        expect(workout.notes, equals('Good pace!'));
      });

      test('parses JSON with minimal fields', () {
        final json = {
          'id': 'workout-min',
          'name': 'Minimal Workout',
          'type': 'strength',
          'durationMinutes': 20,
          'scheduledAt': '2024-01-15T10:00:00.000Z',
        };

        final workout = Workout.fromJson(json);

        expect(workout.id, equals('workout-min'));
        expect(workout.caloriesBurned, isNull);
        expect(workout.completedAt, isNull);
        expect(workout.exercises, isEmpty);
        expect(workout.status, equals(WorkoutStatus.scheduled));
        expect(workout.notes, isNull);
      });

      test('defaults to strength for unknown type', () {
        final json = {
          'id': 'workout-unknown',
          'name': 'Unknown Type',
          'type': 'unknown_workout_type',
          'durationMinutes': 30,
          'scheduledAt': '2024-01-15T10:00:00.000Z',
        };

        final workout = Workout.fromJson(json);
        expect(workout.type, equals(WorkoutType.strength));
      });

      test('defaults to scheduled for unknown status', () {
        final json = {
          'id': 'workout-status',
          'name': 'Unknown Status',
          'type': 'cardio',
          'durationMinutes': 30,
          'scheduledAt': '2024-01-15T10:00:00.000Z',
          'status': 'unknown_status',
        };

        final workout = Workout.fromJson(json);
        expect(workout.status, equals(WorkoutStatus.scheduled));
      });

      test('parses all workout types correctly', () {
        final types = {
          'strength': WorkoutType.strength,
          'cardio': WorkoutType.cardio,
          'hiit': WorkoutType.hiit,
          'yoga': WorkoutType.yoga,
          'pilates': WorkoutType.pilates,
          'cycling': WorkoutType.cycling,
          'running': WorkoutType.running,
          'swimming': WorkoutType.swimming,
          'stretching': WorkoutType.stretching,
          'custom': WorkoutType.custom,
        };

        for (final entry in types.entries) {
          final json = {
            'id': 'workout-${entry.key}',
            'name': 'Test',
            'type': entry.key,
            'durationMinutes': 30,
            'scheduledAt': '2024-01-15T10:00:00.000Z',
          };

          final workout = Workout.fromJson(json);
          expect(
            workout.type,
            equals(entry.value),
            reason: 'Failed for type: ${entry.key}',
          );
        }
      });
    });

    group('toJson', () {
      test('serializes all fields correctly', () {
        final workout = MockDataFactory.createWorkout(
          id: 'workout-serialize',
          name: 'Serialize Test',
          type: WorkoutType.yoga,
          durationMinutes: 60,
          caloriesBurned: 200,
          status: WorkoutStatus.completed,
          notes: 'Relaxing session',
        );

        final json = workout.toJson();

        expect(json['id'], equals('workout-serialize'));
        expect(json['name'], equals('Serialize Test'));
        expect(json['type'], equals('yoga'));
        expect(json['durationMinutes'], equals(60));
        expect(json['caloriesBurned'], equals(200));
        expect(json['status'], equals('completed'));
        expect(json['notes'], equals('Relaxing session'));
        expect(json['scheduledAt'], isA<String>());
        expect(json['exercises'], isA<List>());
      });

      test('serializes exercises correctly', () {
        final exercises = MockDataFactory.createExercises(count: 3);
        final workout = MockDataFactory.createWorkout(exercises: exercises);

        final json = workout.toJson();
        final exercisesJson = json['exercises'] as List;

        expect(exercisesJson.length, equals(3));
        expect(exercisesJson[0]['name'], isA<String>());
      });
    });

    group('roundtrip serialization', () {
      test('preserves all data through serialization cycle', () {
        final original = MockDataFactory.createWorkout(
          id: 'roundtrip',
          name: 'Roundtrip Workout',
          type: WorkoutType.swimming,
          durationMinutes: 45,
          caloriesBurned: 400,
          status: WorkoutStatus.inProgress,
          notes: 'In the pool',
        );

        final json = original.toJson();
        final restored = Workout.fromJson(json);

        expect(restored.id, equals(original.id));
        expect(restored.name, equals(original.name));
        expect(restored.type, equals(original.type));
        expect(restored.durationMinutes, equals(original.durationMinutes));
        expect(restored.caloriesBurned, equals(original.caloriesBurned));
        expect(restored.status, equals(original.status));
        expect(restored.notes, equals(original.notes));
      });

      test('preserves exercises through serialization', () {
        final exercises = MockDataFactory.createExercises(count: 5);
        final original = MockDataFactory.createWorkout(exercises: exercises);

        final json = original.toJson();
        final restored = Workout.fromJson(json);

        expect(restored.exercises.length, equals(5));
        for (var i = 0; i < exercises.length; i++) {
          expect(restored.exercises[i].name, equals(exercises[i].name));
        }
      });
    });

    group('copyWith', () {
      test('creates copy with updated fields', () {
        final original = MockDataFactory.createWorkout();
        final updated = original.copyWith(
          name: 'Updated Name',
          durationMinutes: 90,
          status: WorkoutStatus.completed,
        );

        expect(updated.name, equals('Updated Name'));
        expect(updated.durationMinutes, equals(90));
        expect(updated.status, equals(WorkoutStatus.completed));
        expect(updated.id, equals(original.id));
        expect(updated.type, equals(original.type));
      });

      test('preserves original values when not specified', () {
        final original = MockDataFactory.createWorkout(
          name: 'Original',
          notes: 'Original notes',
        );
        final updated = original.copyWith(name: 'New Name');

        expect(updated.notes, equals('Original notes'));
      });

      test('can update completedAt', () {
        final original = MockDataFactory.createWorkout();
        final completedAt = DateTime.now();
        final updated = original.copyWith(
          completedAt: completedAt,
          status: WorkoutStatus.completed,
        );

        expect(updated.completedAt, equals(completedAt));
        expect(updated.status, equals(WorkoutStatus.completed));
      });
    });

    group('equality', () {
      test('workouts with same id are equal', () {
        final workout1 = MockDataFactory.createWorkout(id: 'same-id');
        final workout2 = MockDataFactory.createWorkout(
          id: 'same-id',
          name: 'Different Name',
        );

        expect(workout1, equals(workout2));
        expect(workout1.hashCode, equals(workout2.hashCode));
      });

      test('workouts with different ids are not equal', () {
        final workout1 = MockDataFactory.createWorkout(id: 'id-1');
        final workout2 = MockDataFactory.createWorkout(id: 'id-2');

        expect(workout1, isNot(equals(workout2)));
      });
    });
  });

  group('Exercise', () {
    group('constructor', () {
      test('creates exercise with required fields', () {
        const exercise = Exercise(
          id: 'ex-123',
          name: 'Push-ups',
        );

        expect(exercise.id, equals('ex-123'));
        expect(exercise.name, equals('Push-ups'));
        expect(exercise.sets, isNull);
        expect(exercise.reps, isNull);
        expect(exercise.durationSeconds, isNull);
        expect(exercise.weight, isNull);
        expect(exercise.instructions, isNull);
        expect(exercise.videoUrl, isNull);
      });

      test('creates exercise with all fields', () {
        const exercise = Exercise(
          id: 'ex-full',
          name: 'Bench Press',
          sets: 4,
          reps: 10,
          durationSeconds: null,
          weight: 60.0,
          instructions: 'Keep elbows at 45 degrees',
          videoUrl: 'https://example.com/video.mp4',
        );

        expect(exercise.sets, equals(4));
        expect(exercise.reps, equals(10));
        expect(exercise.weight, equals(60.0));
        expect(exercise.instructions, equals('Keep elbows at 45 degrees'));
        expect(exercise.videoUrl, equals('https://example.com/video.mp4'));
      });
    });

    group('fromJson', () {
      test('parses valid JSON', () {
        final json = {
          'id': 'ex-json',
          'name': 'Deadlift',
          'sets': 3,
          'reps': 8,
          'weight': 100.0,
          'instructions': 'Lift with your legs',
        };

        final exercise = Exercise.fromJson(json);

        expect(exercise.id, equals('ex-json'));
        expect(exercise.name, equals('Deadlift'));
        expect(exercise.sets, equals(3));
        expect(exercise.reps, equals(8));
        expect(exercise.weight, equals(100.0));
        expect(exercise.instructions, equals('Lift with your legs'));
      });

      test('handles integer weight as double', () {
        final json = {
          'id': 'ex-int-weight',
          'name': 'Squat',
          'weight': 80, // integer
        };

        final exercise = Exercise.fromJson(json);
        expect(exercise.weight, equals(80.0));
        expect(exercise.weight, isA<double>());
      });

      test('handles null optional fields', () {
        final json = {
          'id': 'ex-nulls',
          'name': 'Plank',
          'durationSeconds': 60,
          'sets': null,
          'reps': null,
          'weight': null,
        };

        final exercise = Exercise.fromJson(json);
        expect(exercise.sets, isNull);
        expect(exercise.reps, isNull);
        expect(exercise.weight, isNull);
        expect(exercise.durationSeconds, equals(60));
      });
    });

    group('toJson', () {
      test('serializes all fields', () {
        const exercise = Exercise(
          id: 'ex-serialize',
          name: 'Lunges',
          sets: 3,
          reps: 12,
          weight: 20.0,
          instructions: 'Step forward',
        );

        final json = exercise.toJson();

        expect(json['id'], equals('ex-serialize'));
        expect(json['name'], equals('Lunges'));
        expect(json['sets'], equals(3));
        expect(json['reps'], equals(12));
        expect(json['weight'], equals(20.0));
        expect(json['instructions'], equals('Step forward'));
      });
    });

    group('roundtrip', () {
      test('preserves data through serialization', () {
        const original = Exercise(
          id: 'ex-roundtrip',
          name: 'Pull-ups',
          sets: 4,
          reps: 8,
          instructions: 'Full range of motion',
        );

        final json = original.toJson();
        final restored = Exercise.fromJson(json);

        expect(restored.id, equals(original.id));
        expect(restored.name, equals(original.name));
        expect(restored.sets, equals(original.sets));
        expect(restored.reps, equals(original.reps));
        expect(restored.instructions, equals(original.instructions));
      });
    });
  });

  group('MockDataFactory.createWorkout', () {
    test('creates workout with default values', () {
      final workout = MockDataFactory.createWorkout();

      expect(workout.id, equals('workout-123'));
      expect(workout.name, equals('Morning Strength Training'));
      expect(workout.type, equals(WorkoutType.strength));
      expect(workout.durationMinutes, equals(45));
      expect(workout.exercises, isNotEmpty);
    });

    test('creates workout with custom values', () {
      final workout = MockDataFactory.createWorkout(
        id: 'custom-workout',
        name: 'Evening Run',
        type: WorkoutType.running,
        durationMinutes: 30,
      );

      expect(workout.id, equals('custom-workout'));
      expect(workout.name, equals('Evening Run'));
      expect(workout.type, equals(WorkoutType.running));
      expect(workout.durationMinutes, equals(30));
    });
  });

  group('MockDataFactory.createExercises', () {
    test('creates correct number of exercises', () {
      final exercises = MockDataFactory.createExercises(count: 3);
      expect(exercises.length, equals(3));
    });

    test('creates exercises with unique ids', () {
      final exercises = MockDataFactory.createExercises(count: 5);
      final ids = exercises.map((e) => e.id).toSet();
      expect(ids.length, equals(5));
    });

    test('creates exercises with realistic data', () {
      final exercises = MockDataFactory.createExercises(count: 3);

      for (final exercise in exercises) {
        expect(exercise.name, isNotEmpty);
        expect(exercise.instructions, isNotNull);
      }
    });
  });
}
