import 'package:flutter/material.dart';
import 'package:ai_fitness_coach/shared/models/recommendation.dart';

class RecommendationCard extends StatelessWidget {
  final Recommendation recommendation;
  final VoidCallback? onSaveToPlan;
  final VoidCallback? onSkip;

  const RecommendationCard({
    super.key,
    required this.recommendation,
    this.onSaveToPlan,
    this.onSkip,
  });

  Color _typeColor() {
    switch (recommendation.type) {
      case RecommendationType.workout:
        return Colors.blue;
      case RecommendationType.nutrition:
        return Colors.green;
      case RecommendationType.recovery:
        return Colors.purple;
    }
  }

  IconData _typeIcon() {
    switch (recommendation.type) {
      case RecommendationType.workout:
        return Icons.fitness_center;
      case RecommendationType.nutrition:
        return Icons.restaurant;
      case RecommendationType.recovery:
        return Icons.favorite;
    }
  }

  String _statusLabel() {
    switch (recommendation.status) {
      case RecommendationStatus.suggested:
        return 'Suggested';
      case RecommendationStatus.accepted:
        return 'Saved to plan';
      case RecommendationStatus.inProgress:
        return 'In Progress';
      case RecommendationStatus.completed:
        return 'Completed';
      case RecommendationStatus.skipped:
        return 'Skipped';
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final color = _typeColor();

    return Card(
      margin: const EdgeInsets.only(top: 8),
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(12),
        side: BorderSide(color: color.withAlpha(50)),
      ),
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Icon(_typeIcon(), size: 18, color: color),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    recommendation.title,
                    style: theme.textTheme.titleSmall?.copyWith(
                      fontWeight: FontWeight.w600,
                    ),
                  ),
                ),
                Container(
                  padding:
                      const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                  decoration: BoxDecoration(
                    color: color.withAlpha(25),
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: Text(
                    _statusLabel(),
                    style: theme.textTheme.labelSmall?.copyWith(color: color),
                  ),
                ),
              ],
            ),
            if (recommendation.description.isNotEmpty) ...[
              const SizedBox(height: 8),
              Text(
                recommendation.description,
                style: theme.textTheme.bodySmall,
                maxLines: 3,
                overflow: TextOverflow.ellipsis,
              ),
            ],
            if (recommendation.status == RecommendationStatus.suggested) ...[
              const SizedBox(height: 8),
              Row(
                mainAxisAlignment: MainAxisAlignment.end,
                children: [
                  TextButton(
                    onPressed: onSkip,
                    child: const Text('Skip'),
                  ),
                  const SizedBox(width: 8),
                  FilledButton.icon(
                    onPressed: onSaveToPlan,
                    icon: const Icon(Icons.add, size: 16),
                    label: const Text('Save to plan'),
                    style: FilledButton.styleFrom(
                      backgroundColor: color,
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
