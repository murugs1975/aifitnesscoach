import 'package:flutter/material.dart';

import 'package:ai_fitness_coach/core/theme/app_theme.dart';

/// Displays the current workout streak with a fire icon.
/// An animated glow effect is shown when the streak exceeds 7 days.
class StreakCounterWidget extends StatefulWidget {
  final int currentStreak;
  final int longestStreak;

  const StreakCounterWidget({
    super.key,
    required this.currentStreak,
    this.longestStreak = 0,
  });

  @override
  State<StreakCounterWidget> createState() => _StreakCounterWidgetState();
}

class _StreakCounterWidgetState extends State<StreakCounterWidget>
    with SingleTickerProviderStateMixin {
  late final AnimationController _glowController;
  late final Animation<double> _glowAnimation;

  @override
  void initState() {
    super.initState();
    _glowController = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 1500),
    );
    _glowAnimation = Tween<double>(begin: 0.3, end: 1.0).animate(
      CurvedAnimation(parent: _glowController, curve: Curves.easeInOut),
    );

    if (widget.currentStreak > 7) {
      _glowController.repeat(reverse: true);
    }
  }

  @override
  void didUpdateWidget(covariant StreakCounterWidget oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (widget.currentStreak > 7 && !_glowController.isAnimating) {
      _glowController.repeat(reverse: true);
    } else if (widget.currentStreak <= 7 && _glowController.isAnimating) {
      _glowController.stop();
      _glowController.reset();
    }
  }

  @override
  void dispose() {
    _glowController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final hasGlow = widget.currentStreak > 7;

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Row(
          children: [
            // Fire icon with optional animated glow
            hasGlow
                ? AnimatedBuilder(
                    animation: _glowAnimation,
                    builder: (context, child) {
                      return Container(
                        decoration: BoxDecoration(
                          shape: BoxShape.circle,
                          boxShadow: [
                            BoxShadow(
                              color: Colors.orange
                                  .withAlpha((_glowAnimation.value * 150).toInt()),
                              blurRadius: 16 * _glowAnimation.value,
                              spreadRadius: 4 * _glowAnimation.value,
                            ),
                          ],
                        ),
                        child: child,
                      );
                    },
                    child: const Icon(
                      Icons.local_fire_department,
                      size: 48,
                      color: Colors.deepOrange,
                    ),
                  )
                : Icon(
                    Icons.local_fire_department,
                    size: 48,
                    color: widget.currentStreak > 0
                        ? Colors.deepOrange
                        : theme.colorScheme.outlineVariant,
                  ),
            const SizedBox(width: 16),
            // Streak info
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    crossAxisAlignment: CrossAxisAlignment.baseline,
                    textBaseline: TextBaseline.alphabetic,
                    children: [
                      Text(
                        '${widget.currentStreak}',
                        style: theme.textTheme.headlineLarge?.copyWith(
                          fontWeight: FontWeight.bold,
                          color: widget.currentStreak > 0
                              ? AppTheme.primaryColor
                              : theme.colorScheme.onSurfaceVariant,
                        ),
                      ),
                      const SizedBox(width: 4),
                      Text(
                        'day streak',
                        style: theme.textTheme.bodyMedium?.copyWith(
                          color: theme.colorScheme.onSurfaceVariant,
                        ),
                      ),
                    ],
                  ),
                  if (widget.longestStreak > 0) ...[
                    const SizedBox(height: 4),
                    Text(
                      'Longest: ${widget.longestStreak} days',
                      style: theme.textTheme.bodySmall?.copyWith(
                        color: theme.colorScheme.onSurfaceVariant,
                      ),
                    ),
                  ],
                ],
              ),
            ),
            // Motivational badge for active streaks
            if (widget.currentStreak > 0)
              Container(
                padding: const EdgeInsets.symmetric(
                  horizontal: 12,
                  vertical: 6,
                ),
                decoration: BoxDecoration(
                  color: AppTheme.secondaryColor.withAlpha(25),
                  borderRadius: BorderRadius.circular(20),
                ),
                child: Text(
                  _motivationalText(),
                  style: theme.textTheme.labelSmall?.copyWith(
                    color: AppTheme.secondaryColor,
                    fontWeight: FontWeight.w600,
                  ),
                ),
              ),
          ],
        ),
      ),
    );
  }

  String _motivationalText() {
    if (widget.currentStreak >= 30) return 'Unstoppable!';
    if (widget.currentStreak >= 14) return 'On fire!';
    if (widget.currentStreak >= 7) return 'Great work!';
    if (widget.currentStreak >= 3) return 'Keep going!';
    return 'Nice start!';
  }
}
