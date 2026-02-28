import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:ai_fitness_coach/shared/models/plan.dart';
import 'package:ai_fitness_coach/shared/providers/repository_providers.dart';

final workoutPlanProvider = FutureProvider<WorkoutPlan?>((ref) async {
  final repo = ref.read(planRepositoryProvider);
  return repo.getWorkoutPlan();
});

final nutritionPlanProvider = FutureProvider<NutritionPlan?>((ref) async {
  final repo = ref.read(planRepositoryProvider);
  return repo.getNutritionPlan();
});

final recoveryPlanProvider = FutureProvider<RecoveryPlan?>((ref) async {
  final repo = ref.read(planRepositoryProvider);
  return repo.getRecoveryPlan();
});
