import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:ai_fitness_coach/shared/models/workout.dart';
import 'package:ai_fitness_coach/shared/models/exercise.dart';
import 'package:ai_fitness_coach/shared/repositories/mock/mock_exercise_database.dart';
import '../controllers/add_workout_controller.dart';

class AddWorkoutPage extends ConsumerStatefulWidget {
  const AddWorkoutPage({super.key});

  @override
  ConsumerState<AddWorkoutPage> createState() => _AddWorkoutPageState();
}

class _AddWorkoutPageState extends ConsumerState<AddWorkoutPage> {
  final _formKey = GlobalKey<FormState>();
  final _nameController = TextEditingController();
  final _durationController = TextEditingController(text: '30');
  final _notesController = TextEditingController();

  @override
  void dispose() {
    _nameController.dispose();
    _durationController.dispose();
    _notesController.dispose();
    super.dispose();
  }

  Future<void> _selectDate() async {
    final state = ref.read(addWorkoutControllerProvider);
    final picked = await showDatePicker(
      context: context,
      initialDate: state.scheduledAt,
      firstDate: DateTime.now().subtract(const Duration(days: 30)),
      lastDate: DateTime.now().add(const Duration(days: 365)),
    );
    if (picked != null) {
      ref.read(addWorkoutControllerProvider.notifier).updateDate(picked);
    }
  }

  Future<void> _selectTime() async {
    final state = ref.read(addWorkoutControllerProvider);
    final picked = await showTimePicker(
      context: context,
      initialTime: TimeOfDay.fromDateTime(state.scheduledAt),
    );
    if (picked != null) {
      final newDate = DateTime(
        state.scheduledAt.year,
        state.scheduledAt.month,
        state.scheduledAt.day,
        picked.hour,
        picked.minute,
      );
      ref.read(addWorkoutControllerProvider.notifier).updateDate(newDate);
    }
  }

  Future<void> _showExercisePicker() async {
    final exercises = MockExerciseDatabase.allExercises;
    final selected = await showModalBottomSheet<Exercise>(
      context: context,
      builder: (context) => Container(
        padding: const EdgeInsets.all(16),
        child: Column(
          children: [
            Text(
              'Select Exercise',
              style: Theme.of(context).textTheme.titleLarge,
            ),
            const SizedBox(height: 16),
            Expanded(
              child: ListView.builder(
                itemCount: exercises.length,
                itemBuilder: (context, index) {
                  final exercise = exercises[index];
                  return ListTile(
                    title: Text(exercise.name),
                    subtitle: Text(exercise.setsRepsDisplay),
                    onTap: () => Navigator.of(context).pop(exercise),
                  );
                },
              ),
            ),
          ],
        ),
      ),
    );

    if (selected != null) {
      ref.read(addWorkoutControllerProvider.notifier).addExercise(selected);
    }
  }

  Future<void> _saveWorkout() async {
    if (!_formKey.currentState!.validate()) return;

    final controller = ref.read(addWorkoutControllerProvider.notifier);
    controller.updateName(_nameController.text);
    controller.updateDuration(int.tryParse(_durationController.text) ?? 30);
    controller.updateNotes(_notesController.text.isEmpty ? null : _notesController.text);

    try {
      await controller.saveWorkout();
      if (mounted) {
        context.pop();
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Error saving workout: $e')),
        );
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    final state = ref.watch(addWorkoutControllerProvider);

    return Scaffold(
      appBar: AppBar(
        title: const Text('Log Workout'),
        leading: IconButton(
          icon: const Icon(Icons.close),
          onPressed: () => context.pop(),
        ),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Form(
          key: _formKey,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              TextFormField(
                controller: _nameController,
                decoration: const InputDecoration(
                  labelText: 'Workout Name',
                  border: OutlineInputBorder(),
                ),
                validator: (value) {
                  if (value == null || value.isEmpty) {
                    return 'Please enter a workout name';
                  }
                  return null;
                },
              ),
              const SizedBox(height: 16),
              DropdownButtonFormField<WorkoutType>(
                value: state.type,
                decoration: const InputDecoration(
                  labelText: 'Workout Type',
                  border: OutlineInputBorder(),
                ),
                items: WorkoutType.values.map((type) {
                  return DropdownMenuItem(
                    value: type,
                    child: Text(_getTypeLabel(type)),
                  );
                }).toList(),
                onChanged: (value) {
                  if (value != null) {
                    ref.read(addWorkoutControllerProvider.notifier).updateType(value);
                  }
                },
              ),
              const SizedBox(height: 16),
              Row(
                children: [
                  Expanded(
                    child: TextFormField(
                      readOnly: true,
                      decoration: const InputDecoration(
                        labelText: 'Date',
                        border: OutlineInputBorder(),
                        suffixIcon: Icon(Icons.calendar_today),
                      ),
                      controller: TextEditingController(
                        text:
                            '${state.scheduledAt.year}-${state.scheduledAt.month.toString().padLeft(2, '0')}-${state.scheduledAt.day.toString().padLeft(2, '0')}',
                      ),
                      onTap: _selectDate,
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: TextFormField(
                      readOnly: true,
                      decoration: const InputDecoration(
                        labelText: 'Time',
                        border: OutlineInputBorder(),
                        suffixIcon: Icon(Icons.access_time),
                      ),
                      controller: TextEditingController(
                        text:
                            '${state.scheduledAt.hour.toString().padLeft(2, '0')}:${state.scheduledAt.minute.toString().padLeft(2, '0')}',
                      ),
                      onTap: _selectTime,
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 16),
              TextFormField(
                controller: _durationController,
                decoration: const InputDecoration(
                  labelText: 'Duration (minutes)',
                  border: OutlineInputBorder(),
                ),
                keyboardType: TextInputType.number,
                validator: (value) {
                  if (value == null || value.isEmpty) {
                    return 'Please enter duration';
                  }
                  if (int.tryParse(value) == null) {
                    return 'Please enter a valid number';
                  }
                  return null;
                },
              ),
              const SizedBox(height: 16),
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Text(
                    'Exercises',
                    style: Theme.of(context).textTheme.titleMedium?.copyWith(
                          fontWeight: FontWeight.bold,
                        ),
                  ),
                  TextButton.icon(
                    onPressed: _showExercisePicker,
                    icon: const Icon(Icons.add),
                    label: const Text('Add Exercise'),
                  ),
                ],
              ),
              const SizedBox(height: 8),
              if (state.exercises.isEmpty)
                Card(
                  child: Padding(
                    padding: const EdgeInsets.all(16),
                    child: Center(
                      child: Text(
                        'No exercises added',
                        style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                              color: Colors.grey.shade600,
                            ),
                      ),
                    ),
                  ),
                )
              else
                ListView.builder(
                  shrinkWrap: true,
                  physics: const NeverScrollableScrollPhysics(),
                  itemCount: state.exercises.length,
                  itemBuilder: (context, index) {
                    final exercise = state.exercises[index];
                    return Card(
                      child: ListTile(
                        title: Text(exercise.name),
                        subtitle: Text(exercise.setsRepsDisplay),
                        trailing: IconButton(
                          icon: const Icon(Icons.delete_outline),
                          onPressed: () {
                            ref
                                .read(addWorkoutControllerProvider.notifier)
                                .removeExercise(index);
                          },
                        ),
                      ),
                    );
                  },
                ),
              const SizedBox(height: 16),
              TextFormField(
                controller: _notesController,
                decoration: const InputDecoration(
                  labelText: 'Notes',
                  border: OutlineInputBorder(),
                  hintText: 'Add any notes about this workout...',
                ),
                maxLines: 3,
              ),
              const SizedBox(height: 24),
              SizedBox(
                width: double.infinity,
                child: ElevatedButton(
                  onPressed: state.isLoading ? null : _saveWorkout,
                  child: state.isLoading
                      ? const CircularProgressIndicator()
                      : const Text('Save Workout'),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }

  String _getTypeLabel(WorkoutType type) {
    switch (type) {
      case WorkoutType.strength:
        return 'Strength';
      case WorkoutType.cardio:
        return 'Cardio';
      case WorkoutType.stretching:
        return 'Stretching';
      case WorkoutType.hiit:
        return 'HIIT';
      case WorkoutType.yoga:
        return 'Yoga';
      case WorkoutType.custom:
        return 'Custom';
      default:
        return type.label;
    }
  }
}
