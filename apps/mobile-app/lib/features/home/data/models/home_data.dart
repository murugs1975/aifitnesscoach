import 'package:ai_fitness_coach/shared/models/workout.dart';
import 'package:ai_fitness_coach/shared/models/health_metric.dart';
import 'package:ai_fitness_coach/shared/models/user_profile.dart';

class HomeData {
  final UserProfile? user;
  final Workout? todaysWorkout;
  final Map<HealthMetricType, double> todayMetrics;
  final List<Workout> weekWorkouts;
  final String motivationQuote;

  HomeData({
    this.user,
    this.todaysWorkout,
    required this.todayMetrics,
    required this.weekWorkouts,
    required this.motivationQuote,
  });

  HomeData copyWith({
    UserProfile? user,
    Workout? todaysWorkout,
    Map<HealthMetricType, double>? todayMetrics,
    List<Workout>? weekWorkouts,
    String? motivationQuote,
  }) {
    return HomeData(
      user: user ?? this.user,
      todaysWorkout: todaysWorkout ?? this.todaysWorkout,
      todayMetrics: todayMetrics ?? this.todayMetrics,
      weekWorkouts: weekWorkouts ?? this.weekWorkouts,
      motivationQuote: motivationQuote ?? this.motivationQuote,
    );
  }
}
