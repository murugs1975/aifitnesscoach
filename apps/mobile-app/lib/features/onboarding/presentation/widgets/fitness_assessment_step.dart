import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../controllers/onboarding_controller.dart';

class FitnessAssessmentStep extends ConsumerWidget {
  const FitnessAssessmentStep({super.key});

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
            'Your fitness level',
            style: theme.textTheme.headlineMedium?.copyWith(
              fontWeight: FontWeight.bold,
            ),
          ),
          const SizedBox(height: 24),
          Text(
            'Activity Level',
            style: theme.textTheme.titleMedium?.copyWith(
              fontWeight: FontWeight.bold,
            ),
          ),
          const SizedBox(height: 12),
          RadioListTile<String>(
            title: const Text('Sedentary'),
            subtitle: const Text('Little to no exercise'),
            value: 'sedentary',
            groupValue: data.activityLevel,
            onChanged: (value) {
              if (value != null) {
                controller.updateData(
                  (data) => data.copyWith(activityLevel: value),
                );
              }
            },
          ),
          RadioListTile<String>(
            title: const Text('Lightly Active'),
            subtitle: const Text('Light exercise 1-3 days/week'),
            value: 'light',
            groupValue: data.activityLevel,
            onChanged: (value) {
              if (value != null) {
                controller.updateData(
                  (data) => data.copyWith(activityLevel: value),
                );
              }
            },
          ),
          RadioListTile<String>(
            title: const Text('Moderately Active'),
            subtitle: const Text('Moderate exercise 3-5 days/week'),
            value: 'moderate',
            groupValue: data.activityLevel,
            onChanged: (value) {
              if (value != null) {
                controller.updateData(
                  (data) => data.copyWith(activityLevel: value),
                );
              }
            },
          ),
          RadioListTile<String>(
            title: const Text('Very Active'),
            subtitle: const Text('Hard exercise 6-7 days/week'),
            value: 'very_active',
            groupValue: data.activityLevel,
            onChanged: (value) {
              if (value != null) {
                controller.updateData(
                  (data) => data.copyWith(activityLevel: value),
                );
              }
            },
          ),
          const SizedBox(height: 24),
          Text(
            'Fitness Experience',
            style: theme.textTheme.titleMedium?.copyWith(
              fontWeight: FontWeight.bold,
            ),
          ),
          const SizedBox(height: 12),
          SegmentedButton<String>(
            segments: const [
              ButtonSegment(
                value: 'beginner',
                label: Text('Beginner'),
              ),
              ButtonSegment(
                value: 'intermediate',
                label: Text('Intermediate'),
              ),
              ButtonSegment(
                value: 'advanced',
                label: Text('Advanced'),
              ),
            ],
            selected: {data.fitnessExperience},
            onSelectionChanged: (Set<String> newSelection) {
              controller.updateData(
                (data) => data.copyWith(fitnessExperience: newSelection.first),
              );
            },
          ),
          const SizedBox(height: 24),
          Text(
            'Injuries or Limitations',
            style: theme.textTheme.titleMedium?.copyWith(
              fontWeight: FontWeight.bold,
            ),
          ),
          const SizedBox(height: 12),
          TextFormField(
            initialValue: data.injuries ?? '',
            decoration: const InputDecoration(
              labelText: 'Optional',
              border: OutlineInputBorder(),
              hintText: 'Any injuries or conditions we should know about?',
            ),
            maxLines: 3,
            onChanged: (value) {
              controller.updateData(
                (data) => data.copyWith(injuries: value.isEmpty ? null : value),
              );
            },
          ),
        ],
      ),
    );
  }
}
