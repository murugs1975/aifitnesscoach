import 'package:dio/dio.dart';
import 'package:ai_fitness_coach/core/network/api_status.dart';
import 'package:ai_fitness_coach/core/network/api_client.dart';
import '../../models/user_profile.dart';
import '../../models/device_link.dart';
import '../user_repository.dart';

class ApiUserRepository implements UserRepository {
  final Dio _dio;
  final String _userId;

  ApiUserRepository(ApiStatusNotifier status, {required String userId})
      : _dio = createDioForService('user', status: status),
        _userId = userId;

  @override
  Future<UserProfile?> getProfile(String userId) async {
    try {
      final response = await _dio.get('/users/$userId');
      return UserProfile.fromJson(response.data);
    } on DioException catch (e) {
      if (isServiceDown(e)) return null;
      rethrow;
    }
  }

  @override
  Future<UserProfile> updateProfile(UserProfile profile) async {
    final response =
        await _dio.put('/users/${profile.id}', data: profile.toJson());
    return UserProfile.fromJson(response.data);
  }

  @override
  Future<UserGoals> updateGoals(String userId, UserGoals goals) async {
    final response =
        await _dio.put('/users/$userId/goals', data: goals.toJson());
    final data = response.data as Map<String, dynamic>;
    return UserGoals(
      targetWeight: (data['targetWeight'] as num?)?.toDouble(),
      weeklyWorkouts: data['weeklyWorkouts'] as int?,
      dailyCalories: data['dailyCalories'] as int?,
      dailySteps: data['dailySteps'] as int?,
    );
  }

  @override
  Future<UserPreferences> updatePreferences(
      String userId, UserPreferences preferences) async {
    final response = await _dio.put('/users/$userId/preferences',
        data: preferences.toJson());
    final data = response.data as Map<String, dynamic>;
    return UserPreferences(
      darkMode: data['darkMode'] as bool? ?? false,
      notifications: data['notifications'] as bool? ?? true,
      measurementUnit: data['measurementUnit'] as String? ?? 'metric',
      language: data['language'] as String? ?? 'en',
      dataMode: DataMode.values.firstWhere(
        (e) => e.name == data['dataMode'],
        orElse: () => DataMode.defaultMode,
      ),
    );
  }

  Future<DeviceLink?> getDeviceLink(String userId) async {
    try {
      final response = await _dio.get('/users/$userId/device-link');
      return DeviceLink.fromJson(response.data as Map<String, dynamic>);
    } on DioException catch (e) {
      if (e.response?.statusCode == 404 || isServiceDown(e)) return null;
      rethrow;
    }
  }
}
