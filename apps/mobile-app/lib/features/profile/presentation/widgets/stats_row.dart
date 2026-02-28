import 'package:flutter/material.dart';

import '../../../../shared/models/user_profile.dart';

class StatsRow extends StatelessWidget {
  final UserProfile profile;

  const StatsRow({
    super.key,
    required this.profile,
  });

  String _formatMemberSince(DateTime date) {
    final months = [
      'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
      'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec',
    ];
    return '${months[date.month - 1]} ${date.year}';
  }

  @override
  Widget build(BuildContext context) {
    final colorScheme = Theme.of(context).colorScheme;

    return Container(
      margin: const EdgeInsets.symmetric(horizontal: 16),
      padding: const EdgeInsets.symmetric(vertical: 16),
      decoration: BoxDecoration(
        color: colorScheme.surfaceContainerLow,
        borderRadius: BorderRadius.circular(12),
      ),
      child: IntrinsicHeight(
        child: Row(
          children: [
            Expanded(
              child: _StatItem(
                value: '47',
                label: 'Total Workouts',
              ),
            ),
            VerticalDivider(
              color: colorScheme.outlineVariant,
              thickness: 1,
              indent: 4,
              endIndent: 4,
            ),
            Expanded(
              child: _StatItem(
                value: '12',
                label: 'Day Streak',
              ),
            ),
            VerticalDivider(
              color: colorScheme.outlineVariant,
              thickness: 1,
              indent: 4,
              endIndent: 4,
            ),
            Expanded(
              child: _StatItem(
                value: _formatMemberSince(profile.createdAt),
                label: 'Member Since',
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _StatItem extends StatelessWidget {
  final String value;
  final String label;

  const _StatItem({
    required this.value,
    required this.label,
  });

  @override
  Widget build(BuildContext context) {
    final textTheme = Theme.of(context).textTheme;
    final colorScheme = Theme.of(context).colorScheme;

    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        Text(
          value,
          style: textTheme.titleLarge?.copyWith(
            fontWeight: FontWeight.bold,
            color: colorScheme.primary,
          ),
        ),
        const SizedBox(height: 4),
        Text(
          label,
          style: textTheme.bodySmall?.copyWith(
            color: colorScheme.onSurfaceVariant,
          ),
          textAlign: TextAlign.center,
        ),
      ],
    );
  }
}
