import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:uuid/uuid.dart';

import 'package:ai_fitness_coach/core/theme/app_theme.dart';
import 'package:ai_fitness_coach/shared/models/health_metric.dart';
import 'package:ai_fitness_coach/shared/providers/repository_providers.dart';
import 'package:ai_fitness_coach/shared/widgets/error_view.dart';
import 'package:ai_fitness_coach/shared/widgets/loading_shimmer.dart';

import '../controllers/progress_controller.dart';
import '../widgets/weight_chart.dart';

/// Weight tab showing a line chart of weight over time, summary cards,
/// and a FAB to log new weight entries.
class WeightTab extends ConsumerWidget {
  const WeightTab({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final progressAsync = ref.watch(progressDataProvider);

    return progressAsync.when(
      loading: () => const SingleChildScrollView(
        padding: EdgeInsets.all(16),
        child: ShimmerList(itemCount: 3),
      ),
      error: (error, stack) => ErrorView(
        message: error.toString(),
        onRetry: () => ref.invalidate(progressDataProvider),
      ),
      data: (progress) {
        final weightHistory = progress.weightHistory;
        final goalProgress = progress.goalProgress;

        final startingWeight =
            weightHistory.isNotEmpty ? weightHistory.first.value : null;
        final currentWeight = goalProgress.currentWeight;
        final targetWeight = goalProgress.targetWeight;

        return Stack(
          children: [
            SingleChildScrollView(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  // Weight summary cards
                  Row(
                    children: [
                      Expanded(
                        child: _WeightInfoCard(
                          label: 'Current',
                          value: currentWeight != null
                              ? '${currentWeight.toStringAsFixed(1)} kg'
                              : '--',
                          color: AppTheme.primaryColor,
                        ),
                      ),
                      const SizedBox(width: 8),
                      Expanded(
                        child: _WeightInfoCard(
                          label: 'Starting',
                          value: startingWeight != null
                              ? '${startingWeight.toStringAsFixed(1)} kg'
                              : '--',
                          color: AppTheme.infoColor,
                        ),
                      ),
                      const SizedBox(width: 8),
                      Expanded(
                        child: _WeightInfoCard(
                          label: 'Target',
                          value: targetWeight != null
                              ? '${targetWeight.toStringAsFixed(1)} kg'
                              : '--',
                          color: AppTheme.secondaryColor,
                        ),
                      ),
                    ],
                  ),

                  // Weight change summary
                  if (startingWeight != null && currentWeight != null) ...[
                    const SizedBox(height: 12),
                    _WeightChangeCard(
                      startingWeight: startingWeight,
                      currentWeight: currentWeight,
                      targetWeight: targetWeight,
                    ),
                  ],

                  const SizedBox(height: 24),

                  // Chart title
                  Text(
                    'Weight Trend',
                    style: Theme.of(context).textTheme.titleMedium?.copyWith(
                          fontWeight: FontWeight.bold,
                        ),
                  ),
                  const SizedBox(height: 12),

                  // Weight line chart
                  WeightChart(
                    weightData: weightHistory,
                    targetWeight: targetWeight,
                  ),

                  const SizedBox(height: 80), // Space for FAB
                ],
              ),
            ),

            // Log Weight FAB
            Positioned(
              bottom: 16,
              right: 16,
              child: FloatingActionButton.extended(
                onPressed: () => _showLogWeightDialog(context, ref),
                icon: const Icon(Icons.add),
                label: const Text('Log Weight'),
                backgroundColor: AppTheme.primaryColor,
                foregroundColor: Colors.white,
              ),
            ),
          ],
        );
      },
    );
  }

  void _showLogWeightDialog(BuildContext context, WidgetRef ref) {
    final controller = TextEditingController();
    final formKey = GlobalKey<FormState>();

    showDialog(
      context: context,
      builder: (context) => AlertDialog(
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(20),
        ),
        title: const Text('Log Weight'),
        content: Form(
          key: formKey,
          child: TextFormField(
            controller: controller,
            keyboardType: const TextInputType.numberWithOptions(decimal: true),
            decoration: const InputDecoration(
              labelText: 'Weight (kg)',
              hintText: 'e.g., 72.5',
              suffixText: 'kg',
            ),
            validator: (value) {
              if (value == null || value.isEmpty) return 'Please enter a weight';
              final parsed = double.tryParse(value);
              if (parsed == null || parsed <= 0 || parsed > 500) {
                return 'Please enter a valid weight';
              }
              return null;
            },
            autofocus: true,
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () async {
              if (formKey.currentState?.validate() ?? false) {
                final weight = double.parse(controller.text);
                final healthRepo = ref.read(healthRepositoryProvider);

                final metric = HealthMetric(
                  id: const Uuid().v4(),
                  type: HealthMetricType.weight,
                  value: weight,
                  unit: 'kg',
                  timestamp: DateTime.now(),
                  source: 'manual',
                );

                await healthRepo.addMetric(metric);
                ref.invalidate(progressDataProvider);

                if (context.mounted) {
                  Navigator.of(context).pop();
                  ScaffoldMessenger.of(context).showSnackBar(
                    SnackBar(
                      content: Text(
                        'Weight logged: ${weight.toStringAsFixed(1)} kg',
                      ),
                    ),
                  );
                }
              }
            },
            child: const Text('Save'),
          ),
        ],
      ),
    );
  }
}

class _WeightInfoCard extends StatelessWidget {
  final String label;
  final String value;
  final Color color;

  const _WeightInfoCard({
    required this.label,
    required this.value,
    required this.color,
  });

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);

    return Card(
      child: Padding(
        padding: const EdgeInsets.symmetric(vertical: 16, horizontal: 12),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(
              label,
              style: theme.textTheme.bodySmall?.copyWith(
                color: theme.colorScheme.onSurfaceVariant,
              ),
            ),
            const SizedBox(height: 4),
            Text(
              value,
              style: theme.textTheme.titleMedium?.copyWith(
                fontWeight: FontWeight.bold,
                color: color,
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _WeightChangeCard extends StatelessWidget {
  final double startingWeight;
  final double currentWeight;
  final double? targetWeight;

  const _WeightChangeCard({
    required this.startingWeight,
    required this.currentWeight,
    this.targetWeight,
  });

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final change = currentWeight - startingWeight;
    final isLoss = change < 0;
    final changeColor = isLoss ? AppTheme.successColor : AppTheme.warningColor;
    final changeIcon = isLoss ? Icons.trending_down : Icons.trending_up;

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Row(
          children: [
            Icon(changeIcon, color: changeColor, size: 28),
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    '${isLoss ? "" : "+"}${change.toStringAsFixed(1)} kg',
                    style: theme.textTheme.titleMedium?.copyWith(
                      fontWeight: FontWeight.bold,
                      color: changeColor,
                    ),
                  ),
                  Text(
                    'since starting weight',
                    style: theme.textTheme.bodySmall?.copyWith(
                      color: theme.colorScheme.onSurfaceVariant,
                    ),
                  ),
                ],
              ),
            ),
            if (targetWeight != null) ...[
              Column(
                crossAxisAlignment: CrossAxisAlignment.end,
                children: [
                  Text(
                    '${(currentWeight - targetWeight!).abs().toStringAsFixed(1)} kg',
                    style: theme.textTheme.titleSmall?.copyWith(
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                  Text(
                    'to target',
                    style: theme.textTheme.bodySmall?.copyWith(
                      color: theme.colorScheme.onSurfaceVariant,
                    ),
                  ),
                ],
              ),
            ],
          ],
        ),
      ),
    );
  }
}
