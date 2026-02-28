import 'dart:async';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:ai_fitness_coach/shared/models/workout.dart';
import '../controllers/active_workout_controller.dart';
import '../widgets/exercise_timer_widget.dart';

class ActiveWorkoutPage extends ConsumerStatefulWidget {
  final String workoutId;

  const ActiveWorkoutPage({
    required this.workoutId,
    super.key,
  });

  @override
  ConsumerState<ActiveWorkoutPage> createState() => _ActiveWorkoutPageState();
}

class _ActiveWorkoutPageState extends ConsumerState<ActiveWorkoutPage> {
  Timer? _elapsedTimer;
  int _elapsedSeconds = 0;

  @override
  void initState() {
    super.initState();
    _startElapsedTimer();
  }

  @override
  void dispose() {
    _elapsedTimer?.cancel();
    super.dispose();
  }

  void _startElapsedTimer() {
    _elapsedTimer = Timer.periodic(const Duration(seconds: 1), (timer) {
      setState(() {
        _elapsedSeconds++;
      });
    });
  }

  String _formatElapsedTime(int seconds) {
    final minutes = seconds ~/ 60;
    final secs = seconds % 60;
    return '${minutes.toString().padLeft(2, '0')}:${secs.toString().padLeft(2, '0')}';
  }

  Future<void> _finishWorkout() async {
    final controller =
        ref.read(activeWorkoutControllerProvider(widget.workoutId).notifier);
    try {
      final completedWorkout = await controller.finishWorkout();
      if (mounted) {
        context.goNamed('workout-summary', extra: completedWorkout);
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Error finishing workout: $e')),
        );
      }
    }
  }

  Future<bool> _showExitConfirmation() async {
    return await showDialog<bool>(
          context: context,
          builder: (context) => AlertDialog(
            title: const Text('Exit Workout'),
            content: const Text('Are you sure you want to exit? Your progress will be lost.'),
            actions: [
              TextButton(
                onPressed: () => Navigator.of(context).pop(false),
                child: const Text('Cancel'),
              ),
              TextButton(
                onPressed: () => Navigator.of(context).pop(true),
                child: const Text('Exit'),
              ),
            ],
          ),
        ) ??
        false;
  }

  @override
  Widget build(BuildContext context) {
    final state = ref.watch(activeWorkoutControllerProvider(widget.workoutId));

    if (state == null) {
      return Scaffold(
        appBar: AppBar(),
        body: const Center(child: CircularProgressIndicator()),
      );
    }

    return Scaffold(
      appBar: AppBar(
        leading: IconButton(
          icon: const Icon(Icons.close),
          onPressed: () async {
            final shouldExit = await _showExitConfirmation();
            if (shouldExit && mounted) {
              context.pop();
            }
          },
        ),
        title: LinearProgressIndicator(
          value: state.progress,
          backgroundColor: Colors.grey.shade300,
        ),
        actions: [
          Padding(
            padding: const EdgeInsets.all(16),
            child: Center(
              child: Text(
                _formatElapsedTime(_elapsedSeconds),
                style: Theme.of(context).textTheme.titleMedium?.copyWith(
                      fontWeight: FontWeight.bold,
                    ),
              ),
            ),
          ),
        ],
      ),
      body: Column(
        children: [
          Expanded(
            child: SingleChildScrollView(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'Exercise ${state.currentExerciseIndex + 1} of ${state.totalExercises}',
                    style: Theme.of(context).textTheme.labelMedium?.copyWith(
                          color: Colors.grey.shade600,
                        ),
                  ),
                  const SizedBox(height: 8),
                  Text(
                    state.currentExercise.name,
                    style: Theme.of(context).textTheme.headlineMedium?.copyWith(
                          fontWeight: FontWeight.bold,
                        ),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    state.currentExercise.setsRepsDisplay,
                    style: Theme.of(context).textTheme.titleMedium?.copyWith(
                          color: Colors.grey.shade600,
                        ),
                  ),
                  const SizedBox(height: 24),
                  if (state.currentExercise.instructions != null) ...[
                    Card(
                      child: Padding(
                        padding: const EdgeInsets.all(16),
                        child: Text(
                          state.currentExercise.instructions!,
                          style: Theme.of(context).textTheme.bodyMedium,
                        ),
                      ),
                    ),
                    const SizedBox(height: 16),
                  ],
                  if (state.currentExercise.sets != null) ...[
                    ...List.generate(
                      state.currentExercise.sets!,
                      (index) {
                        final isCompleted =
                            state.completedSets[state.currentExerciseIndex]
                                    ?.contains(index) ??
                                false;
                        return CheckboxListTile(
                          title: Text('Set ${index + 1}'),
                          subtitle: Text(
                            '${state.currentExercise.reps ?? '--'} reps' +
                                (state.currentExercise.weight != null
                                    ? ' @ ${state.currentExercise.weight}kg'
                                    : ''),
                          ),
                          value: isCompleted,
                          onChanged: (value) {
                            if (value == true) {
                              ref
                                  .read(activeWorkoutControllerProvider(
                                          widget.workoutId)
                                      .notifier)
                                  .completeSet(index);
                            }
                          },
                        );
                      },
                    ),
                  ],
                  if (state.currentExercise.durationSeconds != null) ...[
                    ExerciseTimerWidget(
                      totalSeconds: state.currentExercise.durationSeconds!,
                      onComplete: () {
                        ScaffoldMessenger.of(context).showSnackBar(
                          const SnackBar(content: Text('Time complete!')),
                        );
                      },
                    ),
                  ],
                ],
              ),
            ),
          ),
          if (state.isRestTimerActive) ...[
            Container(
              width: double.infinity,
              color: Colors.orange.shade100,
              padding: const EdgeInsets.all(16),
              child: Column(
                children: [
                  Text(
                    'Rest Time',
                    style: Theme.of(context).textTheme.titleMedium?.copyWith(
                          fontWeight: FontWeight.bold,
                        ),
                  ),
                  const SizedBox(height: 8),
                  Text(
                    _formatElapsedTime(state.restTimerSeconds),
                    style: Theme.of(context).textTheme.headlineLarge?.copyWith(
                          fontWeight: FontWeight.bold,
                        ),
                  ),
                ],
              ),
            ),
          ],
          SafeArea(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Row(
                children: [
                  if (state.currentExerciseIndex > 0) ...[
                    Expanded(
                      child: OutlinedButton(
                        onPressed: () {
                          ref
                              .read(activeWorkoutControllerProvider(
                                      widget.workoutId)
                                  .notifier)
                              .previousExercise();
                        },
                        child: const Text('Previous'),
                      ),
                    ),
                    const SizedBox(width: 12),
                  ],
                  Expanded(
                    child: ElevatedButton(
                      onPressed: () {
                        if (state.isLastExercise) {
                          _finishWorkout();
                        } else {
                          ref
                              .read(activeWorkoutControllerProvider(
                                      widget.workoutId)
                                  .notifier)
                              .nextExercise();
                        }
                      },
                      child: Text(
                        state.isLastExercise ? 'Finish Workout' : 'Next Exercise',
                      ),
                    ),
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
