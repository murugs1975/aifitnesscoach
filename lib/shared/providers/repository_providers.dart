import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../repositories/auth_repository.dart';
import '../repositories/workout_repository.dart';
import '../repositories/health_repository.dart';
import '../repositories/chat_repository.dart';
import '../repositories/user_repository.dart';
import '../repositories/mock/mock_auth_repository.dart';
import '../repositories/mock/mock_workout_repository.dart';
import '../repositories/mock/mock_health_repository.dart';
import '../repositories/mock/mock_chat_repository.dart';
import '../repositories/mock/mock_user_repository.dart';

final authRepositoryProvider = Provider<AuthRepository>((ref) {
  return MockAuthRepository();
});

final workoutRepositoryProvider = Provider<WorkoutRepository>((ref) {
  return MockWorkoutRepository();
});

final healthRepositoryProvider = Provider<HealthRepository>((ref) {
  return MockHealthRepository();
});

final chatRepositoryProvider = Provider<ChatRepository>((ref) {
  return MockChatRepository();
});

final userRepositoryProvider = Provider<UserRepository>((ref) {
  return MockUserRepository();
});
