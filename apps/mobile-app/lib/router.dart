import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import 'shared/models/workout.dart';
import 'shared/models/exercise.dart';
import 'shared/providers/auth_provider.dart';

// Auth feature
import 'features/auth/presentation/pages/login_page.dart';
import 'features/auth/presentation/pages/register_page.dart';
import 'features/auth/presentation/pages/forgot_password_page.dart';
import 'features/auth/presentation/pages/pending_approval_page.dart';

// Onboarding feature
import 'features/onboarding/presentation/pages/onboarding_page.dart';

// Home feature
import 'features/home/presentation/pages/home_page.dart';

// Workouts feature
import 'features/workouts/presentation/pages/workouts_page.dart';
import 'features/workouts/presentation/pages/workout_detail_page.dart';
import 'features/workouts/presentation/pages/active_workout_page.dart';
import 'features/workouts/presentation/pages/workout_summary_page.dart';
import 'features/workouts/presentation/pages/add_workout_page.dart';
import 'features/workouts/presentation/pages/exercise_detail_page.dart';
import 'features/workouts/presentation/pages/exercise_library_page.dart';

// Chat feature
import 'features/chat/presentation/pages/chat_page.dart';
import 'features/chat/presentation/pages/chat_history_page.dart';

// Progress feature
import 'features/progress/presentation/pages/progress_page.dart';

// Profile feature
import 'features/profile/presentation/pages/profile_page.dart';
import 'features/profile/presentation/pages/edit_profile_page.dart';
import 'features/profile/presentation/pages/settings_page.dart';
import 'features/profile/presentation/pages/connected_devices_page.dart';
import 'features/profile/presentation/pages/goals_preferences_page.dart';
import 'features/profile/presentation/pages/notifications_settings_page.dart';
import 'features/profile/presentation/pages/help_support_page.dart';
import 'features/profile/presentation/pages/about_page.dart';

// Plans feature
import 'features/plans/presentation/pages/plans_page.dart';

/// Router provider for dependency injection
final routerProvider = Provider<GoRouter>((ref) {
  final authState = ref.watch(authStateProvider);

  return GoRouter(
    initialLocation: '/',
    debugLogDiagnostics: true,
    redirect: (context, state) {
      final isAuthenticated = authState.isAuthenticated;
      final isOnAuthRoute = state.matchedLocation.startsWith('/auth');
      final isOnOnboarding = state.matchedLocation.startsWith('/onboarding');
      final isOnPendingApproval = state.matchedLocation == '/pending-approval';

      // Not logged in → redirect to login (unless already on auth route)
      if (!isAuthenticated && !isOnAuthRoute && !isOnOnboarding && !isOnPendingApproval) {
        return '/auth/login';
      }

      // Logged in — check registration status
      if (isAuthenticated) {
        final user = authState.user;
        final status = user?.registrationStatus;

        // Pending or declined registration → pending approval page
        if (status == 'pending' || status == 'declined') {
          if (!isOnPendingApproval) {
            return '/pending-approval';
          }
          return null;
        }

        // Authenticated and on auth route → redirect to home/onboarding
        if (isOnAuthRoute || isOnPendingApproval) {
          if (user?.goals == null) {
            return '/onboarding';
          }
          return '/';
        }
      }

      return null;
    },
    routes: [
      // Root route with bottom navigation
      ShellRoute(
        builder: (context, state, child) {
          return MainShell(child: child);
        },
        routes: [
          GoRoute(
            path: '/',
            name: 'home',
            pageBuilder: (context, state) => const NoTransitionPage(
              child: HomePage(),
            ),
          ),
          GoRoute(
            path: '/workouts',
            name: 'workouts',
            pageBuilder: (context, state) => const NoTransitionPage(
              child: WorkoutsPage(),
            ),
            routes: [
              GoRoute(
                path: ':id',
                name: 'workout-detail',
                builder: (context, state) {
                  final workoutId = state.pathParameters['id']!;
                  return WorkoutDetailPage(workoutId: workoutId);
                },
              ),
            ],
          ),
          GoRoute(
            path: '/chat',
            name: 'chat',
            pageBuilder: (context, state) => const NoTransitionPage(
              child: ChatPage(),
            ),
            routes: [
              GoRoute(
                path: 'history',
                name: 'chat-history',
                builder: (context, state) => const ChatHistoryPage(),
              ),
            ],
          ),
          GoRoute(
            path: '/progress',
            name: 'progress',
            pageBuilder: (context, state) => const NoTransitionPage(
              child: ProgressPage(),
            ),
          ),
          GoRoute(
            path: '/profile',
            name: 'profile',
            pageBuilder: (context, state) => const NoTransitionPage(
              child: ProfilePage(),
            ),
            routes: [
              GoRoute(
                path: 'edit',
                name: 'edit-profile',
                builder: (context, state) => const EditProfilePage(),
              ),
              GoRoute(
                path: 'settings',
                name: 'settings',
                builder: (context, state) => const SettingsPage(),
              ),
              GoRoute(
                path: 'devices',
                name: 'connected-devices',
                builder: (context, state) => const ConnectedDevicesPage(),
              ),
              GoRoute(
                path: 'goals',
                name: 'goals-preferences',
                builder: (context, state) => const GoalsPreferencesPage(),
              ),
              GoRoute(
                path: 'notifications',
                name: 'notifications-settings',
                builder: (context, state) =>
                    const NotificationsSettingsPage(),
              ),
              GoRoute(
                path: 'help',
                name: 'help-support',
                builder: (context, state) => const HelpSupportPage(),
              ),
              GoRoute(
                path: 'about',
                name: 'about',
                builder: (context, state) => const AboutPage(),
              ),
              GoRoute(
                path: 'plans',
                name: 'my-plans',
                builder: (context, state) => const PlansPage(),
              ),
            ],
          ),
        ],
      ),

      // Workout flow routes (outside main shell for full-screen experience)
      GoRoute(
        path: '/active-workout/:id',
        name: 'active-workout',
        builder: (context, state) {
          final workoutId = state.pathParameters['id']!;
          return ActiveWorkoutPage(workoutId: workoutId);
        },
      ),
      GoRoute(
        path: '/workout-summary',
        name: 'workout-summary',
        builder: (context, state) {
          final workout = state.extra as Workout;
          return WorkoutSummaryPage(workout: workout);
        },
      ),
      GoRoute(
        path: '/add-workout',
        name: 'add-workout',
        builder: (context, state) => const AddWorkoutPage(),
      ),
      GoRoute(
        path: '/exercise-detail',
        name: 'exercise-detail',
        builder: (context, state) {
          final exercise = state.extra as Exercise;
          return ExerciseDetailPage(exercise: exercise);
        },
      ),
      GoRoute(
        path: '/exercise-library',
        name: 'exercise-library',
        builder: (context, state) => const ExerciseLibraryPage(),
      ),

      // Auth routes (outside main shell)
      GoRoute(
        path: '/auth/login',
        name: 'login',
        builder: (context, state) => const LoginPage(),
      ),
      GoRoute(
        path: '/auth/register',
        name: 'register',
        builder: (context, state) => const RegisterPage(),
      ),
      GoRoute(
        path: '/auth/forgot-password',
        name: 'forgot-password',
        builder: (context, state) => const ForgotPasswordPage(),
      ),

      // Pending approval route
      GoRoute(
        path: '/pending-approval',
        name: 'pending-approval',
        builder: (context, state) => const PendingApprovalPage(),
      ),

      // Onboarding routes
      GoRoute(
        path: '/onboarding',
        name: 'onboarding',
        builder: (context, state) => const OnboardingPage(),
      ),
    ],
    errorBuilder: (context, state) => ErrorPage(error: state.error),
  );
});

class MainShell extends StatelessWidget {
  final Widget child;
  const MainShell({super.key, required this.child});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: child,
      bottomNavigationBar: NavigationBar(
        destinations: const [
          NavigationDestination(
            icon: Icon(Icons.home_outlined),
            selectedIcon: Icon(Icons.home),
            label: 'Home',
          ),
          NavigationDestination(
            icon: Icon(Icons.fitness_center_outlined),
            selectedIcon: Icon(Icons.fitness_center),
            label: 'Workouts',
          ),
          NavigationDestination(
            icon: Icon(Icons.chat_outlined),
            selectedIcon: Icon(Icons.chat),
            label: 'Coach',
          ),
          NavigationDestination(
            icon: Icon(Icons.trending_up_outlined),
            selectedIcon: Icon(Icons.trending_up),
            label: 'Progress',
          ),
          NavigationDestination(
            icon: Icon(Icons.person_outline),
            selectedIcon: Icon(Icons.person),
            label: 'Profile',
          ),
        ],
        selectedIndex: _calculateSelectedIndex(context),
        onDestinationSelected: (index) => _onItemTapped(index, context),
      ),
    );
  }

  int _calculateSelectedIndex(BuildContext context) {
    final location = GoRouterState.of(context).matchedLocation;
    if (location.startsWith('/workouts')) return 1;
    if (location.startsWith('/chat')) return 2;
    if (location.startsWith('/progress')) return 3;
    if (location.startsWith('/profile')) return 4;
    return 0;
  }

  void _onItemTapped(int index, BuildContext context) {
    switch (index) {
      case 0:
        context.goNamed('home');
      case 1:
        context.goNamed('workouts');
      case 2:
        context.goNamed('chat');
      case 3:
        context.goNamed('progress');
      case 4:
        context.goNamed('profile');
    }
  }
}

class ErrorPage extends StatelessWidget {
  final Exception? error;
  const ErrorPage({super.key, this.error});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Error')),
      body: Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Icon(
                Icons.error_outline,
                size: 64,
                color: Theme.of(context).colorScheme.error,
              ),
              const SizedBox(height: 16),
              Text(
                'Page not found',
                style: Theme.of(context).textTheme.headlineSmall,
              ),
              const SizedBox(height: 8),
              Text(
                error?.toString() ?? 'The page you are looking for does not exist.',
                textAlign: TextAlign.center,
                style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                      color: Theme.of(context).colorScheme.onSurfaceVariant,
                    ),
              ),
              const SizedBox(height: 24),
              FilledButton(
                onPressed: () => context.goNamed('home'),
                child: const Text('Go Home'),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
