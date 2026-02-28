import '../models/workout.dart';

abstract class WorkoutRepository {
  Future<List<Workout>> getWorkouts({DateTime? from, DateTime? to});
  Future<Workout> getWorkoutById(String id);
  Future<Workout> createWorkout(Workout workout);
  Future<Workout> updateWorkout(Workout workout);
  Future<void> deleteWorkout(String id);
  Future<Workout> startWorkout(String id);
  Future<Workout> completeWorkout(String id, {int? difficultyRating, String? notes});
}
