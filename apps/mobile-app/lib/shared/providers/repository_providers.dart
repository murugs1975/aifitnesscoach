import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:ai_fitness_coach/core/network/api_status.dart';
import '../repositories/auth_repository.dart';
import '../repositories/workout_repository.dart';
import '../repositories/health_repository.dart';
import '../repositories/chat_repository.dart';
import '../repositories/user_repository.dart';
import '../repositories/plan_repository.dart';
import '../repositories/firebase_auth_repository.dart';
import '../repositories/api/api_user_repository.dart';
import '../repositories/api/api_workout_repository.dart';
import '../repositories/api/api_health_repository.dart';
import '../repositories/api/api_chat_repository.dart';
import '../repositories/api/api_plan_repository.dart';
import 'current_user_provider.dart';

/// Use Firebase Auth when configured, otherwise fall back to mock for dev.
final authRepositoryProvider = Provider<AuthRepository>((ref) {
  return FirebaseAuthRepository();
});

/// User, Workout, Health, Chat use API repositories with dynamic userId.
/// Repositories auto-recreate when the authenticated user changes.
final workoutRepositoryProvider = Provider<WorkoutRepository>((ref) {
  final status = ref.read(apiStatusProvider.notifier);
  final userId = ref.watch(currentUserIdProvider) ?? '';
  return ApiWorkoutRepository(status, userId: userId);
});

final healthRepositoryProvider = Provider<HealthRepository>((ref) {
  final status = ref.read(apiStatusProvider.notifier);
  final userId = ref.watch(currentUserIdProvider) ?? '';
  return ApiHealthRepository(status, userId: userId);
});

final chatRepositoryProvider = Provider<ChatRepository>((ref) {
  final status = ref.read(apiStatusProvider.notifier);
  final userId = ref.watch(currentUserIdProvider) ?? '';
  return ApiChatRepository(status, userId: userId);
});

final userRepositoryProvider = Provider<UserRepository>((ref) {
  final status = ref.read(apiStatusProvider.notifier);
  final userId = ref.watch(currentUserIdProvider) ?? '';
  return ApiUserRepository(status, userId: userId);
});

final planRepositoryProvider = Provider<PlanRepository>((ref) {
  final status = ref.read(apiStatusProvider.notifier);
  final userId = ref.watch(currentUserIdProvider) ?? '';
  return ApiPlanRepository(status, userId: userId);
});
