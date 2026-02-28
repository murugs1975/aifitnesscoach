import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:ai_fitness_coach/shared/providers/repository_providers.dart';
import 'package:ai_fitness_coach/shared/models/workout.dart';

final allWorkoutsProvider = FutureProvider<List<Workout>>((ref) async {
  final repository = ref.watch(workoutRepositoryProvider);
  return repository.getWorkouts();
});

final upcomingWorkoutsProvider = FutureProvider<List<Workout>>((ref) async {
  final repository = ref.watch(workoutRepositoryProvider);
  final now = DateTime.now();
  final endDate = now.add(const Duration(days: 30));
  final workouts = await repository.getWorkouts(from: now, to: endDate);
  return workouts
      .where((workout) => workout.status == WorkoutStatus.scheduled)
      .toList();
});

final completedWorkoutsProvider = FutureProvider<List<Workout>>((ref) async {
  final repository = ref.watch(workoutRepositoryProvider);
  final workouts = await repository.getWorkouts();
  return workouts
      .where((workout) => workout.status == WorkoutStatus.completed)
      .toList();
});

final workoutByIdProvider =
    FutureProvider.family<Workout, String>((ref, workoutId) async {
  final repository = ref.watch(workoutRepositoryProvider);
  return repository.getWorkoutById(workoutId);
});
