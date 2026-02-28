import '../models/user_profile.dart';

abstract class UserRepository {
  Future<UserProfile?> getProfile(String userId);
  Future<UserProfile> updateProfile(UserProfile profile);
  Future<UserGoals> updateGoals(String userId, UserGoals goals);
  Future<UserPreferences> updatePreferences(
      String userId, UserPreferences preferences);
}
