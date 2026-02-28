import 'package:flutter/material.dart';
import 'package:ai_fitness_coach/shared/models/workout.dart';
import 'package:ai_fitness_coach/shared/utils/date_formatter.dart';

class WorkoutCard extends StatelessWidget {
  final Workout workout;
  final VoidCallback? onTap;

  const WorkoutCard(
    this.workout, {
    this.onTap,
    super.key,
  });

  Color _getTypeColor(WorkoutType type) {
    switch (type) {
      case WorkoutType.strength:
        return Colors.blue.shade100;
      case WorkoutType.cardio:
        return Colors.orange.shade100;
      case WorkoutType.stretching:
        return Colors.purple.shade100;
      case WorkoutType.hiit:
        return Colors.red.shade100;
      case WorkoutType.yoga:
        return Colors.green.shade100;
      case WorkoutType.custom:
        return Colors.teal.shade100;
      default:
        return Colors.grey.shade100;
    }
  }

  String _getTypeEmoji(WorkoutType type) {
    switch (type) {
      case WorkoutType.strength:
        return '💪';
      case WorkoutType.cardio:
        return '🏃';
      case WorkoutType.stretching:
        return '🤸';
      case WorkoutType.hiit:
        return '🔥';
      case WorkoutType.yoga:
        return '🧘';
      case WorkoutType.custom:
        return '⚽';
      default:
        return '🏋️';
    }
  }

  Widget _buildStatusChip(WorkoutStatus status) {
    switch (status) {
      case WorkoutStatus.scheduled:
        return Chip(
          label: const Text('Upcoming'),
          backgroundColor: Colors.blue.shade100,
          labelStyle: TextStyle(
            color: Colors.blue.shade900,
            fontSize: 12,
            fontWeight: FontWeight.w500,
          ),
        );
      case WorkoutStatus.inProgress:
        return Chip(
          label: const Text('In Progress'),
          backgroundColor: Colors.orange.shade100,
          labelStyle: TextStyle(
            color: Colors.orange.shade900,
            fontSize: 12,
            fontWeight: FontWeight.w500,
          ),
        );
      case WorkoutStatus.completed:
        return Chip(
          label: const Text('Done'),
          avatar: Icon(
            Icons.check_circle,
            size: 16,
            color: Colors.green.shade900,
          ),
          backgroundColor: Colors.green.shade100,
          labelStyle: TextStyle(
            color: Colors.green.shade900,
            fontSize: 12,
            fontWeight: FontWeight.w500,
          ),
        );
      case WorkoutStatus.skipped:
        return Chip(
          label: const Text('Skipped'),
          backgroundColor: Colors.grey.shade300,
          labelStyle: TextStyle(
            color: Colors.grey.shade700,
            fontSize: 12,
            fontWeight: FontWeight.w500,
          ),
        );
      default:
        return Chip(
          label: const Text('Unknown'),
          backgroundColor: Colors.grey.shade200,
          labelStyle: TextStyle(
            color: Colors.grey.shade700,
            fontSize: 12,
            fontWeight: FontWeight.w500,
          ),
        );
    }
  }

  @override
  Widget build(BuildContext context) {
    return Card(
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(12),
        child: Padding(
          padding: const EdgeInsets.all(12),
          child: Row(
            children: [
              Container(
                width: 40,
                height: 40,
                decoration: BoxDecoration(
                  color: _getTypeColor(workout.type),
                  borderRadius: BorderRadius.circular(8),
                ),
                child: Center(
                  child: Text(
                    _getTypeEmoji(workout.type),
                    style: const TextStyle(fontSize: 20),
                  ),
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      workout.name,
                      style: Theme.of(context).textTheme.titleSmall?.copyWith(
                            fontWeight: FontWeight.bold,
                          ),
                    ),
                    const SizedBox(height: 4),
                    Text(
                      '${DateFormatter.formatRelative(workout.scheduledAt)} • ${workout.durationMinutes} min',
                      style: Theme.of(context).textTheme.bodySmall?.copyWith(
                            color: Colors.grey.shade600,
                          ),
                    ),
                  ],
                ),
              ),
              const SizedBox(width: 8),
              _buildStatusChip(workout.status),
            ],
          ),
        ),
      ),
    );
  }
}
