import 'package:flutter/material.dart';
import 'package:ai_fitness_coach/shared/models/exercise.dart';

class ExerciseCard extends StatelessWidget {
  final Exercise exercise;
  final bool isExpanded;
  final VoidCallback? onTap;
  final bool showCheckbox;
  final bool isCompleted;
  final VoidCallback? onComplete;

  const ExerciseCard(
    this.exercise, {
    this.isExpanded = false,
    this.onTap,
    this.showCheckbox = false,
    this.isCompleted = false,
    this.onComplete,
    super.key,
  });

  @override
  Widget build(BuildContext context) {
    return Card(
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(12),
        child: Padding(
          padding: const EdgeInsets.all(12),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  if (showCheckbox) ...[
                    Checkbox(
                      value: isCompleted,
                      onChanged: onComplete != null ? (_) => onComplete!() : null,
                    ),
                    const SizedBox(width: 8),
                  ],
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          exercise.name,
                          style: Theme.of(context).textTheme.titleSmall?.copyWith(
                                fontWeight: FontWeight.bold,
                              ),
                        ),
                        const SizedBox(height: 4),
                        Text(
                          exercise.setsRepsDisplay +
                              (exercise.weight != null
                                  ? ' @ ${exercise.weight}kg'
                                  : ''),
                          style: Theme.of(context).textTheme.bodySmall?.copyWith(
                                color: Colors.grey.shade600,
                              ),
                        ),
                      ],
                    ),
                  ),
                  if (exercise.muscleGroups.isNotEmpty) ...[
                    const SizedBox(width: 8),
                    Chip(
                      label: Text(
                        exercise.muscleGroups.first,
                        style: const TextStyle(fontSize: 11),
                      ),
                      materialTapTargetSize: MaterialTapTargetSize.shrinkWrap,
                      visualDensity: VisualDensity.compact,
                      padding: const EdgeInsets.symmetric(horizontal: 8),
                    ),
                  ],
                ],
              ),
              if (isExpanded && exercise.instructions != null) ...[
                const Divider(height: 24),
                Text(
                  exercise.instructions!,
                  style: Theme.of(context).textTheme.bodySmall,
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }
}
