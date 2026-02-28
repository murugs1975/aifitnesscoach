import 'package:flutter/material.dart';
import 'package:ai_fitness_coach/shared/models/user_profile.dart';

class HeaderWidget extends StatelessWidget {
  final UserProfile? user;

  const HeaderWidget({super.key, this.user});

  String _getGreeting() {
    final hour = DateTime.now().hour;
    if (hour < 12) {
      return 'Good morning,';
    } else if (hour < 17) {
      return 'Good afternoon,';
    } else {
      return 'Good evening,';
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);

    return Row(
      children: [
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                _getGreeting(),
                style: theme.textTheme.bodyLarge?.copyWith(
                  color: theme.colorScheme.onSurface.withOpacity(0.7),
                ),
              ),
              Text(
                user?.displayName ?? 'Fitness Enthusiast',
                style: theme.textTheme.headlineSmall?.copyWith(
                  fontWeight: FontWeight.bold,
                ),
              ),
            ],
          ),
        ),
        CircleAvatar(
          radius: 24,
          backgroundColor: theme.colorScheme.primaryContainer,
          child: user?.displayName != null && user!.displayName!.isNotEmpty
              ? Text(
                  user!.displayName![0].toUpperCase(),
                  style: theme.textTheme.titleLarge?.copyWith(
                    color: theme.colorScheme.onPrimaryContainer,
                    fontWeight: FontWeight.bold,
                  ),
                )
              : Icon(
                  Icons.person,
                  size: 28,
                  color: theme.colorScheme.onPrimaryContainer,
                ),
        ),
      ],
    );
  }
}
