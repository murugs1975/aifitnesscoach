import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:ai_fitness_coach/shared/models/workout.dart';

class TodaysWorkoutCard extends StatelessWidget {
  final Workout workout;

  const TodaysWorkoutCard({
    super.key,
    required this.workout,
  });

  String _getWorkoutEmoji(WorkoutType type) {
    switch (type) {
      case WorkoutType.strength:
        return '💪';
      case WorkoutType.cardio:
        return '🏃';
      case WorkoutType.stretching:
        return '🧘';
      case WorkoutType.yoga:
        return '⚖️';
      default:
        return '🏋️';
    }
  }

  Widget _buildStatusChip(BuildContext context, WorkoutStatus status) {
    final theme = Theme.of(context);

    switch (status) {
      case WorkoutStatus.scheduled:
        return Chip(
          label: const Text('Start'),
          backgroundColor: theme.colorScheme.primary,
          labelStyle: TextStyle(color: theme.colorScheme.onPrimary),
        );
      case WorkoutStatus.inProgress:
        return Chip(
          label: const Text('Continue'),
          backgroundColor: Colors.orange,
          labelStyle: const TextStyle(color: Colors.white),
        );
      case WorkoutStatus.completed:
        return Chip(
          label: const Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(Icons.check, size: 16, color: Colors.white),
              SizedBox(width: 4),
              Text('Done'),
            ],
          ),
          backgroundColor: Colors.green,
          labelStyle: const TextStyle(color: Colors.white),
        );
      default:
        return Chip(
          label: const Text('--'),
          backgroundColor: Colors.grey.shade300,
          labelStyle: const TextStyle(color: Colors.white),
        );
    }
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);

    return Card(
      child: InkWell(
        onTap: () {
          context.goNamed(
            'workout-detail',
            pathParameters: {'id': workout.id},
          );
        },
        child: Padding(
          padding: const EdgeInsets.all(16.0),
          child: Column(
            children: [
              Row(
                children: [
                  Container(
                    width: 40,
                    height: 40,
                    decoration: BoxDecoration(
                      color: theme.colorScheme.primaryContainer.withOpacity(0.3),
                      borderRadius: BorderRadius.circular(8),
                    ),
                    child: Center(
                      child: Text(
                        _getWorkoutEmoji(workout.type),
                        style: const TextStyle(fontSize: 24),
                      ),
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          'Today\'s Workout',
                          style: theme.textTheme.labelSmall?.copyWith(
                            color: theme.colorScheme.onSurface.withOpacity(0.6),
                          ),
                        ),
                        Text(
                          workout.name,
                          style: theme.textTheme.titleMedium?.copyWith(
                            fontWeight: FontWeight.bold,
                          ),
                        ),
                        Text(
                          '${workout.durationMinutes} min • ${workout.exercises.length} exercises',
                          style: theme.textTheme.bodySmall?.copyWith(
                            color: theme.colorScheme.onSurface.withOpacity(0.6),
                          ),
                        ),
                      ],
                    ),
                  ),
                  _buildStatusChip(context, workout.status),
                ],
              ),
              if (workout.status == WorkoutStatus.scheduled ||
                  workout.status == WorkoutStatus.inProgress) ...[
                const SizedBox(height: 12),
                SizedBox(
                  width: double.infinity,
                  child: ElevatedButton(
                    onPressed: () {
                      context.goNamed(
                        'workout-detail',
                        pathParameters: {'id': workout.id},
                      );
                    },
                    child: Text(
                      workout.status == WorkoutStatus.scheduled
                          ? 'Start Workout'
                          : 'Continue',
                    ),
                  ),
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }
}
