import 'package:flutter/material.dart';
import 'package:ai_fitness_coach/shared/models/plan.dart';

class NutritionMacrosDisplay extends StatelessWidget {
  final NutritionPlan plan;

  const NutritionMacrosDisplay({super.key, required this.plan});

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);

    return Padding(
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          if (plan.dailyCalories != null)
            _MacroRow(
              label: 'Daily Calories',
              value: '${plan.dailyCalories} kcal',
              color: Colors.orange,
              progress: 1.0,
            ),
          if (plan.proteinGrams != null)
            _MacroRow(
              label: 'Protein',
              value: '${plan.proteinGrams}g',
              color: Colors.red,
              progress: _macroPercent(plan.proteinGrams, plan.dailyCalories, 4),
            ),
          if (plan.carbGrams != null)
            _MacroRow(
              label: 'Carbs',
              value: '${plan.carbGrams}g',
              color: Colors.blue,
              progress: _macroPercent(plan.carbGrams, plan.dailyCalories, 4),
            ),
          if (plan.fatGrams != null)
            _MacroRow(
              label: 'Fat',
              value: '${plan.fatGrams}g',
              color: Colors.green,
              progress: _macroPercent(plan.fatGrams, plan.dailyCalories, 9),
            ),
        ],
      ),
    );
  }

  double _macroPercent(int? grams, int? totalCal, int calPerGram) {
    if (grams == null || totalCal == null || totalCal == 0) return 0;
    return ((grams * calPerGram) / totalCal).clamp(0.0, 1.0);
  }
}

class _MacroRow extends StatelessWidget {
  final String label;
  final String value;
  final Color color;
  final double progress;

  const _MacroRow({
    required this.label,
    required this.value,
    required this.color,
    required this.progress,
  });

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);

    return Padding(
      padding: const EdgeInsets.only(bottom: 8),
      child: Column(
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(label, style: theme.textTheme.bodySmall),
              Text(value,
                  style: theme.textTheme.bodySmall
                      ?.copyWith(fontWeight: FontWeight.w600)),
            ],
          ),
          const SizedBox(height: 4),
          ClipRRect(
            borderRadius: BorderRadius.circular(4),
            child: LinearProgressIndicator(
              value: progress,
              minHeight: 6,
              backgroundColor: color.withAlpha(30),
              color: color,
            ),
          ),
        ],
      ),
    );
  }
}
