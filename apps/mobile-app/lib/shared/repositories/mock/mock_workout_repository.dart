import 'dart:async';
import '../../models/workout.dart';
import '../../models/exercise.dart';
import '../workout_repository.dart';

class MockWorkoutRepository implements WorkoutRepository {
  late Map<String, Workout> _workouts;

  MockWorkoutRepository() {
    _workouts = _generateWorkouts();
  }

  Map<String, Workout> _generateWorkouts() {
    final workouts = <String, Workout>{};
    final now = DateTime.now();

    // 5 completed workouts from past week
    workouts['workout-1'] = Workout(
      id: 'workout-1',
      name: 'Full Body Strength',
      type: WorkoutType.strength,
      scheduledAt: now.subtract(const Duration(days: 6)),
      status: WorkoutStatus.completed,
      completedAt: now.subtract(const Duration(days: 6, hours: -1)),
      durationMinutes: 45,
      caloriesBurned: 320,
      exercises: [
        Exercise(
          id: 'ex-1',
          name: 'Squats',
          sets: 4,
          reps: 10,
          weight: 80.0,
          instructions: 'Keep back straight, lower until thighs parallel to ground',
        ),
        Exercise(
          id: 'ex-2',
          name: 'Deadlifts',
          sets: 3,
          reps: 8,
          weight: 100.0,
          instructions: 'Hinge at hips, keep bar close to body',
        ),
        Exercise(
          id: 'ex-3',
          name: 'Bench Press',
          sets: 4,
          reps: 10,
          weight: 60.0,
          instructions: 'Lower bar to chest, press up explosively',
        ),
        Exercise(
          id: 'ex-4',
          name: 'Pull-ups',
          sets: 3,
          reps: 12,
          weight: null,
          instructions: 'Full extension at bottom, chin over bar at top',
        ),
        Exercise(
          id: 'ex-5',
          name: 'Plank',
          sets: 3,
          reps: null,
          weight: null,
          durationSeconds: 60,
          instructions: 'Keep core tight, body in straight line',
        ),
      ],
    );

    workouts['workout-2'] = Workout(
      id: 'workout-2',
      name: 'Morning Run',
      type: WorkoutType.running,
      scheduledAt: now.subtract(const Duration(days: 5)),
      status: WorkoutStatus.completed,
      completedAt: now.subtract(const Duration(days: 5, hours: -1)),
      durationMinutes: 30,
      caloriesBurned: 280,
      exercises: [
        Exercise(
          id: 'ex-6',
          name: '5K Run',
          sets: 1,
          reps: null,
          weight: null,
          durationSeconds: 1800,
          instructions: 'Steady pace, maintain consistent breathing',
        ),
      ],
    );

    workouts['workout-3'] = Workout(
      id: 'workout-3',
      name: 'HIIT Blast',
      type: WorkoutType.hiit,
      scheduledAt: now.subtract(const Duration(days: 4)),
      status: WorkoutStatus.completed,
      completedAt: now.subtract(const Duration(days: 4, hours: -1)),
      durationMinutes: 25,
      caloriesBurned: 350,
      exercises: [
        Exercise(
          id: 'ex-7',
          name: 'Burpees',
          sets: 4,
          reps: 15,
          weight: null,
          instructions: 'Full push-up at bottom, jump at top',
        ),
        Exercise(
          id: 'ex-8',
          name: 'Jump Squats',
          sets: 4,
          reps: 20,
          weight: null,
          instructions: 'Explosive jump, soft landing',
        ),
        Exercise(
          id: 'ex-9',
          name: 'Mountain Climbers',
          sets: 4,
          reps: 30,
          weight: null,
          instructions: 'Fast alternating knees to chest',
        ),
        Exercise(
          id: 'ex-10',
          name: 'High Knees',
          sets: 4,
          reps: 40,
          weight: null,
          instructions: 'Rapid knee lifts, stay on toes',
        ),
      ],
    );

    workouts['workout-4'] = Workout(
      id: 'workout-4',
      name: 'Yoga Flow',
      type: WorkoutType.yoga,
      scheduledAt: now.subtract(const Duration(days: 2)),
      status: WorkoutStatus.completed,
      completedAt: now.subtract(const Duration(days: 2, hours: -1)),
      durationMinutes: 40,
      caloriesBurned: 150,
      exercises: [
        Exercise(
          id: 'ex-11',
          name: 'Sun Salutation',
          sets: 5,
          reps: null,
          weight: null,
          instructions: 'Flow through sequence smoothly',
        ),
        Exercise(
          id: 'ex-12',
          name: 'Warrior Poses',
          sets: 3,
          reps: null,
          weight: null,
          durationSeconds: 90,
          instructions: 'Hold each warrior variation',
        ),
        Exercise(
          id: 'ex-13',
          name: 'Tree Pose',
          sets: 2,
          reps: null,
          weight: null,
          durationSeconds: 60,
          instructions: 'Balance on each leg',
        ),
        Exercise(
          id: 'ex-14',
          name: 'Downward Dog',
          sets: 4,
          reps: null,
          weight: null,
          durationSeconds: 45,
          instructions: 'Press heels down, lengthen spine',
        ),
      ],
    );

    workouts['workout-5'] = Workout(
      id: 'workout-5',
      name: 'Cycling Session',
      type: WorkoutType.cycling,
      scheduledAt: now.subtract(const Duration(days: 1)),
      status: WorkoutStatus.completed,
      completedAt: now.subtract(const Duration(days: 1, hours: -1)),
      durationMinutes: 50,
      caloriesBurned: 400,
      exercises: [
        Exercise(
          id: 'ex-15',
          name: 'Interval Cycling',
          sets: 1,
          reps: null,
          weight: null,
          durationSeconds: 3000,
          instructions: '2 min hard, 1 min recovery, repeat',
        ),
      ],
    );

    // Today's workout
    workouts['workout-6'] = Workout(
      id: 'workout-6',
      name: 'Upper Body Power',
      type: WorkoutType.strength,
      scheduledAt: now,
      status: WorkoutStatus.scheduled,
      durationMinutes: 50,
      exercises: [
        Exercise(
          id: 'ex-16',
          name: 'Bench Press',
          sets: 4,
          reps: 8,
          weight: 70.0,
          instructions: 'Lower bar to chest, press up explosively',
        ),
        Exercise(
          id: 'ex-17',
          name: 'Shoulder Press',
          sets: 3,
          reps: 10,
          weight: 25.0,
          instructions: 'Press dumbbells overhead, controlled descent',
        ),
        Exercise(
          id: 'ex-18',
          name: 'Barbell Rows',
          sets: 4,
          reps: 10,
          weight: 60.0,
          instructions: 'Pull bar to lower chest, squeeze shoulder blades',
        ),
        Exercise(
          id: 'ex-19',
          name: 'Bicep Curls',
          sets: 3,
          reps: 12,
          weight: 15.0,
          instructions: 'Keep elbows stationary, full range of motion',
        ),
        Exercise(
          id: 'ex-20',
          name: 'Tricep Dips',
          sets: 3,
          reps: 12,
          weight: null,
          instructions: 'Lower body until 90 degree elbow bend',
        ),
      ],
    );

    // 14 future scheduled workouts
    final workoutTemplates = [
      {'name': 'Leg Day', 'type': WorkoutType.strength, 'duration': 55},
      {'name': 'Cardio Blast', 'type': WorkoutType.running, 'duration': 35},
      {'name': 'Core Strength', 'type': WorkoutType.strength, 'duration': 30},
      {'name': 'Evening Yoga', 'type': WorkoutType.yoga, 'duration': 45},
      {'name': 'Chest & Arms', 'type': WorkoutType.strength, 'duration': 50},
      {'name': 'Spin Class', 'type': WorkoutType.cycling, 'duration': 45},
      {'name': 'HIIT Circuit', 'type': WorkoutType.hiit, 'duration': 30},
      {'name': 'Back & Shoulders', 'type': WorkoutType.strength, 'duration': 50},
      {'name': 'Long Run', 'type': WorkoutType.running, 'duration': 60},
      {'name': 'Recovery Yoga', 'type': WorkoutType.yoga, 'duration': 35},
      {'name': 'Full Body HIIT', 'type': WorkoutType.hiit, 'duration': 25},
      {'name': 'Lower Body Power', 'type': WorkoutType.strength, 'duration': 55},
      {'name': 'Tempo Run', 'type': WorkoutType.running, 'duration': 40},
      {'name': 'Mobility & Stretch', 'type': WorkoutType.yoga, 'duration': 30},
    ];

    for (int i = 0; i < 14; i++) {
      final template = workoutTemplates[i];
      final workoutId = 'workout-${7 + i}';
      final scheduledDate = now.add(Duration(days: i + 1));

      workouts[workoutId] = Workout(
        id: workoutId,
        name: template['name'] as String,
        type: template['type'] as WorkoutType,
        scheduledAt: scheduledDate,
        status: WorkoutStatus.scheduled,
        durationMinutes: template['duration'] as int,
        exercises: _generateExercisesForType(
          template['type'] as WorkoutType,
          workoutId,
        ),
      );
    }

    return workouts;
  }

  List<Exercise> _generateExercisesForType(WorkoutType type, String workoutId) {
    switch (type) {
      case WorkoutType.strength:
        return [
          Exercise(
            id: '$workoutId-ex-1',
            name: 'Compound Movement',
            sets: 4,
            reps: 8,
            weight: 80.0,
            instructions: 'Focus on form and controlled movement',
          ),
          Exercise(
            id: '$workoutId-ex-2',
            name: 'Accessory Exercise 1',
            sets: 3,
            reps: 10,
            weight: 40.0,
            instructions: 'Maintain steady tempo',
          ),
          Exercise(
            id: '$workoutId-ex-3',
            name: 'Accessory Exercise 2',
            sets: 3,
            reps: 12,
            weight: 30.0,
            instructions: 'Focus on muscle contraction',
          ),
          Exercise(
            id: '$workoutId-ex-4',
            name: 'Isolation Exercise',
            sets: 3,
            reps: 15,
            weight: 15.0,
            instructions: 'Control the weight throughout',
          ),
        ];
      case WorkoutType.running:
        return [
          Exercise(
            id: '$workoutId-ex-1',
            name: 'Running Workout',
            sets: 1,
            reps: null,
            weight: null,
            durationSeconds: 2100,
            instructions: 'Maintain consistent pace and breathing',
          ),
        ];
      case WorkoutType.cycling:
        return [
          Exercise(
            id: '$workoutId-ex-1',
            name: 'Cycling Session',
            sets: 1,
            reps: null,
            weight: null,
            durationSeconds: 2700,
            instructions: 'Keep cadence steady around 80-90 RPM',
          ),
        ];
      case WorkoutType.yoga:
        return [
          Exercise(
            id: '$workoutId-ex-1',
            name: 'Yoga Flow Sequence',
            sets: 3,
            reps: null,
            weight: null,
            instructions: 'Move with breath, hold poses mindfully',
          ),
          Exercise(
            id: '$workoutId-ex-2',
            name: 'Balance Poses',
            sets: 2,
            reps: null,
            weight: null,
            durationSeconds: 120,
            instructions: 'Focus on stability and alignment',
          ),
          Exercise(
            id: '$workoutId-ex-3',
            name: 'Stretching',
            sets: 1,
            reps: null,
            weight: null,
            durationSeconds: 300,
            instructions: 'Deep breathing, relax into stretches',
          ),
        ];
      case WorkoutType.hiit:
        return [
          Exercise(
            id: '$workoutId-ex-1',
            name: 'Jump Squats',
            sets: 4,
            reps: 20,
            weight: null,
            instructions: 'Explosive movement, soft landing',
          ),
          Exercise(
            id: '$workoutId-ex-2',
            name: 'Burpees',
            sets: 4,
            reps: 15,
            weight: null,
            instructions: 'Full range of motion, maintain pace',
          ),
          Exercise(
            id: '$workoutId-ex-3',
            name: 'Mountain Climbers',
            sets: 4,
            reps: 30,
            weight: null,
            instructions: 'Fast alternating legs',
          ),
          Exercise(
            id: '$workoutId-ex-4',
            name: 'Box Jumps',
            sets: 4,
            reps: 12,
            weight: null,
            instructions: 'Explosive jump, step down carefully',
          ),
        ];
      case WorkoutType.custom:
        return [
          Exercise(
            id: '$workoutId-ex-1',
            name: 'General Exercise',
            sets: 3,
            reps: 10,
            weight: null,
            instructions: 'Follow workout plan',
          ),
        ];
      default:
        return [
          Exercise(
            id: '$workoutId-ex-1',
            name: 'General Exercise',
            sets: 3,
            reps: 10,
            weight: null,
            instructions: 'Follow workout plan',
          ),
        ];
    }
  }

  @override
  Future<List<Workout>> getWorkouts({
    DateTime? from,
    DateTime? to,
  }) async {
    await Future.delayed(const Duration(milliseconds: 300));

    var filteredWorkouts = _workouts.values;

    if (from != null) {
      filteredWorkouts = filteredWorkouts.where(
        (w) => w.scheduledAt.isAfter(from) ||
               w.scheduledAt.isAtSameMomentAs(from),
      );
    }

    if (to != null) {
      filteredWorkouts = filteredWorkouts.where(
        (w) => w.scheduledAt.isBefore(to) ||
               w.scheduledAt.isAtSameMomentAs(to),
      );
    }

    final sortedWorkouts = filteredWorkouts.toList()
      ..sort((a, b) => a.scheduledAt.compareTo(b.scheduledAt));

    return sortedWorkouts;
  }

  @override
  Future<Workout> getWorkoutById(String id) async {
    await Future.delayed(const Duration(milliseconds: 200));

    final workout = _workouts[id];
    if (workout == null) {
      throw Exception('Workout not found with id: $id');
    }

    return workout;
  }

  @override
  Future<Workout> createWorkout(Workout workout) async {
    await Future.delayed(const Duration(milliseconds: 400));

    final id = 'workout-${DateTime.now().millisecondsSinceEpoch}';
    final newWorkout = workout.copyWith(
      id: id,
    );

    _workouts[id] = newWorkout;
    return newWorkout;
  }

  @override
  Future<Workout> updateWorkout(Workout workout) async {
    await Future.delayed(const Duration(milliseconds: 350));

    if (!_workouts.containsKey(workout.id)) {
      throw Exception('Workout not found with id: ${workout.id}');
    }

    _workouts[workout.id] = workout;
    return workout;
  }

  @override
  Future<void> deleteWorkout(String id) async {
    await Future.delayed(const Duration(milliseconds: 250));

    if (!_workouts.containsKey(id)) {
      throw Exception('Workout not found with id: $id');
    }

    _workouts.remove(id);
  }

  @override
  Future<Workout> startWorkout(String id) async {
    final workout = await getWorkoutById(id);
    final updatedWorkout = workout.copyWith(
      status: WorkoutStatus.inProgress,
    );

    _workouts[id] = updatedWorkout;
    return updatedWorkout;
  }

  @override
  Future<Workout> completeWorkout(String id, {int? difficultyRating, String? notes}) async {
    final workout = await getWorkoutById(id);

    // Calculate estimated calories burned based on duration and type
    int estimatedCalories = 200;
    switch (workout.type) {
      case WorkoutType.strength:
        estimatedCalories = (workout.durationMinutes * 6.5).round();
        break;
      case WorkoutType.running:
        estimatedCalories = (workout.durationMinutes * 10).round();
        break;
      case WorkoutType.cycling:
        estimatedCalories = (workout.durationMinutes * 8).round();
        break;
      case WorkoutType.yoga:
        estimatedCalories = (workout.durationMinutes * 3.5).round();
        break;
      case WorkoutType.hiit:
        estimatedCalories = (workout.durationMinutes * 12).round();
        break;
      case WorkoutType.custom:
        estimatedCalories = (workout.durationMinutes * 5).round();
        break;
      default:
        estimatedCalories = (workout.durationMinutes * 5).round();
        break;
    }

    final updatedWorkout = workout.copyWith(
      status: WorkoutStatus.completed,
      completedAt: DateTime.now(),
      caloriesBurned: estimatedCalories,
      difficultyRating: difficultyRating,
      notes: notes,
    );

    _workouts[id] = updatedWorkout;
    return updatedWorkout;
  }
}
