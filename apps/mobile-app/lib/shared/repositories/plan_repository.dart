import '../models/plan.dart';

abstract class PlanRepository {
  Future<WorkoutPlan?> getWorkoutPlan();
  Future<WorkoutPlan> updateWorkoutPlan(Map<String, dynamic> data);
  Future<void> deleteWorkoutPlan();

  Future<NutritionPlan?> getNutritionPlan();
  Future<NutritionPlan> updateNutritionPlan(Map<String, dynamic> data);
  Future<void> deleteNutritionPlan();

  Future<RecoveryPlan?> getRecoveryPlan();
  Future<RecoveryPlan> updateRecoveryPlan(Map<String, dynamic> data);
  Future<void> deleteRecoveryPlan();
}
