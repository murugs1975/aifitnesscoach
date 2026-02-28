import 'package:flutter/material.dart';

import 'package:ai_fitness_coach/core/theme/app_theme.dart';

import '../../data/models/achievement.dart';

/// Circular badge for an achievement. Unlocked badges are shown in color with
/// an optional glow effect. Locked badges appear in grayscale with a lock overlay.
/// Tapping a badge shows a dialog with its description.
class AchievementBadge extends StatelessWidget {
  final Achievement achievement;
  final double size;

  const AchievementBadge({
    super.key,
    required this.achievement,
    this.size = 72,
  });

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);

    return GestureDetector(
      onTap: () => _showAchievementDialog(context),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          // Badge circle
          Container(
            width: size,
            height: size,
            decoration: BoxDecoration(
              shape: BoxShape.circle,
              color: achievement.isUnlocked
                  ? _categoryColor().withAlpha(25)
                  : theme.colorScheme.surfaceContainerHighest,
              border: Border.all(
                color: achievement.isUnlocked
                    ? _categoryColor()
                    : theme.colorScheme.outlineVariant,
                width: 2,
              ),
              boxShadow: achievement.isUnlocked
                  ? [
                      BoxShadow(
                        color: _categoryColor().withAlpha(64),
                        blurRadius: 12,
                        spreadRadius: 1,
                      ),
                    ]
                  : null,
            ),
            child: Stack(
              alignment: Alignment.center,
              children: [
                // Icon
                Icon(
                  achievement.iconData,
                  size: size * 0.4,
                  color: achievement.isUnlocked
                      ? _categoryColor()
                      : theme.colorScheme.outlineVariant,
                ),
                // Lock overlay for locked achievements
                if (!achievement.isUnlocked)
                  Positioned(
                    bottom: 4,
                    right: 4,
                    child: Container(
                      padding: const EdgeInsets.all(2),
                      decoration: BoxDecoration(
                        color: theme.colorScheme.surface,
                        shape: BoxShape.circle,
                      ),
                      child: Icon(
                        Icons.lock,
                        size: size * 0.18,
                        color: theme.colorScheme.outlineVariant,
                      ),
                    ),
                  ),
              ],
            ),
          ),
          const SizedBox(height: 6),
          // Title
          SizedBox(
            width: size + 12,
            child: Text(
              achievement.title,
              style: theme.textTheme.labelSmall?.copyWith(
                fontWeight: achievement.isUnlocked
                    ? FontWeight.w600
                    : FontWeight.normal,
                color: achievement.isUnlocked
                    ? theme.colorScheme.onSurface
                    : theme.colorScheme.onSurfaceVariant,
              ),
              textAlign: TextAlign.center,
              maxLines: 2,
              overflow: TextOverflow.ellipsis,
            ),
          ),
        ],
      ),
    );
  }

  Color _categoryColor() {
    return switch (achievement.category) {
      AchievementCategory.workout => AppTheme.primaryColor,
      AchievementCategory.consistency => Colors.deepOrange,
      AchievementCategory.health => AppTheme.secondaryColor,
      AchievementCategory.milestone => const Color(0xFF8B5CF6),
    };
  }

  void _showAchievementDialog(BuildContext context) {
    final theme = Theme.of(context);

    showDialog(
      context: context,
      builder: (context) => AlertDialog(
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(20),
        ),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Container(
              width: 80,
              height: 80,
              decoration: BoxDecoration(
                shape: BoxShape.circle,
                color: achievement.isUnlocked
                    ? _categoryColor().withAlpha(25)
                    : theme.colorScheme.surfaceContainerHighest,
                border: Border.all(
                  color: achievement.isUnlocked
                      ? _categoryColor()
                      : theme.colorScheme.outlineVariant,
                  width: 2,
                ),
              ),
              child: Icon(
                achievement.iconData,
                size: 36,
                color: achievement.isUnlocked
                    ? _categoryColor()
                    : theme.colorScheme.outlineVariant,
              ),
            ),
            const SizedBox(height: 16),
            Text(
              achievement.title,
              style: theme.textTheme.titleMedium?.copyWith(
                fontWeight: FontWeight.bold,
              ),
              textAlign: TextAlign.center,
            ),
            const SizedBox(height: 8),
            Text(
              achievement.description,
              style: theme.textTheme.bodyMedium?.copyWith(
                color: theme.colorScheme.onSurfaceVariant,
              ),
              textAlign: TextAlign.center,
            ),
            const SizedBox(height: 8),
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 4),
              decoration: BoxDecoration(
                color: achievement.isUnlocked
                    ? AppTheme.successColor.withAlpha(25)
                    : theme.colorScheme.surfaceContainerHighest,
                borderRadius: BorderRadius.circular(12),
              ),
              child: Text(
                achievement.isUnlocked ? 'Unlocked' : 'Locked',
                style: theme.textTheme.labelMedium?.copyWith(
                  color: achievement.isUnlocked
                      ? AppTheme.successColor
                      : theme.colorScheme.onSurfaceVariant,
                  fontWeight: FontWeight.w600,
                ),
              ),
            ),
          ],
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(),
            child: const Text('Close'),
          ),
        ],
      ),
    );
  }
}
