import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:ai_fitness_coach/shared/models/workout.dart';
import 'package:ai_fitness_coach/shared/models/exercise.dart';
import 'package:ai_fitness_coach/shared/providers/repository_providers.dart';

class AddWorkoutState {
  final String name;
  final WorkoutType type;
  final DateTime scheduledAt;
  final int durationMinutes;
  final List<Exercise> exercises;
  final String? notes;
  final bool isLoading;
  final String? error;

  AddWorkoutState({
    this.name = '',
    this.type = WorkoutType.strength,
    DateTime? scheduledAt,
    this.durationMinutes = 30,
    List<Exercise>? exercises,
    this.notes,
    this.isLoading = false,
    this.error,
  })  : scheduledAt = scheduledAt ?? DateTime.now(),
        exercises = exercises ?? [];

  AddWorkoutState copyWith({
    String? name,
    WorkoutType? type,
    DateTime? scheduledAt,
    int? durationMinutes,
    List<Exercise>? exercises,
    String? notes,
    bool? isLoading,
    String? error,
  }) {
    return AddWorkoutState(
      name: name ?? this.name,
      type: type ?? this.type,
      scheduledAt: scheduledAt ?? this.scheduledAt,
      durationMinutes: durationMinutes ?? this.durationMinutes,
      exercises: exercises ?? this.exercises,
      notes: notes ?? this.notes,
      isLoading: isLoading ?? this.isLoading,
      error: error ?? this.error,
    );
  }
}

final addWorkoutControllerProvider =
    StateNotifierProvider<AddWorkoutController, AddWorkoutState>(
  (ref) => AddWorkoutController(ref),
);

class AddWorkoutController extends StateNotifier<AddWorkoutState> {
  final Ref _ref;

  AddWorkoutController(this._ref) : super(AddWorkoutState());

  void updateName(String name) {
    state = state.copyWith(name: name);
  }

  void updateType(WorkoutType type) {
    state = state.copyWith(type: type);
  }

  void updateDate(DateTime date) {
    state = state.copyWith(scheduledAt: date);
  }

  void updateDuration(int minutes) {
    state = state.copyWith(durationMinutes: minutes);
  }

  void addExercise(Exercise exercise) {
    final exercises = List<Exercise>.from(state.exercises)..add(exercise);
    state = state.copyWith(exercises: exercises);
  }

  void removeExercise(int index) {
    final exercises = List<Exercise>.from(state.exercises)..removeAt(index);
    state = state.copyWith(exercises: exercises);
  }

  void updateNotes(String? notes) {
    state = state.copyWith(notes: notes);
  }

  Future<Workout> saveWorkout() async {
    state = state.copyWith(isLoading: true, error: null);

    try {
      final repository = _ref.read(workoutRepositoryProvider);
      final workout = Workout(
        id: DateTime.now().millisecondsSinceEpoch.toString(),
        name: state.name,
        type: state.type,
        scheduledAt: state.scheduledAt,
        durationMinutes: state.durationMinutes,
        exercises: state.exercises,
        status: WorkoutStatus.completed,
        notes: state.notes,
      );

      final createdWorkout = await repository.createWorkout(workout);
      state = state.copyWith(isLoading: false);
      return createdWorkout;
    } catch (e) {
      state = state.copyWith(
        isLoading: false,
        error: e.toString(),
      );
      rethrow;
    }
  }
}
