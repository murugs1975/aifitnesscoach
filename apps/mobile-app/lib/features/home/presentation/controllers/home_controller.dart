import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:ai_fitness_coach/shared/models/health_metric.dart';
import 'package:ai_fitness_coach/shared/models/workout.dart';
import 'package:ai_fitness_coach/shared/providers/repository_providers.dart';
import 'package:ai_fitness_coach/shared/providers/auth_provider.dart';
import 'package:ai_fitness_coach/shared/utils/app_constants.dart';
import '../../data/models/home_data.dart';
import 'dart:math';

final homeDataProvider = FutureProvider<HomeData>((ref) async {
  // Get current user
  final user = ref.read(authStateProvider);

  // Get today's date range
  final now = DateTime.now();
  final todayStart = DateTime(now.year, now.month, now.day);
  final todayEnd = DateTime(now.year, now.month, now.day, 23, 59, 59);

  // Get this week's date range (Monday to Sunday)
  final weekday = now.weekday;
  final monday = now.subtract(Duration(days: weekday - 1));
  final weekStart = DateTime(monday.year, monday.month, monday.day);
  final sunday = monday.add(const Duration(days: 6));
  final weekEnd = DateTime(sunday.year, sunday.month, sunday.day, 23, 59, 59);

  // Fetch data in parallel, gracefully handle failures
  final workoutRepo = ref.read(workoutRepositoryProvider);
  final healthRepo = ref.read(healthRepositoryProvider);

  List<Workout> todayWorkoutsResult = [];
  List<Workout> weekWorkoutsResult = [];
  Map<HealthMetricType, HealthMetric> todayMetrics = {};

  try {
    todayWorkoutsResult = await workoutRepo.getWorkouts(
      from: todayStart,
      to: todayEnd,
    );
  } catch (_) {}

  try {
    weekWorkoutsResult = await workoutRepo.getWorkouts(
      from: weekStart,
      to: weekEnd,
    );
  } catch (_) {}

  try {
    todayMetrics = await healthRepo.getTodaySummary();
  } catch (_) {}

  // Get today's workout (first one if multiple)
  final todaysWorkout = todayWorkoutsResult.isNotEmpty
      ? todayWorkoutsResult.first
      : null;

  // Pick a random motivation quote
  final random = Random();
  final quote = AppConstants.motivationQuotes[
      random.nextInt(AppConstants.motivationQuotes.length)];

  return HomeData(
    user: user.user,
    todaysWorkout: todaysWorkout,
    todayMetrics: todayMetrics.map((key, metric) => MapEntry(key, metric.value)),
    weekWorkouts: weekWorkoutsResult,
    motivationQuote: quote,
  );
});
