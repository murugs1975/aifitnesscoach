import 'package:ai_fitness_coach/shared/models/workout.dart';
import 'package:ai_fitness_coach/shared/models/exercise.dart';

class ActiveWorkoutState {
  final Workout workout;
  final int currentExerciseIndex;
  final Map<int, Set<int>> completedSets;
  final DateTime startTime;
  final bool isPaused;
  final int elapsedSeconds;
  final int restTimerSeconds;
  final bool isRestTimerActive;

  ActiveWorkoutState({
    required this.workout,
    this.currentExerciseIndex = 0,
    Map<int, Set<int>>? completedSets,
    required this.startTime,
    this.isPaused = false,
    this.elapsedSeconds = 0,
    this.restTimerSeconds = 0,
    this.isRestTimerActive = false,
  }) : completedSets = completedSets ?? {};

  Exercise get currentExercise => workout.exercises[currentExerciseIndex];

  bool get isLastExercise => currentExerciseIndex == workout.exercises.length - 1;

  int get totalExercises => workout.exercises.length;

  double get progress => (currentExerciseIndex + 1) / totalExercises;

  int get completedSetsForCurrentExercise =>
      completedSets[currentExerciseIndex]?.length ?? 0;

  ActiveWorkoutState copyWith({
    Workout? workout,
    int? currentExerciseIndex,
    Map<int, Set<int>>? completedSets,
    DateTime? startTime,
    bool? isPaused,
    int? elapsedSeconds,
    int? restTimerSeconds,
    bool? isRestTimerActive,
  }) {
    return ActiveWorkoutState(
      workout: workout ?? this.workout,
      currentExerciseIndex: currentExerciseIndex ?? this.currentExerciseIndex,
      completedSets: completedSets ?? this.completedSets,
      startTime: startTime ?? this.startTime,
      isPaused: isPaused ?? this.isPaused,
      elapsedSeconds: elapsedSeconds ?? this.elapsedSeconds,
      restTimerSeconds: restTimerSeconds ?? this.restTimerSeconds,
      isRestTimerActive: isRestTimerActive ?? this.isRestTimerActive,
    );
  }
}
