import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:ai_fitness_coach/shared/widgets/loading_shimmer.dart';
import 'package:ai_fitness_coach/shared/widgets/error_view.dart';
import '../controllers/home_controller.dart';
import '../controllers/checkin_controller.dart';
import '../widgets/header_widget.dart';
import '../widgets/daily_checkin_card.dart';
import '../widgets/todays_workout_card.dart';
import '../widgets/health_summary_card.dart';
import '../widgets/quick_actions_grid.dart';
import '../widgets/weekly_overview_chart.dart';
import '../widgets/motivation_quote_card.dart';
import '../../data/models/mood_log.dart';

class HomePage extends ConsumerWidget {
  const HomePage({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final homeDataAsync = ref.watch(homeDataProvider);
    final checkinState = ref.watch(checkinControllerProvider);

    return Scaffold(
      body: SafeArea(
        child: RefreshIndicator(
          onRefresh: () async {
            ref.invalidate(homeDataProvider);
          },
          child: homeDataAsync.when(
            loading: () => const ShimmerList(),
            error: (error, stack) => ErrorView(
              message: 'Failed to load dashboard',
              onRetry: () => ref.invalidate(homeDataProvider),
            ),
            data: (homeData) {
              return SingleChildScrollView(
                physics: const AlwaysScrollableScrollPhysics(),
                child: Padding(
                  padding: const EdgeInsets.all(16.0),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      HeaderWidget(user: homeData.user),
                      const SizedBox(height: 16),
                      if (!checkinState.hasCheckedIn)
                        DailyCheckInCard(
                          onMoodSelected: (mood) {
                            ref
                                .read(checkinControllerProvider.notifier)
                                .logMood(mood);
                          },
                        ),
                      if (!checkinState.hasCheckedIn)
                        const SizedBox(height: 16),
                      if (homeData.todaysWorkout != null)
                        TodaysWorkoutCard(workout: homeData.todaysWorkout!)
                      else
                        Card(
                          child: Padding(
                            padding: const EdgeInsets.all(16.0),
                            child: Column(
                              children: [
                                const Text(
                                  'No workout scheduled today',
                                  style: TextStyle(fontSize: 16),
                                ),
                                const SizedBox(height: 12),
                                ElevatedButton(
                                  onPressed: () =>
                                      context.goNamed('workouts'),
                                  child: const Text('Browse Workouts'),
                                ),
                              ],
                            ),
                          ),
                        ),
                      const SizedBox(height: 16),
                      HealthSummaryCard(
                        metrics: homeData.todayMetrics,
                        goals: homeData.user?.goals,
                      ),
                      const SizedBox(height: 16),
                      const QuickActionsGrid(),
                      const SizedBox(height: 16),
                      WeeklyOverviewChart(weekWorkouts: homeData.weekWorkouts),
                      const SizedBox(height: 16),
                      MotivationQuoteCard(quote: homeData.motivationQuote),
                      const SizedBox(height: 24),
                    ],
                  ),
                ),
              );
            },
          ),
        ),
      ),
    );
  }
}
