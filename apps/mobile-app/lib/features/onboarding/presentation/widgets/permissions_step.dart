import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:ai_fitness_coach/shared/models/user_profile.dart';
import '../controllers/onboarding_controller.dart';

class PermissionsStep extends ConsumerWidget {
  const PermissionsStep({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final theme = Theme.of(context);
    final controller = ref.read(onboardingControllerProvider.notifier);
    final state = ref.watch(onboardingControllerProvider);
    final data = state.data;

    return SingleChildScrollView(
      padding: const EdgeInsets.all(24.0),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'Almost there!',
            style: theme.textTheme.headlineMedium?.copyWith(
              fontWeight: FontWeight.bold,
            ),
          ),
          const SizedBox(height: 8),
          Text(
            'Set up notifications to stay on track',
            style: theme.textTheme.bodyLarge?.copyWith(
              color: theme.colorScheme.onSurfaceVariant,
            ),
          ),
          const SizedBox(height: 32),
          Card(
            elevation: 0,
            shape: RoundedRectangleBorder(
              borderRadius: BorderRadius.circular(12),
              side: BorderSide(
                color: theme.colorScheme.outlineVariant,
              ),
            ),
            child: Column(
              children: [
                SwitchListTile(
                  title: const Text('Enable Notifications'),
                  subtitle: const Text(
                    'Get workout reminders, daily check-ins, and progress updates',
                  ),
                  value: data.notificationsEnabled,
                  onChanged: (value) {
                    controller.updateData(
                      (data) => data.copyWith(notificationsEnabled: value),
                    );
                  },
                ),
              ],
            ),
          ),
          const SizedBox(height: 24),
          Card(
            elevation: 0,
            shape: RoundedRectangleBorder(
              borderRadius: BorderRadius.circular(12),
              side: BorderSide(
                color: theme.colorScheme.outlineVariant,
              ),
            ),
            child: Padding(
              padding: const EdgeInsets.all(16.0),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Icon(
                        Icons.summarize,
                        color: theme.colorScheme.primary,
                      ),
                      const SizedBox(width: 12),
                      Text(
                        'Here\'s your plan:',
                        style: theme.textTheme.titleLarge?.copyWith(
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 16),
                  if (data.focusAreas.isNotEmpty)
                    ListTile(
                      leading: Icon(
                        Icons.flag,
                        color: theme.colorScheme.secondary,
                      ),
                      title: const Text('Goal'),
                      subtitle: Text(data.focusAreas.join(', ')),
                      contentPadding: EdgeInsets.zero,
                    ),
                  ListTile(
                    leading: Icon(
                      Icons.calendar_today,
                      color: theme.colorScheme.secondary,
                    ),
                    title: const Text('Workouts'),
                    subtitle: Text(
                      '${data.weeklyWorkouts} per week, ${data.workoutDurationMinutes}min each',
                    ),
                    contentPadding: EdgeInsets.zero,
                  ),
                  ListTile(
                    leading: Icon(
                      Icons.track_changes,
                      color: theme.colorScheme.secondary,
                    ),
                    title: const Text('Tracking'),
                    subtitle: Text(
                      data.dataMode == DataMode.defaultMode
                          ? 'Automatic (Recommended)'
                          : 'Manual',
                    ),
                    contentPadding: EdgeInsets.zero,
                  ),
                  if (data.targetWeight != null)
                    ListTile(
                      leading: Icon(
                        Icons.trending_down,
                        color: theme.colorScheme.secondary,
                      ),
                      title: const Text('Target Weight'),
                      subtitle: Text('${data.targetWeight} kg'),
                      contentPadding: EdgeInsets.zero,
                    ),
                  if (data.fitnessExperience.isNotEmpty)
                    ListTile(
                      leading: Icon(
                        Icons.stars,
                        color: theme.colorScheme.secondary,
                      ),
                      title: const Text('Experience Level'),
                      subtitle: Text(
                        data.fitnessExperience[0].toUpperCase() +
                            data.fitnessExperience.substring(1),
                      ),
                      contentPadding: EdgeInsets.zero,
                    ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}
