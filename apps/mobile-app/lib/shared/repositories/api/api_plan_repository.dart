import 'package:dio/dio.dart';
import 'package:ai_fitness_coach/core/network/api_status.dart';
import 'package:ai_fitness_coach/core/network/api_client.dart';
import '../../models/plan.dart';
import '../plan_repository.dart';

class ApiPlanRepository implements PlanRepository {
  final Dio _dio;
  final String _userId;

  ApiPlanRepository(ApiStatusNotifier status, {required String userId})
      : _dio = createDioForService('coaching', status: status),
        _userId = userId;

  Map<String, dynamic> _unwrap(dynamic responseData) {
    if (responseData is Map<String, dynamic> &&
        responseData.containsKey('data')) {
      return responseData['data'] as Map<String, dynamic>;
    }
    return responseData as Map<String, dynamic>;
  }

  @override
  Future<WorkoutPlan?> getWorkoutPlan() async {
    try {
      final response = await _dio.get('/coaching/$_userId/plan');
      return WorkoutPlan.fromJson(_unwrap(response.data));
    } on DioException {
      return null;
    }
  }

  @override
  Future<WorkoutPlan> updateWorkoutPlan(Map<String, dynamic> data) async {
    final response = await _dio.put('/coaching/$_userId/plan', data: data);
    return WorkoutPlan.fromJson(_unwrap(response.data));
  }

  @override
  Future<void> deleteWorkoutPlan() async {
    await _dio.delete('/coaching/$_userId/plan');
  }

  @override
  Future<NutritionPlan?> getNutritionPlan() async {
    try {
      final response = await _dio.get('/coaching/$_userId/nutrition');
      return NutritionPlan.fromJson(_unwrap(response.data));
    } on DioException {
      return null;
    }
  }

  @override
  Future<NutritionPlan> updateNutritionPlan(Map<String, dynamic> data) async {
    final response =
        await _dio.put('/coaching/$_userId/nutrition', data: data);
    return NutritionPlan.fromJson(_unwrap(response.data));
  }

  @override
  Future<void> deleteNutritionPlan() async {
    await _dio.delete('/coaching/$_userId/nutrition');
  }

  @override
  Future<RecoveryPlan?> getRecoveryPlan() async {
    try {
      final response = await _dio.get('/coaching/$_userId/recovery');
      return RecoveryPlan.fromJson(_unwrap(response.data));
    } on DioException {
      return null;
    }
  }

  @override
  Future<RecoveryPlan> updateRecoveryPlan(Map<String, dynamic> data) async {
    final response =
        await _dio.put('/coaching/$_userId/recovery', data: data);
    return RecoveryPlan.fromJson(_unwrap(response.data));
  }

  @override
  Future<void> deleteRecoveryPlan() async {
    await _dio.delete('/coaching/$_userId/recovery');
  }
}
