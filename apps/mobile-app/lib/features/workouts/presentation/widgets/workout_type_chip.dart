import 'package:flutter/material.dart';
import 'package:ai_fitness_coach/shared/models/workout.dart';

class WorkoutTypeChip extends StatelessWidget {
  final WorkoutType type;
  final bool selected;

  const WorkoutTypeChip(
    this.type, {
    this.selected = false,
    super.key,
  });

  String _getEmoji(WorkoutType type) {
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
        return type.emoji;
    }
  }

  String _getLabel(WorkoutType type) {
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

  @override
  Widget build(BuildContext context) {
    return Chip(
      avatar: Text(_getEmoji(type)),
      label: Text(_getLabel(type)),
      backgroundColor: selected
          ? Theme.of(context).colorScheme.primary
          : Theme.of(context).colorScheme.surface,
      labelStyle: TextStyle(
        color: selected
            ? Theme.of(context).colorScheme.onPrimary
            : Theme.of(context).colorScheme.onSurface,
      ),
    );
  }
}
