import 'package:ai_fitness_coach/shared/models/user_profile.dart';

class OnboardingData {
  final String? displayName;
  final int? age;
  final String? gender;
  final double? heightCm;
  final double? weightKg;
  final String activityLevel;
  final String fitnessExperience;
  final String? injuries;
  final List<String> focusAreas;
  final double? targetWeight;
  final int weeklyWorkouts;
  final int workoutDurationMinutes;
  final DataMode dataMode;
  final bool notificationsEnabled;

  OnboardingData({
    this.displayName,
    this.age,
    this.gender,
    this.heightCm,
    this.weightKg,
    this.activityLevel = 'moderate',
    this.fitnessExperience = 'beginner',
    this.injuries,
    this.focusAreas = const [],
    this.targetWeight,
    this.weeklyWorkouts = 3,
    this.workoutDurationMinutes = 45,
    this.dataMode = DataMode.defaultMode,
    this.notificationsEnabled = true,
  });

  OnboardingData copyWith({
    String? displayName,
    int? age,
    String? gender,
    double? heightCm,
    double? weightKg,
    String? activityLevel,
    String? fitnessExperience,
    String? injuries,
    List<String>? focusAreas,
    double? targetWeight,
    int? weeklyWorkouts,
    int? workoutDurationMinutes,
    DataMode? dataMode,
    bool? notificationsEnabled,
  }) {
    return OnboardingData(
      displayName: displayName ?? this.displayName,
      age: age ?? this.age,
      gender: gender ?? this.gender,
      heightCm: heightCm ?? this.heightCm,
      weightKg: weightKg ?? this.weightKg,
      activityLevel: activityLevel ?? this.activityLevel,
      fitnessExperience: fitnessExperience ?? this.fitnessExperience,
      injuries: injuries ?? this.injuries,
      focusAreas: focusAreas ?? this.focusAreas,
      targetWeight: targetWeight ?? this.targetWeight,
      weeklyWorkouts: weeklyWorkouts ?? this.weeklyWorkouts,
      workoutDurationMinutes: workoutDurationMinutes ?? this.workoutDurationMinutes,
      dataMode: dataMode ?? this.dataMode,
      notificationsEnabled: notificationsEnabled ?? this.notificationsEnabled,
    );
  }

  UserGoals toGoals() {
    return UserGoals(
      targetWeight: targetWeight,
      weeklyWorkouts: weeklyWorkouts,
    );
  }

  UserPreferences toPreferences() {
    return UserPreferences(
      dataMode: dataMode,
      notifications: notificationsEnabled,
    );
  }
}
