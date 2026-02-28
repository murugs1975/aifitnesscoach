import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:ai_fitness_coach/core/theme/app_theme.dart';
import 'package:ai_fitness_coach/shared/widgets/loading_shimmer.dart';
import 'package:ai_fitness_coach/shared/widgets/error_view.dart';
import 'package:ai_fitness_coach/features/plans/presentation/controllers/plans_controller.dart';
import 'package:ai_fitness_coach/features/plans/presentation/widgets/nutrition_macros_display.dart';

class NutritionTab extends ConsumerWidget {
  const NutritionTab({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final nutritionAsync = ref.watch(nutritionPlanProvider);
    final theme = Theme.of(context);

    return SingleChildScrollView(
      padding: const EdgeInsets.all(16),
      child: nutritionAsync.when(
        loading: () => const ShimmerList(itemCount: 3),
        error: (error, _) => ErrorView(
          message: error.toString(),
          onRetry: () => ref.invalidate(nutritionPlanProvider),
        ),
        data: (plan) {
          if (plan == null) {
            return SizedBox(
              height: 300,
              child: Center(
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Icon(
                      Icons.restaurant_outlined,
                      size: 64,
                      color: theme.colorScheme.outlineVariant,
                    ),
                    const SizedBox(height: 16),
                    Text(
                      'No nutrition plan yet',
                      style: theme.textTheme.titleMedium?.copyWith(
                        color: theme.colorScheme.onSurfaceVariant,
                      ),
                    ),
                    const SizedBox(height: 4),
                    Text(
                      'Ask the AI coach to create a nutrition plan.',
                      style: theme.textTheme.bodySmall?.copyWith(
                        color: theme.colorScheme.onSurfaceVariant,
                      ),
                    ),
                  ],
                ),
              ),
            );
          }

          return Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              // Daily Calorie Goal card
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          Icon(Icons.local_fire_department,
                              color: Colors.orange, size: 20),
                          const SizedBox(width: 8),
                          Text('Daily Goal',
                              style: theme.textTheme.titleSmall),
                        ],
                      ),
                      const SizedBox(height: 12),
                      if (plan.dailyCalories != null)
                        Center(
                          child: Column(
                            children: [
                              Text(
                                '${plan.dailyCalories}',
                                style: theme.textTheme.headlineLarge?.copyWith(
                                  fontWeight: FontWeight.bold,
                                  color: AppTheme.primaryColor,
                                ),
                              ),
                              Text('kcal / day',
                                  style: theme.textTheme.bodySmall),
                            ],
                          ),
                        ),
                    ],
                  ),
                ),
              ),

              const SizedBox(height: 16),

              // Macro Breakdown card
              Card(
                child: Padding(
                  padding: const EdgeInsets.symmetric(vertical: 12),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Padding(
                        padding: const EdgeInsets.symmetric(horizontal: 16),
                        child: Row(
                          children: [
                            Icon(Icons.pie_chart_outline,
                                color: AppTheme.primaryColor, size: 20),
                            const SizedBox(width: 8),
                            Text('Macro Breakdown',
                                style: theme.textTheme.titleSmall),
                          ],
                        ),
                      ),
                      const SizedBox(height: 8),
                      NutritionMacrosDisplay(plan: plan),
                    ],
                  ),
                ),
              ),

              const SizedBox(height: 16),

              // Status
              Card(
                child: ListTile(
                  leading: CircleAvatar(
                    backgroundColor: Colors.green.withAlpha(25),
                    child:
                        const Icon(Icons.check_circle, color: Colors.green),
                  ),
                  title: const Text('Plan Status'),
                  subtitle: Text(plan.status.toUpperCase()),
                ),
              ),
            ],
          );
        },
      ),
    );
  }
}
