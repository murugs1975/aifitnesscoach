import 'dart:async';
import '../../models/user_profile.dart';
import '../user_repository.dart';

class MockUserRepository implements UserRepository {
  final Map<String, UserProfile> _profiles = {};

  MockUserRepository() {
    // Initialize with test user matching MockAuthRepository
    final now = DateTime.now();
    final createdAt = now.subtract(const Duration(days: 90));

    _profiles['00000000-0000-0000-0000-000000000001'] = UserProfile(
      id: '00000000-0000-0000-0000-000000000001',
      email: 'test@example.com',
      displayName: 'Alex Johnson',
      photoUrl: null,
      goals: UserGoals(
        targetWeight: 70.0,
        weeklyWorkouts: 4,
        dailyCalories: 2000,
        dailySteps: 10000,
      ),
      preferences: UserPreferences(
        darkMode: false,
        notifications: true,
        measurementUnit: 'metric',
        language: 'en',
        dataMode: DataMode.defaultMode,
      ),
      createdAt: createdAt,
      updatedAt: now,
    );
  }

  @override
  Future<UserProfile?> getProfile(String userId) async {
    await Future.delayed(const Duration(milliseconds: 200));
    return _profiles[userId];
  }

  @override
  Future<UserProfile> updateProfile(UserProfile profile) async {
    await Future.delayed(const Duration(milliseconds: 400));

    final existingProfile = _profiles[profile.id];
    if (existingProfile == null) {
      throw Exception('Profile not found for user: ${profile.id}');
    }

    // Merge the profile update with existing data
    final updatedProfile = profile.copyWith(
      updatedAt: DateTime.now(),
    );

    _profiles[profile.id] = updatedProfile;
    return updatedProfile;
  }

  @override
  Future<UserGoals> updateGoals(String userId, UserGoals goals) async {
    await Future.delayed(const Duration(milliseconds: 300));

    final profile = _profiles[userId];
    if (profile == null) {
      throw Exception('Profile not found for user: $userId');
    }

    final updatedProfile = profile.copyWith(
      goals: goals,
      updatedAt: DateTime.now(),
    );

    _profiles[userId] = updatedProfile;
    return goals;
  }

  @override
  Future<UserPreferences> updatePreferences(String userId, UserPreferences preferences) async {
    await Future.delayed(const Duration(milliseconds: 300));

    final profile = _profiles[userId];
    if (profile == null) {
      throw Exception('Profile not found for user: $userId');
    }

    final updatedProfile = profile.copyWith(
      preferences: preferences,
      updatedAt: DateTime.now(),
    );

    _profiles[userId] = updatedProfile;
    return preferences;
  }
}
