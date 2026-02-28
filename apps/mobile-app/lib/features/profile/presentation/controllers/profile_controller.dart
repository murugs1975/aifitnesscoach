import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../shared/models/user_profile.dart';
import '../../../../shared/providers/auth_provider.dart';
import '../../../../shared/providers/repository_providers.dart';

final profileProvider =
    StateNotifierProvider<ProfileNotifier, AsyncValue<UserProfile?>>((ref) {
  return ProfileNotifier(ref);
});

class ProfileNotifier extends StateNotifier<AsyncValue<UserProfile?>> {
  final Ref _ref;

  ProfileNotifier(this._ref) : super(const AsyncValue.loading()) {
    _loadProfile();
  }

  void _loadProfile() {
    final authState = _ref.read(authStateProvider);
    if (authState.isAuthenticated && authState.user != null) {
      state = AsyncValue.data(authState.user);
    } else {
      state = const AsyncValue.data(null);
    }
  }

  Future<void> updateProfile({
    required String name,
    String? photoUrl,
  }) async {
    final currentProfile = state.valueOrNull;
    if (currentProfile == null) return;

    state = const AsyncValue.loading();
    try {
      final userRepo = _ref.read(userRepositoryProvider);
      final updatedProfile = currentProfile.copyWith(
        displayName: name,
        photoUrl: photoUrl,
        updatedAt: DateTime.now(),
      );
      final result = await userRepo.updateProfile(updatedProfile);
      state = AsyncValue.data(result);
      _ref.read(authStateProvider.notifier).updateUser(result);
    } catch (e, st) {
      state = AsyncValue.error(e, st);
    }
  }

  Future<void> updateGoals(UserGoals goals) async {
    final currentProfile = state.valueOrNull;
    if (currentProfile == null) return;

    state = const AsyncValue.loading();
    try {
      final userRepo = _ref.read(userRepositoryProvider);
      final updatedGoals =
          await userRepo.updateGoals(currentProfile.id, goals);
      final updatedProfile = currentProfile.copyWith(
        goals: updatedGoals,
        updatedAt: DateTime.now(),
      );
      state = AsyncValue.data(updatedProfile);
      _ref.read(authStateProvider.notifier).updateUser(updatedProfile);
    } catch (e, st) {
      state = AsyncValue.error(e, st);
    }
  }

  Future<void> updatePreferences(UserPreferences preferences) async {
    final currentProfile = state.valueOrNull;
    if (currentProfile == null) return;

    state = const AsyncValue.loading();
    try {
      final userRepo = _ref.read(userRepositoryProvider);
      final updatedPreferences =
          await userRepo.updatePreferences(currentProfile.id, preferences);
      final updatedProfile = currentProfile.copyWith(
        preferences: updatedPreferences,
        updatedAt: DateTime.now(),
      );
      state = AsyncValue.data(updatedProfile);
      _ref.read(authStateProvider.notifier).updateUser(updatedProfile);
    } catch (e, st) {
      state = AsyncValue.error(e, st);
    }
  }
}
