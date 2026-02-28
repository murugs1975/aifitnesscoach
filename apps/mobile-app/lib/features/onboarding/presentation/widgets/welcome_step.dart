import 'package:flutter/material.dart';

class WelcomeStep extends StatelessWidget {
  const WelcomeStep({super.key});

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final primaryColor = theme.colorScheme.primary;

    return SingleChildScrollView(
      padding: const EdgeInsets.all(24.0),
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          const SizedBox(height: 40),
          Icon(
            Icons.fitness_center,
            size: 80,
            color: primaryColor,
          ),
          const SizedBox(height: 24),
          Text(
            'AI Fitness Coach',
            style: theme.textTheme.headlineLarge?.copyWith(
              fontWeight: FontWeight.bold,
            ),
          ),
          const SizedBox(height: 12),
          Text(
            'Your personalized fitness journey starts here',
            style: theme.textTheme.bodyLarge?.copyWith(
              color: theme.colorScheme.onSurfaceVariant,
            ),
            textAlign: TextAlign.center,
          ),
          const SizedBox(height: 40),
          _BenefitRow(
            icon: Icons.auto_awesome,
            text: 'AI-powered workout plans tailored to you',
            color: primaryColor,
          ),
          const SizedBox(height: 20),
          _BenefitRow(
            icon: Icons.monitor_heart,
            text: 'Track health metrics from your devices',
            color: primaryColor,
          ),
          const SizedBox(height: 20),
          _BenefitRow(
            icon: Icons.chat,
            text: 'Chat with your personal AI coach anytime',
            color: primaryColor,
          ),
          const SizedBox(height: 40),
        ],
      ),
    );
  }
}

class _BenefitRow extends StatelessWidget {
  final IconData icon;
  final String text;
  final Color color;

  const _BenefitRow({
    required this.icon,
    required this.text,
    required this.color,
  });

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);

    return Row(
      children: [
        CircleAvatar(
          backgroundColor: color,
          child: Icon(
            icon,
            color: Colors.white,
          ),
        ),
        const SizedBox(width: 16),
        Expanded(
          child: Text(
            text,
            style: theme.textTheme.bodyLarge,
          ),
        ),
      ],
    );
  }
}
