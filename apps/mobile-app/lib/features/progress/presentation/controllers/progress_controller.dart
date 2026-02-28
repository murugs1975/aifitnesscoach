import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:ai_fitness_coach/shared/models/health_metric.dart';
import 'package:ai_fitness_coach/shared/models/health_trend.dart';
import 'package:ai_fitness_coach/shared/models/workout.dart';
import 'package:ai_fitness_coach/shared/providers/auth_provider.dart';
import 'package:ai_fitness_coach/shared/providers/repository_providers.dart';

import '../../data/models/achievement.dart';
import '../../data/models/progress_data.dart';

/// Date range the user has selected for viewing progress data.
final selectedDateRangeProvider = StateProvider<DateTimeRange>((ref) {
  final now = DateTime.now();
  return DateTimeRange(
    start: now.subtract(const Duration(days: 30)),
    end: now,
  );
});

/// Fetches and computes aggregate progress data from workouts and health metrics.
final progressDataProvider = FutureProvider<ProgressData>((ref) async {
  final workoutRepo = ref.read(workoutRepositoryProvider);
  final healthRepo = ref.read(healthRepositoryProvider);
  final authState = ref.watch(authStateProvider);

  final now = DateTime.now();
  final ninetyDaysAgo = now.subtract(const Duration(days: 90));

  // Fetch workouts from the last 90 days.
  List<Workout> workouts = [];
  try {
    workouts = await workoutRepo.getWorkouts(from: ninetyDaysAgo, to: now);
  } catch (_) {}

  final completedWorkouts =
      workouts.where((w) => w.status == WorkoutStatus.completed).toList();

  // Fetch weight history.
  List<HealthMetric> weightMetrics = [];
  try {
    weightMetrics = await healthRepo.getMetrics(
      type: HealthMetricType.weight,
      from: ninetyDaysAgo,
      to: now,
    );
  } catch (_) {}

  // Fetch today's steps for goal progress.
  Map<HealthMetricType, HealthMetric> todaySummary = {};
  try {
    todaySummary = await healthRepo.getTodaySummary();
  } catch (_) {}
  final todaySteps = todaySummary[HealthMetricType.steps]?.value.toInt() ?? 0;

  // --- Compute streaks ---
  final streakResult = _computeStreaks(completedWorkouts, now);

  // --- Compute weekly workout counts (last 4 weeks) ---
  final weeklyWorkoutCounts = _computeWeeklyCounts(completedWorkouts, now, 4);

  // --- Group workouts by type ---
  final workoutsByType = <WorkoutType, int>{};
  for (final workout in completedWorkouts) {
    workoutsByType[workout.type] =
        (workoutsByType[workout.type] ?? 0) + 1;
  }

  // --- Totals ---
  final totalDuration =
      completedWorkouts.fold<int>(0, (sum, w) => sum + w.durationMinutes);
  final totalCalories = completedWorkouts.fold<int>(
    0,
    (sum, w) => sum + (w.caloriesBurned ?? 0),
  );

  // --- Goal progress ---
  final userGoals = authState.user?.goals;
  final currentWeekWorkouts = _countWorkoutsThisWeek(completedWorkouts, now);

  final currentWeight =
      weightMetrics.isNotEmpty ? weightMetrics.last.value : null;

  final goalProgress = GoalProgress(
    weeklyWorkoutsTarget: userGoals?.weeklyWorkouts ?? 0,
    weeklyWorkoutsActual: currentWeekWorkouts,
    dailyStepsTarget: userGoals?.dailySteps ?? 0,
    dailyStepsActual: todaySteps,
    targetWeight: userGoals?.targetWeight,
    currentWeight: currentWeight,
  );

  return ProgressData(
    totalWorkouts: completedWorkouts.length,
    totalDuration: totalDuration,
    totalCalories: totalCalories,
    currentStreak: streakResult.current,
    longestStreak: streakResult.longest,
    weeklyWorkoutCounts: weeklyWorkoutCounts,
    workoutsByType: workoutsByType,
    weightHistory: weightMetrics..sort((a, b) => a.timestamp.compareTo(b.timestamp)),
    goalProgress: goalProgress,
  );
});

/// Provider that evaluates which achievements are unlocked based on progress data.
final achievementsProvider = Provider<AsyncValue<List<Achievement>>>((ref) {
  final progressAsync = ref.watch(progressDataProvider);

  return progressAsync.when(
    data: (progress) {
      final achievements = Achievement.predefined.map((achievement) {
        final unlocked = _isAchievementUnlocked(achievement, progress);
        return achievement.copyWith(
          isUnlocked: unlocked,
          unlockedAt: unlocked ? DateTime.now() : null,
        );
      }).toList();
      return AsyncValue.data(achievements);
    },
    loading: () => const AsyncValue.loading(),
    error: (error, stack) => AsyncValue.error(error, stack),
  );
});

/// Extended weekly counts provider for the bar chart (last 8 weeks).
final weeklyCountsProvider = FutureProvider<List<int>>((ref) async {
  final workoutRepo = ref.read(workoutRepositoryProvider);
  final now = DateTime.now();
  final eightWeeksAgo = now.subtract(const Duration(days: 56));

  final workouts = await workoutRepo.getWorkouts(
    from: eightWeeksAgo,
    to: now,
  );

  final completed =
      workouts.where((w) => w.status == WorkoutStatus.completed).toList();

  return _computeWeeklyCounts(completed, now, 8);
});

/// Provider for health metrics of a specific type within the selected date range.
final selectedHealthMetricTypeProvider =
    StateProvider<HealthMetricType>((ref) => HealthMetricType.steps);

final healthMetricsForTypeProvider =
    FutureProvider<List<HealthMetric>>((ref) async {
  final healthRepo = ref.read(healthRepositoryProvider);
  final dateRange = ref.watch(selectedDateRangeProvider);
  final metricType = ref.watch(selectedHealthMetricTypeProvider);

  final metrics = await healthRepo.getMetrics(
    type: metricType,
    from: dateRange.start,
    to: dateRange.end,
  );

  metrics.sort((a, b) => a.timestamp.compareTo(b.timestamp));
  return metrics;
});

/// Provider for health trends from the API.
final healthTrendsProvider = FutureProvider<List<HealthTrend>>((ref) async {
  final healthRepo = ref.read(healthRepositoryProvider);
  return healthRepo.getTrends(period: '7d');
});

// ---------------------------------------------------------------------------
// Private helper functions
// ---------------------------------------------------------------------------

class _StreakResult {
  final int current;
  final int longest;
  const _StreakResult(this.current, this.longest);
}

_StreakResult _computeStreaks(List<Workout> completedWorkouts, DateTime now) {
  if (completedWorkouts.isEmpty) {
    return const _StreakResult(0, 0);
  }

  // Collect unique dates (year-month-day) where a workout was completed.
  final workoutDates = <DateTime>{};
  for (final w in completedWorkouts) {
    final date = w.completedAt ?? w.scheduledAt;
    workoutDates.add(DateTime(date.year, date.month, date.day));
  }

  final sortedDates = workoutDates.toList()..sort();

  // Compute current streak (counting back from today).
  int currentStreak = 0;
  var checkDate = DateTime(now.year, now.month, now.day);

  // Allow today or yesterday as the start.
  if (!workoutDates.contains(checkDate)) {
    checkDate = checkDate.subtract(const Duration(days: 1));
  }

  while (workoutDates.contains(checkDate)) {
    currentStreak++;
    checkDate = checkDate.subtract(const Duration(days: 1));
  }

  // Compute longest streak.
  int longestStreak = 0;
  int tempStreak = 1;

  for (int i = 1; i < sortedDates.length; i++) {
    final diff = sortedDates[i].difference(sortedDates[i - 1]).inDays;
    if (diff == 1) {
      tempStreak++;
    } else {
      if (tempStreak > longestStreak) longestStreak = tempStreak;
      tempStreak = 1;
    }
  }
  if (tempStreak > longestStreak) longestStreak = tempStreak;

  return _StreakResult(currentStreak, longestStreak);
}

List<int> _computeWeeklyCounts(
  List<Workout> completedWorkouts,
  DateTime now,
  int weeks,
) {
  final counts = List<int>.filled(weeks, 0);
  final today = DateTime(now.year, now.month, now.day);

  for (final workout in completedWorkouts) {
    final workoutDate = workout.completedAt ?? workout.scheduledAt;
    final daysAgo = today.difference(
      DateTime(workoutDate.year, workoutDate.month, workoutDate.day),
    ).inDays;
    final weekIndex = daysAgo ~/ 7;
    if (weekIndex >= 0 && weekIndex < weeks) {
      // Index 0 = most recent week, stored in reverse order for display.
      counts[weeks - 1 - weekIndex]++;
    }
  }

  return counts;
}

int _countWorkoutsThisWeek(List<Workout> completedWorkouts, DateTime now) {
  final today = DateTime(now.year, now.month, now.day);
  // Monday = 1 in Dart's DateTime.weekday.
  final startOfWeek = today.subtract(Duration(days: today.weekday - 1));
  return completedWorkouts.where((w) {
    final date = w.completedAt ?? w.scheduledAt;
    return date.isAfter(startOfWeek.subtract(const Duration(seconds: 1)));
  }).length;
}

bool _isAchievementUnlocked(Achievement achievement, ProgressData progress) {
  switch (achievement.id) {
    case 'first_workout':
      return progress.totalWorkouts >= 1;
    case '10_workouts':
      return progress.totalWorkouts >= 10;
    case '50_workouts':
      return progress.totalWorkouts >= 50;
    case '100_workouts':
      return progress.totalWorkouts >= 100;
    case '7_day_streak':
      return progress.longestStreak >= 7;
    case '30_day_streak':
      return progress.longestStreak >= 30;
    case '90_day_streak':
      return progress.longestStreak >= 90;
    case 'first_5k_steps':
      return progress.goalProgress.dailyStepsActual >= 5000;
    case '10k_steps_day':
      return progress.goalProgress.dailyStepsActual >= 10000;
    case 'weight_goal_reached':
      final gp = progress.goalProgress;
      if (gp.targetWeight == null || gp.currentWeight == null) return false;
      return (gp.currentWeight! - gp.targetWeight!).abs() < 0.5;
    case 'tried_all_types':
      // Check if user has tried at least 5 different workout types.
      return progress.workoutsByType.keys.length >= 5;
    case 'early_bird':
      // This would require checking individual workout times;
      // for now, mark as unlocked if the user has any completed workouts
      // (proper implementation would store this flag persistently).
      return false;
    default:
      return false;
  }
}
