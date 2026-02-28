import 'package:flutter/material.dart';

import 'package:ai_fitness_coach/core/theme/app_theme.dart';

/// A card with a circular progress indicator showing label, current/target values,
/// and a percentage. Color adapts based on progress level.
class ProgressCard extends StatelessWidget {
  final String label;
  final String currentValue;
  final String targetValue;
  final double progress; // 0.0 to 1.0
  final IconData? icon;

  const ProgressCard({
    super.key,
    required this.label,
    required this.currentValue,
    required this.targetValue,
    required this.progress,
    this.icon,
  });

  Color _progressColor() {
    if (progress < 0.5) return AppTheme.errorColor;
    if (progress < 0.8) return AppTheme.warningColor;
    return AppTheme.successColor;
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final color = _progressColor();
    final percentage = (progress * 100).clamp(0, 100).toInt();

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            // Circular progress
            SizedBox(
              width: 80,
              height: 80,
              child: Stack(
                fit: StackFit.expand,
                children: [
                  CircularProgressIndicator(
                    value: progress.clamp(0.0, 1.0),
                    strokeWidth: 8,
                    backgroundColor:
                        theme.colorScheme.surfaceContainerHighest,
                    valueColor: AlwaysStoppedAnimation<Color>(color),
                    strokeCap: StrokeCap.round,
                  ),
                  Center(
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        if (icon != null)
                          Icon(icon, size: 16, color: color),
                        Text(
                          '$percentage%',
                          style: theme.textTheme.titleSmall?.copyWith(
                            fontWeight: FontWeight.bold,
                            color: color,
                          ),
                        ),
                      ],
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 12),
            // Label
            Text(
              label,
              style: theme.textTheme.bodyMedium?.copyWith(
                fontWeight: FontWeight.w600,
              ),
              textAlign: TextAlign.center,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
            ),
            const SizedBox(height: 4),
            // Current / Target
            Text(
              '$currentValue / $targetValue',
              style: theme.textTheme.bodySmall?.copyWith(
                color: theme.colorScheme.onSurfaceVariant,
              ),
              textAlign: TextAlign.center,
            ),
          ],
        ),
      ),
    );
  }
}
