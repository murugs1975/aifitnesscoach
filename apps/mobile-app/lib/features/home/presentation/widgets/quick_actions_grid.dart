import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

class QuickActionsGrid extends StatelessWidget {
  const QuickActionsGrid({super.key});

  @override
  Widget build(BuildContext context) {
    final actions = [
      _ActionItem(
        label: 'Log Workout',
        icon: Icons.add_circle_outline,
        onTap: () => context.goNamed('add-workout'),
      ),
      _ActionItem(
        label: 'Ask Coach',
        icon: Icons.chat_bubble_outline,
        onTap: () => context.goNamed('chat'),
      ),
      _ActionItem(
        label: 'View Progress',
        icon: Icons.trending_up,
        onTap: () => context.goNamed('progress'),
      ),
      _ActionItem(
        label: 'My Plans',
        icon: Icons.assignment_outlined,
        onTap: () => context.pushNamed('my-plans'),
      ),
    ];

    return GridView.count(
      crossAxisCount: 2,
      mainAxisSpacing: 12,
      crossAxisSpacing: 12,
      childAspectRatio: 2.5,
      shrinkWrap: true,
      physics: const NeverScrollableScrollPhysics(),
      children: actions
          .map((action) => _QuickActionCard(action: action))
          .toList(),
    );
  }
}

class _ActionItem {
  final String label;
  final IconData icon;
  final VoidCallback onTap;

  _ActionItem({
    required this.label,
    required this.icon,
    required this.onTap,
  });
}

class _QuickActionCard extends StatelessWidget {
  final _ActionItem action;

  const _QuickActionCard({required this.action});

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);

    return Card(
      child: InkWell(
        onTap: action.onTap,
        borderRadius: BorderRadius.circular(12),
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
          child: Row(
            children: [
              Icon(
                action.icon,
                size: 24,
                color: theme.colorScheme.primary,
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Text(
                  action.label,
                  style: theme.textTheme.bodyMedium?.copyWith(
                    fontWeight: FontWeight.w500,
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
