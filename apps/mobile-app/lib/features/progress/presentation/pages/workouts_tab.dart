import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:ai_fitness_coach/core/theme/app_theme.dart';
import 'package:ai_fitness_coach/shared/widgets/error_view.dart';
import 'package:ai_fitness_coach/shared/widgets/loading_shimmer.dart';

import '../controllers/progress_controller.dart';
import '../widgets/workout_frequency_chart.dart';
import '../widgets/workout_type_pie_chart.dart';

/// Workouts tab showing a bar chart of workout frequency, a pie chart of
/// workout type distribution, and summary stats.
class WorkoutsTab extends ConsumerWidget {
  const WorkoutsTab({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final progressAsync = ref.watch(progressDataProvider);
    final weeklyCountsAsync = ref.watch(weeklyCountsProvider);

    return progressAsync.when(
      loading: () => const SingleChildScrollView(
        padding: EdgeInsets.all(16),
        child: ShimmerList(itemCount: 3),
      ),
      error: (error, stack) => ErrorView(
        message: error.toString(),
        onRetry: () {
          ref.invalidate(progressDataProvider);
          ref.invalidate(weeklyCountsProvider);
        },
      ),
      data: (progress) {
        return SingleChildScrollView(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              // --- Stats summary ---
              _WorkoutStatsRow(
                averageDuration: progress.averageDurationMinutes,
                totalCalories: progress.totalCalories,
                totalWorkouts: progress.totalWorkouts,
              ),

              const SizedBox(height: 24),

              // --- Workout Frequency Bar Chart ---
              Text(
                'Weekly Frequency',
                style: Theme.of(context).textTheme.titleMedium?.copyWith(
                      fontWeight: FontWeight.bold,
                    ),
              ),
              const SizedBox(height: 4),
              Text(
                'Last 8 weeks',
                style: Theme.of(context).textTheme.bodySmall?.copyWith(
                      color: Theme.of(context).colorScheme.onSurfaceVariant,
                    ),
              ),
              const SizedBox(height: 12),
              weeklyCountsAsync.when(
                data: (counts) => WorkoutFrequencyChart(weeklyCounts: counts),
                loading: () => const ShimmerCard(height: 220),
                error: (_, __) => const SizedBox(
                  height: 220,
                  child: Center(child: Text('Could not load chart')),
                ),
              ),

              const SizedBox(height: 32),

              // --- Workout Type Distribution Pie Chart ---
              Text(
                'Workout Distribution',
                style: Theme.of(context).textTheme.titleMedium?.copyWith(
                      fontWeight: FontWeight.bold,
                    ),
              ),
              const SizedBox(height: 4),
              Text(
                'By workout type',
                style: Theme.of(context).textTheme.bodySmall?.copyWith(
                      color: Theme.of(context).colorScheme.onSurfaceVariant,
                    ),
              ),
              const SizedBox(height: 12),
              WorkoutTypePieChart(
                workoutsByType: progress.workoutsByType,
              ),

              const SizedBox(height: 24),
            ],
          ),
        );
      },
    );
  }
}

class _WorkoutStatsRow extends StatelessWidget {
  final double averageDuration;
  final int totalCalories;
  final int totalWorkouts;

  const _WorkoutStatsRow({
    required this.averageDuration,
    required this.totalCalories,
    required this.totalWorkouts,
  });

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);

    return Card(
      child: Padding(
        padding: const EdgeInsets.symmetric(vertical: 20, horizontal: 8),
        child: Row(
          mainAxisAlignment: MainAxisAlignment.spaceEvenly,
          children: [
            _StatColumn(
              icon: Icons.fitness_center,
              value: '$totalWorkouts',
              label: 'Total',
              color: AppTheme.primaryColor,
            ),
            Container(
              width: 1,
              height: 40,
              color: theme.colorScheme.outlineVariant,
            ),
            _StatColumn(
              icon: Icons.timer,
              value: '${averageDuration.toStringAsFixed(0)} min',
              label: 'Avg Duration',
              color: AppTheme.infoColor,
            ),
            Container(
              width: 1,
              height: 40,
              color: theme.colorScheme.outlineVariant,
            ),
            _StatColumn(
              icon: Icons.local_fire_department,
              value: _formatCalories(totalCalories),
              label: 'Total Cal',
              color: AppTheme.warningColor,
            ),
          ],
        ),
      ),
    );
  }

  String _formatCalories(int calories) {
    if (calories >= 1000) {
      return '${(calories / 1000).toStringAsFixed(1)}k';
    }
    return calories.toString();
  }
}

class _StatColumn extends StatelessWidget {
  final IconData icon;
  final String value;
  final String label;
  final Color color;

  const _StatColumn({
    required this.icon,
    required this.value,
    required this.label,
    required this.color,
  });

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);

    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        Icon(icon, size: 22, color: color),
        const SizedBox(height: 8),
        Text(
          value,
          style: theme.textTheme.titleMedium?.copyWith(
            fontWeight: FontWeight.bold,
          ),
        ),
        const SizedBox(height: 2),
        Text(
          label,
          style: theme.textTheme.bodySmall?.copyWith(
            color: theme.colorScheme.onSurfaceVariant,
          ),
        ),
      ],
    );
  }
}
