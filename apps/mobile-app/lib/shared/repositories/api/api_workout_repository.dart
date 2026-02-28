import 'package:dio/dio.dart';
import 'package:ai_fitness_coach/core/network/api_status.dart';
import 'package:ai_fitness_coach/core/network/api_client.dart';
import '../../models/workout.dart';
import '../workout_repository.dart';

class ApiWorkoutRepository implements WorkoutRepository {
  final Dio _dio;
  final String _userId;

  ApiWorkoutRepository(ApiStatusNotifier status, {required String userId})
      : _dio = createDioForService('coaching', status: status),
        _userId = userId;

  @override
  Future<List<Workout>> getWorkouts({DateTime? from, DateTime? to}) async {
    try {
      final queryParams = <String, dynamic>{};
      if (from != null) queryParams['from'] = from.toIso8601String();
      if (to != null) queryParams['to'] = to.toIso8601String();

      final response = await _dio.get(
        '/coaching/$_userId/workouts',
        queryParameters: queryParams,
      );

      // API returns {success, data: [...], pagination} wrapper
      final responseData = response.data;
      final List<dynamic> list;
      if (responseData is Map<String, dynamic> &&
          responseData.containsKey('data')) {
        list = responseData['data'] as List<dynamic>;
      } else if (responseData is List<dynamic>) {
        list = responseData;
      } else {
        return [];
      }
      return list
          .map((e) => Workout.fromJson(e as Map<String, dynamic>))
          .toList();
    } on DioException {
      return [];
    }
  }

  /// Extract the inner data from a wrapped response {success, data: {...}}.
  Map<String, dynamic> _unwrap(dynamic responseData) {
    if (responseData is Map<String, dynamic> &&
        responseData.containsKey('data')) {
      return responseData['data'] as Map<String, dynamic>;
    }
    return responseData as Map<String, dynamic>;
  }

  @override
  Future<Workout> getWorkoutById(String id) async {
    final response = await _dio.get('/coaching/$_userId/workouts/$id');
    return Workout.fromJson(_unwrap(response.data));
  }

  @override
  Future<Workout> createWorkout(Workout workout) async {
    final response = await _dio.post(
      '/coaching/$_userId/workouts',
      data: workout.toJson(),
    );
    return Workout.fromJson(_unwrap(response.data));
  }

  @override
  Future<Workout> updateWorkout(Workout workout) async {
    final response = await _dio.put(
      '/coaching/$_userId/workouts/${workout.id}',
      data: workout.toJson(),
    );
    return Workout.fromJson(_unwrap(response.data));
  }

  @override
  Future<void> deleteWorkout(String id) async {
    await _dio.delete('/coaching/$_userId/workouts/$id');
  }

  @override
  Future<Workout> startWorkout(String id) async {
    final response =
        await _dio.post('/coaching/$_userId/workouts/$id/start');
    return Workout.fromJson(_unwrap(response.data));
  }

  @override
  Future<Workout> completeWorkout(String id,
      {int? difficultyRating, String? notes}) async {
    final data = <String, dynamic>{};
    if (difficultyRating != null) data['difficultyRating'] = difficultyRating;
    if (notes != null) data['notes'] = notes;

    final response = await _dio.post(
      '/coaching/$_userId/workouts/$id/complete',
      data: data,
    );
    return Workout.fromJson(_unwrap(response.data));
  }
}
