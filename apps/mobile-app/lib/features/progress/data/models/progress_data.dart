import 'package:ai_fitness_coach/shared/models/health_metric.dart';
import 'package:ai_fitness_coach/shared/models/workout.dart';

/// Aggregate model holding all computed progress/analytics data.
class ProgressData {
  final int totalWorkouts;
  final int totalDuration; // in minutes
  final int totalCalories;
  final int currentStreak; // consecutive days with completed workouts
  final int longestStreak;
  final List<int> weeklyWorkoutCounts; // last 4 weeks
  final Map<WorkoutType, int> workoutsByType;
  final List<HealthMetric> weightHistory;
  final GoalProgress goalProgress;

  const ProgressData({
    required this.totalWorkouts,
    required this.totalDuration,
    required this.totalCalories,
    required this.currentStreak,
    required this.longestStreak,
    required this.weeklyWorkoutCounts,
    required this.workoutsByType,
    required this.weightHistory,
    required this.goalProgress,
  });

  /// Empty/default progress data for initial state.
  const ProgressData.empty()
      : totalWorkouts = 0,
        totalDuration = 0,
        totalCalories = 0,
        currentStreak = 0,
        longestStreak = 0,
        weeklyWorkoutCounts = const [0, 0, 0, 0],
        workoutsByType = const {},
        weightHistory = const [],
        goalProgress = const GoalProgress();

  double get totalHours => totalDuration / 60.0;

  double get averageDurationMinutes =>
      totalWorkouts > 0 ? totalDuration / totalWorkouts : 0.0;

  double get averageCaloriesPerWorkout =>
      totalWorkouts > 0 ? totalCalories / totalWorkouts : 0.0;
}

/// Tracks user goal progress for the current period.
class GoalProgress {
  final int weeklyWorkoutsTarget;
  final int weeklyWorkoutsActual;
  final int dailyStepsTarget;
  final int dailyStepsActual;
  final double? targetWeight;
  final double? currentWeight;

  const GoalProgress({
    this.weeklyWorkoutsTarget = 0,
    this.weeklyWorkoutsActual = 0,
    this.dailyStepsTarget = 0,
    this.dailyStepsActual = 0,
    this.targetWeight,
    this.currentWeight,
  });

  double get weeklyWorkoutsProgress => weeklyWorkoutsTarget > 0
      ? (weeklyWorkoutsActual / weeklyWorkoutsTarget).clamp(0.0, 1.0)
      : 0.0;

  double get dailyStepsProgress => dailyStepsTarget > 0
      ? (dailyStepsActual / dailyStepsTarget).clamp(0.0, 1.0)
      : 0.0;

  double? get weightProgress {
    if (targetWeight == null || currentWeight == null) return null;
    if (targetWeight == currentWeight) return 1.0;
    // For simplicity, measure closeness to target as a ratio.
    // This handles both weight loss and weight gain goals.
    final diff = (currentWeight! - targetWeight!).abs();
    final maxDiff = currentWeight! * 0.3; // assume max 30% change as baseline
    return (1.0 - (diff / maxDiff)).clamp(0.0, 1.0);
  }
}
