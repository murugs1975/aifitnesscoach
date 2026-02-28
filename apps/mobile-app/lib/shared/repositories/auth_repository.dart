import '../models/user_profile.dart';

abstract class AuthRepository {
  Future<UserProfile?> signInWithEmail(String email, String password);
  Future<UserProfile?> signUpWithEmail(
      String email, String password, String displayName,
      {String? deviceType, String? deviceId});
  Future<UserProfile?> signInWithGoogle();
  Future<UserProfile?> signInWithApple();
  Future<void> signOut();
  Future<void> resetPassword(String email);
  Future<UserProfile?> getCurrentUser();
  Stream<UserProfile?> get authStateChanges;
}
