import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:ai_fitness_coach/shared/providers/auth_provider.dart';
import 'package:ai_fitness_coach/shared/providers/repository_providers.dart';
import '../../data/models/onboarding_data.dart';

class OnboardingState {
  final int currentStep;
  final OnboardingData data;
  final bool isLoading;
  final String? error;

  OnboardingState({
    required this.currentStep,
    required this.data,
    required this.isLoading,
    this.error,
  });

  OnboardingState.initial()
      : currentStep = 0,
        data = OnboardingData(),
        isLoading = false,
        error = null;

  OnboardingState copyWith({
    int? currentStep,
    OnboardingData? data,
    bool? isLoading,
    String? error,
  }) {
    return OnboardingState(
      currentStep: currentStep ?? this.currentStep,
      data: data ?? this.data,
      isLoading: isLoading ?? this.isLoading,
      error: error ?? this.error,
    );
  }
}

final onboardingControllerProvider =
    StateNotifierProvider<OnboardingController, OnboardingState>((ref) {
  return OnboardingController(ref);
});

class OnboardingController extends StateNotifier<OnboardingState> {
  final Ref _ref;

  OnboardingController(this._ref) : super(OnboardingState.initial());

  void nextStep() {
    if (state.currentStep < 5) {
      state = state.copyWith(currentStep: state.currentStep + 1);
    }
  }

  void previousStep() {
    if (state.currentStep > 0) {
      state = state.copyWith(currentStep: state.currentStep - 1);
    }
  }

  void updateData(OnboardingData Function(OnboardingData) update) {
    state = state.copyWith(data: update(state.data));
  }

  Future<void> complete() async {
    state = state.copyWith(isLoading: true, error: null);

    try {
      final authState = _ref.read(authStateProvider);
      final userId = authState.user?.id;

      if (userId == null) {
        throw Exception('User not authenticated');
      }

      final userRepository = _ref.read(userRepositoryProvider);

      await userRepository.updateGoals(userId, state.data.toGoals());
      await userRepository.updatePreferences(userId, state.data.toPreferences());

      state = state.copyWith(isLoading: false);
    } catch (e) {
      state = state.copyWith(isLoading: false, error: e.toString());
      rethrow;
    }
  }
}
