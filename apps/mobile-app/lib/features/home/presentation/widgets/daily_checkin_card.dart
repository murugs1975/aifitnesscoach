import 'package:flutter/material.dart';
import '../../data/models/mood_log.dart';

class DailyCheckInCard extends StatelessWidget {
  final Function(MoodType) onMoodSelected;

  const DailyCheckInCard({
    super.key,
    required this.onMoodSelected,
  });

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16.0),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'How are you feeling today?',
              style: theme.textTheme.titleMedium,
            ),
            const SizedBox(height: 12),
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceAround,
              children: MoodType.values.map((mood) {
                return Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    IconButton(
                      onPressed: () => onMoodSelected(mood),
                      icon: Icon(
                        mood.icon,
                        size: 32,
                      ),
                      color: theme.colorScheme.primary,
                    ),
                    Text(
                      mood.label,
                      style: theme.textTheme.bodySmall,
                    ),
                  ],
                );
              }).toList(),
            ),
          ],
        ),
      ),
    );
  }
}
