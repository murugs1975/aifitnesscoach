import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import 'package:ai_fitness_coach/shared/providers/repository_providers.dart';
import '../controllers/plans_controller.dart';
import '../widgets/plan_card.dart';
import '../widgets/nutrition_macros_display.dart';

class PlansPage extends ConsumerWidget {
  const PlansPage({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final workoutAsync = ref.watch(workoutPlanProvider);
    final nutritionAsync = ref.watch(nutritionPlanProvider);
    final recoveryAsync = ref.watch(recoveryPlanProvider);

    return Scaffold(
      appBar: AppBar(
        title: const Text('My Plans'),
        centerTitle: true,
      ),
      body: RefreshIndicator(
        onRefresh: () async {
          ref.invalidate(workoutPlanProvider);
          ref.invalidate(nutritionPlanProvider);
          ref.invalidate(recoveryPlanProvider);
        },
        child: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            // Workout Plan
            workoutAsync.when(
              loading: () => const _PlanLoadingCard(),
              error: (e, _) => _PlanErrorCard(
                label: 'Workout Plan',
                onRetry: () => ref.invalidate(workoutPlanProvider),
              ),
              data: (plan) {
                if (plan == null) {
                  return _EmptyPlanCard(
                    title: 'Workout Plan',
                    icon: Icons.fitness_center,
                    color: Colors.blue,
                    onAskCoach: () => context.goNamed('chat'),
                  );
                }
                return PlanCard(
                  title: plan.name,
                  icon: Icons.fitness_center,
                  color: Colors.blue,
                  status: plan.status,
                  description: plan.description,
                  onDelete: () async {
                    final repo = ref.read(planRepositoryProvider);
                    await repo.deleteWorkoutPlan();
                    ref.invalidate(workoutPlanProvider);
                  },
                  children: [
                    _DetailRow('Difficulty', plan.difficultyLevel),
                    _DetailRow('Duration', '${plan.durationWeeks} weeks'),
                    _DetailRow(
                        'Frequency', '${plan.workoutsPerWeek}x per week'),
                    if (plan.focusAreas.isNotEmpty)
                      _DetailRow('Focus', plan.focusAreas.join(', ')),
                    if (plan.equipmentRequired.isNotEmpty)
                      _DetailRow(
                          'Equipment', plan.equipmentRequired.join(', ')),
                  ],
                );
              },
            ),

            // Nutrition Plan
            nutritionAsync.when(
              loading: () => const _PlanLoadingCard(),
              error: (e, _) => _PlanErrorCard(
                label: 'Nutrition Plan',
                onRetry: () => ref.invalidate(nutritionPlanProvider),
              ),
              data: (plan) {
                if (plan == null) {
                  return _EmptyPlanCard(
                    title: 'Nutrition Plan',
                    icon: Icons.restaurant,
                    color: Colors.green,
                    onAskCoach: () => context.goNamed('chat'),
                  );
                }
                return PlanCard(
                  title: 'Nutrition Plan',
                  icon: Icons.restaurant,
                  color: Colors.green,
                  status: plan.status,
                  onDelete: () async {
                    final repo = ref.read(planRepositoryProvider);
                    await repo.deleteNutritionPlan();
                    ref.invalidate(nutritionPlanProvider);
                  },
                  children: [
                    NutritionMacrosDisplay(plan: plan),
                  ],
                );
              },
            ),

            // Recovery Plan
            recoveryAsync.when(
              loading: () => const _PlanLoadingCard(),
              error: (e, _) => _PlanErrorCard(
                label: 'Recovery Plan',
                onRetry: () => ref.invalidate(recoveryPlanProvider),
              ),
              data: (plan) {
                if (plan == null) {
                  return _EmptyPlanCard(
                    title: 'Recovery Plan',
                    icon: Icons.favorite,
                    color: Colors.purple,
                    onAskCoach: () => context.goNamed('chat'),
                  );
                }
                return PlanCard(
                  title: plan.name,
                  icon: Icons.favorite,
                  color: Colors.purple,
                  status: plan.status,
                  description: plan.description,
                  onDelete: () async {
                    final repo = ref.read(planRepositoryProvider);
                    await repo.deleteRecoveryPlan();
                    ref.invalidate(recoveryPlanProvider);
                  },
                  children: [
                    if (plan.focusAreas.isNotEmpty)
                      _DetailRow('Focus', plan.focusAreas.join(', ')),
                  ],
                );
              },
            ),
          ],
        ),
      ),
    );
  }
}

class _DetailRow extends StatelessWidget {
  final String label;
  final String value;

  const _DetailRow(this.label, this.value);

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 4),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Text(label, style: theme.textTheme.bodySmall),
          Text(value,
              style: theme.textTheme.bodySmall
                  ?.copyWith(fontWeight: FontWeight.w600)),
        ],
      ),
    );
  }
}

class _PlanLoadingCard extends StatelessWidget {
  const _PlanLoadingCard();

  @override
  Widget build(BuildContext context) {
    return const Card(
      margin: EdgeInsets.only(bottom: 16),
      child: Padding(
        padding: EdgeInsets.all(24),
        child: Center(child: CircularProgressIndicator()),
      ),
    );
  }
}

class _PlanErrorCard extends StatelessWidget {
  final String label;
  final VoidCallback onRetry;

  const _PlanErrorCard({required this.label, required this.onRetry});

  @override
  Widget build(BuildContext context) {
    return Card(
      margin: const EdgeInsets.only(bottom: 16),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          children: [
            Text('Failed to load $label'),
            const SizedBox(height: 8),
            TextButton(onPressed: onRetry, child: const Text('Retry')),
          ],
        ),
      ),
    );
  }
}

class _EmptyPlanCard extends StatelessWidget {
  final String title;
  final IconData icon;
  final Color color;
  final VoidCallback onAskCoach;

  const _EmptyPlanCard({
    required this.title,
    required this.icon,
    required this.color,
    required this.onAskCoach,
  });

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    return Card(
      margin: const EdgeInsets.only(bottom: 16),
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(16),
        side: BorderSide(color: color.withAlpha(50)),
      ),
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          children: [
            CircleAvatar(
              backgroundColor: color.withAlpha(25),
              radius: 24,
              child: Icon(icon, color: color),
            ),
            const SizedBox(height: 12),
            Text(title, style: theme.textTheme.titleSmall),
            const SizedBox(height: 4),
            Text(
              'Ask the AI coach to create a plan for you.',
              style: theme.textTheme.bodySmall?.copyWith(
                color: theme.colorScheme.onSurfaceVariant,
              ),
              textAlign: TextAlign.center,
            ),
            const SizedBox(height: 12),
            FilledButton.icon(
              onPressed: onAskCoach,
              icon: const Icon(Icons.chat, size: 16),
              label: const Text('Ask Coach'),
              style: FilledButton.styleFrom(backgroundColor: color),
            ),
          ],
        ),
      ),
    );
  }
}
