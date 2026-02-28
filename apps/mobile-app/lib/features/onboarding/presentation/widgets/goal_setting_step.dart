import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../controllers/onboarding_controller.dart';

class GoalSettingStep extends ConsumerWidget {
  const GoalSettingStep({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final theme = Theme.of(context);
    final controller = ref.read(onboardingControllerProvider.notifier);
    final state = ref.watch(onboardingControllerProvider);
    final data = state.data;

    final focusOptions = [
      'Lose Weight',
      'Build Muscle',
      'Improve Endurance',
      'Increase Flexibility',
      'General Fitness',
      'Sport-Specific',
    ];

    return SingleChildScrollView(
      padding: const EdgeInsets.all(24.0),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            'Set your goals',
            style: theme.textTheme.headlineMedium?.copyWith(
              fontWeight: FontWeight.bold,
            ),
          ),
          const SizedBox(height: 24),
          Text(
            'Focus Areas',
            style: theme.textTheme.titleMedium?.copyWith(
              fontWeight: FontWeight.bold,
            ),
          ),
          const SizedBox(height: 12),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: focusOptions.map((option) {
              final isSelected = data.focusAreas.contains(option);
              return FilterChip(
                label: Text(option),
                selected: isSelected,
                onSelected: (selected) {
                  final newFocusAreas = List<String>.from(data.focusAreas);
                  if (selected) {
                    newFocusAreas.add(option);
                  } else {
                    newFocusAreas.remove(option);
                  }
                  controller.updateData(
                    (data) => data.copyWith(focusAreas: newFocusAreas),
                  );
                },
                selectedColor: theme.colorScheme.primary.withOpacity(0.2),
                checkmarkColor: theme.colorScheme.primary,
              );
            }).toList(),
          ),
          const SizedBox(height: 24),
          Text(
            'Target Weight (Optional)',
            style: theme.textTheme.titleMedium?.copyWith(
              fontWeight: FontWeight.bold,
            ),
          ),
          const SizedBox(height: 12),
          TextFormField(
            initialValue: data.targetWeight?.toString() ?? '',
            decoration: const InputDecoration(
              labelText: 'Target Weight',
              border: OutlineInputBorder(),
              hintText: 'Enter your target weight',
              suffixText: 'kg',
            ),
            keyboardType: const TextInputType.numberWithOptions(decimal: true),
            onChanged: (value) {
              final targetWeight = double.tryParse(value);
              controller.updateData(
                (data) => data.copyWith(targetWeight: targetWeight),
              );
            },
          ),
          const SizedBox(height: 24),
          Text(
            'Weekly Workouts',
            style: theme.textTheme.titleMedium?.copyWith(
              fontWeight: FontWeight.bold,
            ),
          ),
          const SizedBox(height: 8),
          Text(
            '${data.weeklyWorkouts} workouts per week',
            style: theme.textTheme.bodyMedium?.copyWith(
              color: theme.colorScheme.primary,
              fontWeight: FontWeight.w500,
            ),
          ),
          Slider(
            value: data.weeklyWorkouts.toDouble(),
            min: 1,
            max: 7,
            divisions: 6,
            label: data.weeklyWorkouts.toString(),
            onChanged: (value) {
              controller.updateData(
                (data) => data.copyWith(weeklyWorkouts: value.toInt()),
              );
            },
          ),
          const SizedBox(height: 16),
          Text(
            'Workout Duration',
            style: theme.textTheme.titleMedium?.copyWith(
              fontWeight: FontWeight.bold,
            ),
          ),
          const SizedBox(height: 8),
          Text(
            '${data.workoutDurationMinutes} minutes per session',
            style: theme.textTheme.bodyMedium?.copyWith(
              color: theme.colorScheme.primary,
              fontWeight: FontWeight.w500,
            ),
          ),
          Slider(
            value: data.workoutDurationMinutes.toDouble(),
            min: 15,
            max: 90,
            divisions: 5,
            label: data.workoutDurationMinutes.toString(),
            onChanged: (value) {
              final duration = (value / 15).round() * 15;
              controller.updateData(
                (data) => data.copyWith(workoutDurationMinutes: duration),
              );
            },
          ),
        ],
      ),
    );
  }
}
