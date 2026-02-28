import 'dart:async';
import '../../models/user_profile.dart';
import '../auth_repository.dart';

class MockAuthRepository implements AuthRepository {
  UserProfile? _currentUser;
  final StreamController<UserProfile?> _authStreamController =
      StreamController<UserProfile?>.broadcast();

  MockAuthRepository() {
    // Initialize with test user
    _currentUser = _getTestUser();
    _authStreamController.add(_currentUser);
  }

  UserProfile _getTestUser() {
    final now = DateTime.now();
    final createdAt = now.subtract(const Duration(days: 90));

    return UserProfile(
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
  Future<UserProfile?> signInWithEmail(String email, String password) async {
    await Future.delayed(const Duration(milliseconds: 400));

    if (email == 'test@example.com' && password == 'password123') {
      _currentUser = _getTestUser();
      _authStreamController.add(_currentUser);
      return _currentUser;
    }

    throw Exception('Invalid email or password');
  }

  @override
  Future<UserProfile?> signUpWithEmail(
    String email,
    String password,
    String displayName, {
    String? deviceType,
    String? deviceId,
  }) async {
    await Future.delayed(const Duration(milliseconds: 500));

    final now = DateTime.now();
    final newUser = UserProfile(
      id: 'user-${now.millisecondsSinceEpoch}',
      email: email,
      displayName: displayName,
      photoUrl: null,
      goals: UserGoals(
        targetWeight: 70.0,
        weeklyWorkouts: 3,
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
      createdAt: now,
      updatedAt: now,
    );

    _currentUser = newUser;
    _authStreamController.add(_currentUser);
    return newUser;
  }

  @override
  Future<UserProfile?> signInWithGoogle() async {
    await Future.delayed(const Duration(milliseconds: 600));

    final now = DateTime.now();
    final googleUser = UserProfile(
      id: 'user-google-${now.millisecondsSinceEpoch}',
      email: 'googleuser@gmail.com',
      displayName: 'Sam Google',
      photoUrl: 'https://i.pravatar.cc/150?img=33',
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
      createdAt: now,
      updatedAt: now,
    );

    _currentUser = googleUser;
    _authStreamController.add(_currentUser);
    return googleUser;
  }

  @override
  Future<UserProfile?> signInWithApple() async {
    await Future.delayed(const Duration(milliseconds: 600));

    final now = DateTime.now();
    final appleUser = UserProfile(
      id: 'user-apple-${now.millisecondsSinceEpoch}',
      email: 'appleuser@icloud.com',
      displayName: 'Jordan Apple',
      photoUrl: 'https://i.pravatar.cc/150?img=45',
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
      createdAt: now,
      updatedAt: now,
    );

    _currentUser = appleUser;
    _authStreamController.add(_currentUser);
    return appleUser;
  }

  @override
  Future<void> signOut() async {
    _currentUser = null;
    _authStreamController.add(null);
  }

  @override
  Future<void> resetPassword(String email) async {
    await Future.delayed(const Duration(milliseconds: 300));
    // Simulate password reset email sent
  }

  @override
  Future<UserProfile?> getCurrentUser() async {
    await Future.delayed(const Duration(milliseconds: 100));
    return _currentUser;
  }

  @override
  Stream<UserProfile?> get authStateChanges => _authStreamController.stream;

  void dispose() {
    _authStreamController.close();
  }
}
