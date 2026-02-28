import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:ai_fitness_coach/shared/models/workout.dart';
import 'package:ai_fitness_coach/shared/widgets/loading_shimmer.dart';
import 'package:ai_fitness_coach/shared/widgets/error_view.dart';
import 'package:ai_fitness_coach/shared/utils/date_formatter.dart';
import '../controllers/workouts_controller.dart';
import '../widgets/exercise_card.dart';
import '../widgets/workout_type_chip.dart';

class WorkoutDetailPage extends ConsumerWidget {
  final String workoutId;

  const WorkoutDetailPage({
    required this.workoutId,
    super.key,
  });

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final workoutAsync = ref.watch(workoutByIdProvider(workoutId));

    return workoutAsync.when(
      loading: () => Scaffold(
        appBar: AppBar(),
        body: const LoadingShimmer(),
      ),
      error: (error, stack) => Scaffold(
        appBar: AppBar(),
        body: ErrorView(
          message: error.toString(),
          onRetry: () => ref.invalidate(workoutByIdProvider(workoutId)),
        ),
      ),
      data: (workout) => _buildContent(context, workout),
    );
  }

  Widget _buildContent(BuildContext context, Workout workout) {
    return Scaffold(
      appBar: AppBar(
        title: Text(workout.name),
        actions: [
          PopupMenuButton<String>(
            onSelected: (value) {
              if (value == 'edit') {
                // TODO: Navigate to edit page
              } else if (value == 'delete') {
                // TODO: Show delete confirmation
              }
            },
            itemBuilder: (context) => [
              const PopupMenuItem(
                value: 'edit',
                child: Text('Edit'),
              ),
              const PopupMenuItem(
                value: 'delete',
                child: Text('Delete'),
              ),
            ],
          ),
        ],
      ),
      body: SingleChildScrollView(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            _buildHeader(context, workout),
            Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  _buildInfoChips(context, workout),
                  const SizedBox(height: 16),
                  Text(
                    'Scheduled for ${DateFormatter.formatDateTime(workout.scheduledAt)}',
                    style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                          color: Colors.grey.shade600,
                        ),
                  ),
                  const SizedBox(height: 24),
                  Text(
                    'Exercises',
                    style: Theme.of(context).textTheme.titleMedium?.copyWith(
                          fontWeight: FontWeight.bold,
                        ),
                  ),
                  const SizedBox(height: 8),
                  ListView.builder(
                    shrinkWrap: true,
                    physics: const NeverScrollableScrollPhysics(),
                    itemCount: workout.exercises.length,
                    itemBuilder: (context, index) {
                      return ExerciseCard(workout.exercises[index]);
                    },
                  ),
                  if (workout.notes != null) ...[
                    const SizedBox(height: 16),
                    Text(
                      'Notes',
                      style: Theme.of(context).textTheme.titleMedium?.copyWith(
                            fontWeight: FontWeight.bold,
                          ),
                    ),
                    const SizedBox(height: 8),
                    Text(
                      workout.notes!,
                      style: Theme.of(context).textTheme.bodyMedium,
                    ),
                  ],
                  const SizedBox(height: 80),
                ],
              ),
            ),
          ],
        ),
      ),
      bottomNavigationBar: SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: _buildActionButton(context, workout),
        ),
      ),
    );
  }

  Widget _buildHeader(BuildContext context, Workout workout) {
    return Container(
      height: 120,
      decoration: BoxDecoration(
        gradient: LinearGradient(
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
          colors: [
            Theme.of(context).colorScheme.primary,
            Theme.of(context).colorScheme.secondary,
          ],
        ),
      ),
      child: Center(
        child: Text(
          _getTypeEmoji(workout.type),
          style: const TextStyle(fontSize: 60),
        ),
      ),
    );
  }

  Widget _buildInfoChips(BuildContext context, Workout workout) {
    return Wrap(
      spacing: 8,
      runSpacing: 8,
      children: [
        WorkoutTypeChip(workout.type),
        Chip(
          label: Text('${workout.durationMinutes} min'),
        ),
        Chip(
          label: Text('${workout.exercises.length} exercises'),
        ),
        if (workout.caloriesBurned != null)
          Chip(
            label: Text('${workout.caloriesBurned} kcal'),
          ),
      ],
    );
  }

  Widget _buildActionButton(BuildContext context, Workout workout) {
    switch (workout.status) {
      case WorkoutStatus.scheduled:
        return ElevatedButton(
          onPressed: () => context.goNamed(
            'active-workout',
            pathParameters: {'id': workout.id},
          ),
          child: const Text('Start Workout'),
        );
      case WorkoutStatus.inProgress:
        return ElevatedButton(
          onPressed: () => context.goNamed(
            'active-workout',
            pathParameters: {'id': workout.id},
          ),
          style: ElevatedButton.styleFrom(
            backgroundColor: Colors.orange,
          ),
          child: const Text('Continue Workout'),
        );
      case WorkoutStatus.completed:
        return OutlinedButton(
          onPressed: () {
            // TODO: Navigate to summary
          },
          style: OutlinedButton.styleFrom(
            foregroundColor: Colors.green,
          ),
          child: const Text('View Summary'),
        );
      case WorkoutStatus.skipped:
        return OutlinedButton(
          onPressed: null,
          child: const Text('Skipped'),
        );
      default:
        return OutlinedButton(
          onPressed: null,
          child: const Text('N/A'),
        );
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
}
