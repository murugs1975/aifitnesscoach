import 'package:flutter/material.dart';
import 'package:ai_fitness_coach/shared/models/workout.dart';

class WeeklyOverviewChart extends StatelessWidget {
  final List<Workout> weekWorkouts;

  const WeeklyOverviewChart({
    super.key,
    required this.weekWorkouts,
  });

  List<String> _getDayLabels() {
    return ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
  }

  Map<int, List<Workout>> _groupWorkoutsByDay() {
    final Map<int, List<Workout>> groupedWorkouts = {};

    for (var workout in weekWorkouts) {
      final weekday = workout.scheduledAt.weekday;
      if (!groupedWorkouts.containsKey(weekday)) {
        groupedWorkouts[weekday] = [];
      }
      groupedWorkouts[weekday]!.add(workout);
    }

    return groupedWorkouts;
  }

  int _getTotalDuration(List<Workout> workouts) {
    return workouts.fold(0, (sum, workout) => sum + workout.durationMinutes);
  }

  bool _isToday(int weekday) {
    return DateTime.now().weekday == weekday;
  }

  Color _getBarColor(BuildContext context, List<Workout> workouts) {
    final theme = Theme.of(context);

    if (workouts.isEmpty) {
      return theme.colorScheme.surfaceContainerHighest;
    }

    final hasCompleted = workouts.any((w) => w.status == WorkoutStatus.completed);
    if (hasCompleted) {
      return Colors.green;
    }

    return theme.colorScheme.surfaceContainerHighest;
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final dayLabels = _getDayLabels();
    final groupedWorkouts = _groupWorkoutsByDay();

    // Find max duration for scaling
    int maxDuration = 60;
    for (var workouts in groupedWorkouts.values) {
      final duration = _getTotalDuration(workouts);
      if (duration > maxDuration) {
        maxDuration = duration;
      }
    }

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16.0),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'This Week',
              style: theme.textTheme.titleMedium?.copyWith(
                fontWeight: FontWeight.bold,
              ),
            ),
            const SizedBox(height: 16),
            SizedBox(
              height: 180,
              child: Row(
                mainAxisAlignment: MainAxisAlignment.spaceAround,
                crossAxisAlignment: CrossAxisAlignment.end,
                children: List.generate(7, (index) {
                  final weekday = index + 1; // Monday = 1, Sunday = 7
                  final dayWorkouts = groupedWorkouts[weekday] ?? [];
                  final duration = _getTotalDuration(dayWorkouts);
                  final barHeight = duration > 0
                      ? (duration / maxDuration * 120).clamp(20.0, 120.0)
                      : 20.0;
                  final isToday = _isToday(weekday);

                  return Expanded(
                    child: Padding(
                      padding: const EdgeInsets.symmetric(horizontal: 4),
                      child: Column(
                        mainAxisAlignment: MainAxisAlignment.end,
                        children: [
                          Container(
                            height: barHeight,
                            decoration: BoxDecoration(
                              color: _getBarColor(context, dayWorkouts),
                              borderRadius: BorderRadius.circular(8),
                              border: isToday
                                  ? Border.all(
                                      color: theme.colorScheme.primary,
                                      width: 2,
                                    )
                                  : null,
                            ),
                          ),
                          const SizedBox(height: 8),
                          Text(
                            dayLabels[index],
                            style: theme.textTheme.bodySmall?.copyWith(
                              fontWeight: isToday ? FontWeight.bold : null,
                              color: isToday
                                  ? theme.colorScheme.primary
                                  : theme.colorScheme.onSurface.withOpacity(0.6),
                            ),
                          ),
                        ],
                      ),
                    ),
                  );
                }),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
