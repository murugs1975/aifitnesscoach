import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../controllers/onboarding_controller.dart';

class PersonalInfoStep extends ConsumerWidget {
  const PersonalInfoStep({super.key});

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
            'Tell us about yourself',
            style: theme.textTheme.headlineMedium?.copyWith(
              fontWeight: FontWeight.bold,
            ),
          ),
          const SizedBox(height: 8),
          Text(
            'This helps us personalize your experience',
            style: theme.textTheme.bodyLarge?.copyWith(
              color: theme.colorScheme.onSurfaceVariant,
            ),
          ),
          const SizedBox(height: 32),
          TextFormField(
            initialValue: data.age?.toString() ?? '',
            decoration: const InputDecoration(
              labelText: 'Age',
              border: OutlineInputBorder(),
              hintText: 'Enter your age',
            ),
            keyboardType: TextInputType.number,
            onChanged: (value) {
              final age = int.tryParse(value);
              controller.updateData((data) => data.copyWith(age: age));
            },
          ),
          const SizedBox(height: 16),
          DropdownButtonFormField<String>(
            value: data.gender,
            decoration: const InputDecoration(
              labelText: 'Gender',
              border: OutlineInputBorder(),
            ),
            items: const [
              DropdownMenuItem(value: 'Male', child: Text('Male')),
              DropdownMenuItem(value: 'Female', child: Text('Female')),
              DropdownMenuItem(value: 'Other', child: Text('Other')),
              DropdownMenuItem(
                value: 'Prefer not to say',
                child: Text('Prefer not to say'),
              ),
            ],
            onChanged: (value) {
              if (value != null) {
                controller.updateData((data) => data.copyWith(gender: value));
              }
            },
          ),
          const SizedBox(height: 16),
          TextFormField(
            initialValue: data.heightCm?.toString() ?? '',
            decoration: const InputDecoration(
              labelText: 'Height',
              border: OutlineInputBorder(),
              hintText: 'Enter your height',
              suffixText: 'cm',
            ),
            keyboardType: const TextInputType.numberWithOptions(decimal: true),
            onChanged: (value) {
              final height = double.tryParse(value);
              controller.updateData((data) => data.copyWith(heightCm: height));
            },
          ),
          const SizedBox(height: 16),
          TextFormField(
            initialValue: data.weightKg?.toString() ?? '',
            decoration: const InputDecoration(
              labelText: 'Weight',
              border: OutlineInputBorder(),
              hintText: 'Enter your weight',
              suffixText: 'kg',
            ),
            keyboardType: const TextInputType.numberWithOptions(decimal: true),
            onChanged: (value) {
              final weight = double.tryParse(value);
              controller.updateData((data) => data.copyWith(weightKg: weight));
            },
          ),
        ],
      ),
    );
  }
}
