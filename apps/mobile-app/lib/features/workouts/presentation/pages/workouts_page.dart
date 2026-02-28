import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:ai_fitness_coach/shared/models/workout.dart';
import 'package:ai_fitness_coach/shared/widgets/loading_shimmer.dart';
import 'package:ai_fitness_coach/shared/widgets/error_view.dart';
import 'package:ai_fitness_coach/shared/widgets/empty_state.dart';
import '../controllers/workouts_controller.dart';
import '../widgets/workout_card.dart';

class WorkoutsPage extends ConsumerWidget {
  const WorkoutsPage({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    return DefaultTabController(
      length: 3,
      child: Scaffold(
        appBar: AppBar(
          title: const Text('Workouts'),
          bottom: const TabBar(
            tabs: [
              Tab(text: 'Upcoming'),
              Tab(text: 'Completed'),
              Tab(text: 'All'),
            ],
          ),
        ),
        body: TabBarView(
          children: [
            _buildUpcomingTab(context, ref),
            _buildCompletedTab(context, ref),
            _buildAllTab(context, ref),
          ],
        ),
        floatingActionButton: FloatingActionButton.extended(
          onPressed: () => context.goNamed('add-workout'),
          icon: const Icon(Icons.add),
          label: const Text('Log Workout'),
        ),
      ),
    );
  }

  Widget _buildUpcomingTab(BuildContext context, WidgetRef ref) {
    final workoutsAsync = ref.watch(upcomingWorkoutsProvider);

    return workoutsAsync.when(
      loading: () => const LoadingShimmer(),
      error: (error, stack) => ErrorView(
        message: error.toString(),
        onRetry: () => ref.invalidate(upcomingWorkoutsProvider),
      ),
      data: (workouts) {
        if (workouts.isEmpty) {
          return const EmptyState(
            icon: Icons.event_available,
            title: 'No upcoming workouts',
            message: 'Schedule a workout to get started',
          );
        }

        return ListView.builder(
          padding: const EdgeInsets.all(16),
          itemCount: workouts.length,
          itemBuilder: (context, index) {
            final workout = workouts[index];
            return WorkoutCard(
              workout,
              onTap: () => context.goNamed(
                'workout-detail',
                pathParameters: {'id': workout.id},
              ),
            );
          },
        );
      },
    );
  }

  Widget _buildCompletedTab(BuildContext context, WidgetRef ref) {
    final workoutsAsync = ref.watch(completedWorkoutsProvider);

    return workoutsAsync.when(
      loading: () => const LoadingShimmer(),
      error: (error, stack) => ErrorView(
        message: error.toString(),
        onRetry: () => ref.invalidate(completedWorkoutsProvider),
      ),
      data: (workouts) {
        if (workouts.isEmpty) {
          return const EmptyState(
            icon: Icons.fitness_center,
            title: 'No completed workouts yet',
            message: 'Start working out to see your progress here',
          );
        }

        return ListView.builder(
          padding: const EdgeInsets.all(16),
          itemCount: workouts.length,
          itemBuilder: (context, index) {
            final workout = workouts[index];
            return WorkoutCard(
              workout,
              onTap: () => context.goNamed(
                'workout-detail',
                pathParameters: {'id': workout.id},
              ),
            );
          },
        );
      },
    );
  }

  Widget _buildAllTab(BuildContext context, WidgetRef ref) {
    final workoutsAsync = ref.watch(allWorkoutsProvider);

    return workoutsAsync.when(
      loading: () => const LoadingShimmer(),
      error: (error, stack) => ErrorView(
        message: error.toString(),
        onRetry: () => ref.invalidate(allWorkoutsProvider),
      ),
      data: (workouts) {
        if (workouts.isEmpty) {
          return const EmptyState(
            icon: Icons.fitness_center,
            title: 'No workouts',
            message: 'Create your first workout to get started',
          );
        }

        return ListView.builder(
          padding: const EdgeInsets.all(16),
          itemCount: workouts.length,
          itemBuilder: (context, index) {
            final workout = workouts[index];
            return WorkoutCard(
              workout,
              onTap: () => context.goNamed(
                'workout-detail',
                pathParameters: {'id': workout.id},
              ),
            );
          },
        );
      },
    );
  }
}
