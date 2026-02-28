import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:ai_fitness_coach/core/theme/app_theme.dart';
import 'package:ai_fitness_coach/shared/widgets/error_view.dart';
import 'package:ai_fitness_coach/shared/widgets/loading_shimmer.dart';

import '../../data/models/progress_data.dart';
import '../controllers/progress_controller.dart';
import '../widgets/achievement_badge.dart';
import '../widgets/progress_card.dart';
import '../widgets/streak_counter_widget.dart';

/// Overview tab showing goal progress, streak, achievements, and summary stats.
class OverviewTab extends ConsumerWidget {
  const OverviewTab({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final progressAsync = ref.watch(progressDataProvider);
    final achievementsAsync = ref.watch(achievementsProvider);

    return progressAsync.when(
      loading: () => const SingleChildScrollView(
        padding: EdgeInsets.all(16),
        child: ShimmerList(itemCount: 4),
      ),
      error: (error, stack) => ErrorView(
        message: error.toString(),
        onRetry: () => ref.invalidate(progressDataProvider),
      ),
      data: (progress) => SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // --- Goal Progress Cards ---
            _SectionTitle(title: 'Goal Progress'),
            const SizedBox(height: 8),
            Row(
              children: [
                Expanded(
                  child: ProgressCard(
                    label: 'Weekly Workouts',
                    currentValue:
                        '${progress.goalProgress.weeklyWorkoutsActual}',
                    targetValue:
                        '${progress.goalProgress.weeklyWorkoutsTarget}',
                    progress: progress.goalProgress.weeklyWorkoutsProgress,
                    icon: Icons.fitness_center,
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: ProgressCard(
                    label: 'Daily Steps',
                    currentValue: _formatNumber(
                        progress.goalProgress.dailyStepsActual),
                    targetValue: _formatNumber(
                        progress.goalProgress.dailyStepsTarget),
                    progress: progress.goalProgress.dailyStepsProgress,
                    icon: Icons.directions_walk,
                  ),
                ),
              ],
            ),

            const SizedBox(height: 24),

            // --- Current Streak ---
            _SectionTitle(title: 'Current Streak'),
            const SizedBox(height: 8),
            StreakCounterWidget(
              currentStreak: progress.currentStreak,
              longestStreak: progress.longestStreak,
            ),

            const SizedBox(height: 24),

            // --- Summary Stats Row ---
            _SectionTitle(title: 'Summary (Last 90 Days)'),
            const SizedBox(height: 8),
            _SummaryStatsRow(progress: progress),

            const SizedBox(height: 24),

            // --- Achievement Badges ---
            _SectionTitle(title: 'Achievements'),
            const SizedBox(height: 8),
            achievementsAsync.when(
              data: (achievements) => _AchievementGrid(
                achievements: achievements,
              ),
              loading: () => const ShimmerList(itemCount: 1),
              error: (error, _) => Text(
                'Could not load achievements',
                style: Theme.of(context).textTheme.bodyMedium,
              ),
            ),

            const SizedBox(height: 24),
          ],
        ),
      ),
    );
  }

  String _formatNumber(int number) {
    if (number >= 1000) {
      return '${(number / 1000).toStringAsFixed(1)}k';
    }
    return number.toString();
  }
}

class _SectionTitle extends StatelessWidget {
  final String title;

  const _SectionTitle({required this.title});

  @override
  Widget build(BuildContext context) {
    return Text(
      title,
      style: Theme.of(context).textTheme.titleMedium?.copyWith(
            fontWeight: FontWeight.bold,
          ),
    );
  }
}

class _SummaryStatsRow extends StatelessWidget {
  final ProgressData progress;

  const _SummaryStatsRow({required this.progress});

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);

    return Card(
      child: Padding(
        padding: const EdgeInsets.symmetric(vertical: 20, horizontal: 8),
        child: Row(
          mainAxisAlignment: MainAxisAlignment.spaceEvenly,
          children: [
            _StatItem(
              icon: Icons.fitness_center,
              value: '${progress.totalWorkouts}',
              label: 'Workouts',
              color: AppTheme.primaryColor,
            ),
            Container(
              width: 1,
              height: 40,
              color: theme.colorScheme.outlineVariant,
            ),
            _StatItem(
              icon: Icons.timer,
              value: progress.totalHours.toStringAsFixed(1),
              label: 'Hours',
              color: AppTheme.secondaryColor,
            ),
            Container(
              width: 1,
              height: 40,
              color: theme.colorScheme.outlineVariant,
            ),
            _StatItem(
              icon: Icons.local_fire_department,
              value: _formatCalories(progress.totalCalories),
              label: 'Calories',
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

class _StatItem extends StatelessWidget {
  final IconData icon;
  final String value;
  final String label;
  final Color color;

  const _StatItem({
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
        Icon(icon, size: 24, color: color),
        const SizedBox(height: 8),
        Text(
          value,
          style: theme.textTheme.titleLarge?.copyWith(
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

class _AchievementGrid extends StatelessWidget {
  final List achievements;

  const _AchievementGrid({required this.achievements});

  @override
  Widget build(BuildContext context) {
    // Sort: unlocked first, then locked.
    final sorted = List.of(achievements)
      ..sort((a, b) {
        if (a.isUnlocked == b.isUnlocked) return 0;
        return a.isUnlocked ? -1 : 1;
      });

    return GridView.builder(
      shrinkWrap: true,
      physics: const NeverScrollableScrollPhysics(),
      gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
        crossAxisCount: 4,
        childAspectRatio: 0.75,
        crossAxisSpacing: 8,
        mainAxisSpacing: 12,
      ),
      itemCount: sorted.length,
      itemBuilder: (context, index) {
        return AchievementBadge(achievement: sorted[index]);
      },
    );
  }
}
