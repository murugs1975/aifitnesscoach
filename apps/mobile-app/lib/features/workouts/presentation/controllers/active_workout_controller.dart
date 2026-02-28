import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:ai_fitness_coach/shared/models/workout.dart';
import 'package:ai_fitness_coach/shared/providers/repository_providers.dart';
import '../../data/models/active_workout_state.dart';

final activeWorkoutControllerProvider = StateNotifierProvider.family<
    ActiveWorkoutController, ActiveWorkoutState?, String>(
  (ref, workoutId) => ActiveWorkoutController(ref, workoutId),
);

class ActiveWorkoutController extends StateNotifier<ActiveWorkoutState?> {
  final Ref _ref;
  final String _workoutId;

  ActiveWorkoutController(this._ref, this._workoutId) : super(null) {
    _loadWorkout();
  }

  Future<void> _loadWorkout() async {
    try {
      final repository = _ref.read(workoutRepositoryProvider);
      final workout = await repository.getWorkoutById(_workoutId);
      state = ActiveWorkoutState(
        workout: workout,
        startTime: DateTime.now(),
      );
    } catch (e) {
      // Handle error
      state = null;
    }
  }

  void nextExercise() {
    if (state == null || state!.isLastExercise) return;
    state = state!.copyWith(
      currentExerciseIndex: state!.currentExerciseIndex + 1,
    );
  }

  void previousExercise() {
    if (state == null || state!.currentExerciseIndex <= 0) return;
    state = state!.copyWith(
      currentExerciseIndex: state!.currentExerciseIndex - 1,
    );
  }

  void completeSet(int setIndex) {
    if (state == null) return;
    final currentIndex = state!.currentExerciseIndex;
    final completedSets = Map<int, Set<int>>.from(state!.completedSets);

    if (completedSets[currentIndex] == null) {
      completedSets[currentIndex] = {};
    }
    completedSets[currentIndex]!.add(setIndex);

    state = state!.copyWith(completedSets: completedSets);
  }

  void togglePause() {
    if (state == null) return;
    state = state!.copyWith(isPaused: !state!.isPaused);
  }

  void startRestTimer(int seconds) {
    if (state == null) return;
    state = state!.copyWith(
      restTimerSeconds: seconds,
      isRestTimerActive: true,
    );
  }

  Future<Workout> finishWorkout() async {
    if (state == null) {
      throw Exception('No active workout state');
    }
    final repository = _ref.read(workoutRepositoryProvider);
    final completedWorkout = await repository.completeWorkout(_workoutId);
    return completedWorkout;
  }
}
