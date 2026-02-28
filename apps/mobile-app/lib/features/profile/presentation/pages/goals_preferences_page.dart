import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../shared/models/user_profile.dart';
import '../controllers/profile_controller.dart';

class GoalsPreferencesPage extends ConsumerStatefulWidget {
  const GoalsPreferencesPage({super.key});

  @override
  ConsumerState<GoalsPreferencesPage> createState() =>
      _GoalsPreferencesPageState();
}

class _GoalsPreferencesPageState extends ConsumerState<GoalsPreferencesPage>
    with SingleTickerProviderStateMixin {
  late TabController _tabController;

  // Goals state
  double _targetWeight = 70.0;
  int _weeklyWorkouts = 4;
  int _dailyCalories = 2000;
  int _dailySteps = 10000;

  // Preferences state
  DataMode _dataMode = DataMode.defaultMode;
  bool _workoutReminders = true;
  bool _restDayReminders = false;
  int _workoutDuration = 30;

  bool _isSavingGoals = false;
  bool _isSavingPreferences = false;

  @override
  void initState() {
    super.initState();
    _tabController = TabController(length: 2, vsync: this);

    WidgetsBinding.instance.addPostFrameCallback((_) {
      final profile = ref.read(profileProvider).valueOrNull;
      if (profile != null) {
        final goals = profile.goals;
        final preferences = profile.preferences;
        setState(() {
          if (goals != null) {
            _targetWeight = goals.targetWeight ?? 70.0;
            _weeklyWorkouts = goals.weeklyWorkouts ?? 4;
            _dailyCalories = goals.dailyCalories ?? 2000;
            _dailySteps = goals.dailySteps ?? 10000;
          }
          if (preferences != null) {
            _dataMode = preferences.dataMode;
          }
        });
      }
    });
  }

  @override
  void dispose() {
    _tabController.dispose();
    super.dispose();
  }

  Future<void> _saveGoals() async {
    setState(() => _isSavingGoals = true);
    try {
      await ref.read(profileProvider.notifier).updateGoals(
            UserGoals(
              targetWeight: _targetWeight,
              weeklyWorkouts: _weeklyWorkouts,
              dailyCalories: _dailyCalories,
              dailySteps: _dailySteps,
            ),
          );
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Goals saved successfully')),
        );
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Failed to save goals: $e')),
        );
      }
    } finally {
      if (mounted) setState(() => _isSavingGoals = false);
    }
  }

  Future<void> _savePreferences() async {
    setState(() => _isSavingPreferences = true);
    try {
      final currentPrefs =
          ref.read(profileProvider).valueOrNull?.preferences ??
              const UserPreferences();
      await ref.read(profileProvider.notifier).updatePreferences(
            currentPrefs.copyWith(dataMode: _dataMode),
          );
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Preferences saved successfully')),
        );
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Failed to save preferences: $e')),
        );
      }
    } finally {
      if (mounted) setState(() => _isSavingPreferences = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Goals & Preferences'),
        bottom: TabBar(
          controller: _tabController,
          tabs: const [
            Tab(text: 'Goals'),
            Tab(text: 'Preferences'),
          ],
        ),
      ),
      body: TabBarView(
        controller: _tabController,
        children: [
          _buildGoalsTab(),
          _buildPreferencesTab(),
        ],
      ),
    );
  }

  Widget _buildGoalsTab() {
    final colorScheme = Theme.of(context).colorScheme;
    final textTheme = Theme.of(context).textTheme;

    return SingleChildScrollView(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // Target Weight
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Icon(Icons.monitor_weight_outlined,
                          color: colorScheme.primary),
                      const SizedBox(width: 8),
                      Text('Target Weight',
                          style: textTheme.titleMedium
                              ?.copyWith(fontWeight: FontWeight.w600)),
                    ],
                  ),
                  const SizedBox(height: 16),
                  Row(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      IconButton.filledTonal(
                        onPressed: () {
                          setState(() {
                            _targetWeight =
                                (_targetWeight - 0.5).clamp(30.0, 200.0);
                          });
                        },
                        icon: const Icon(Icons.remove),
                      ),
                      const SizedBox(width: 16),
                      Text(
                        '${_targetWeight.toStringAsFixed(1)} kg',
                        style: textTheme.headlineMedium?.copyWith(
                          fontWeight: FontWeight.bold,
                          color: colorScheme.primary,
                        ),
                      ),
                      const SizedBox(width: 16),
                      IconButton.filledTonal(
                        onPressed: () {
                          setState(() {
                            _targetWeight =
                                (_targetWeight + 0.5).clamp(30.0, 200.0);
                          });
                        },
                        icon: const Icon(Icons.add),
                      ),
                    ],
                  ),
                  Slider(
                    value: _targetWeight,
                    min: 30.0,
                    max: 200.0,
                    divisions: 340,
                    label: '${_targetWeight.toStringAsFixed(1)} kg',
                    onChanged: (value) {
                      setState(() => _targetWeight = value);
                    },
                  ),
                ],
              ),
            ),
          ),

          const SizedBox(height: 12),

          // Weekly Workouts
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Icon(Icons.fitness_center, color: colorScheme.primary),
                      const SizedBox(width: 8),
                      Text('Weekly Workouts',
                          style: textTheme.titleMedium
                              ?.copyWith(fontWeight: FontWeight.w600)),
                    ],
                  ),
                  const SizedBox(height: 16),
                  Center(
                    child: Text(
                      '$_weeklyWorkouts days/week',
                      style: textTheme.headlineMedium?.copyWith(
                        fontWeight: FontWeight.bold,
                        color: colorScheme.primary,
                      ),
                    ),
                  ),
                  Slider(
                    value: _weeklyWorkouts.toDouble(),
                    min: 1,
                    max: 7,
                    divisions: 6,
                    label: '$_weeklyWorkouts',
                    onChanged: (value) {
                      setState(() => _weeklyWorkouts = value.round());
                    },
                  ),
                  Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: [
                      Text('1 day', style: textTheme.bodySmall),
                      Text('7 days', style: textTheme.bodySmall),
                    ],
                  ),
                ],
              ),
            ),
          ),

          const SizedBox(height: 12),

          // Daily Calories
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Icon(Icons.local_fire_department,
                          color: colorScheme.primary),
                      const SizedBox(width: 8),
                      Text('Daily Calorie Target',
                          style: textTheme.titleMedium
                              ?.copyWith(fontWeight: FontWeight.w600)),
                    ],
                  ),
                  const SizedBox(height: 16),
                  Row(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      IconButton.filledTonal(
                        onPressed: () {
                          setState(() {
                            _dailyCalories =
                                (_dailyCalories - 50).clamp(1000, 5000);
                          });
                        },
                        icon: const Icon(Icons.remove),
                      ),
                      const SizedBox(width: 16),
                      Text(
                        '$_dailyCalories kcal',
                        style: textTheme.headlineMedium?.copyWith(
                          fontWeight: FontWeight.bold,
                          color: colorScheme.primary,
                        ),
                      ),
                      const SizedBox(width: 16),
                      IconButton.filledTonal(
                        onPressed: () {
                          setState(() {
                            _dailyCalories =
                                (_dailyCalories + 50).clamp(1000, 5000);
                          });
                        },
                        icon: const Icon(Icons.add),
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ),

          const SizedBox(height: 12),

          // Daily Steps
          Card(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Icon(Icons.directions_walk, color: colorScheme.primary),
                      const SizedBox(width: 8),
                      Text('Daily Steps Target',
                          style: textTheme.titleMedium
                              ?.copyWith(fontWeight: FontWeight.w600)),
                    ],
                  ),
                  const SizedBox(height: 16),
                  Row(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      IconButton.filledTonal(
                        onPressed: () {
                          setState(() {
                            _dailySteps =
                                (_dailySteps - 500).clamp(1000, 30000);
                          });
                        },
                        icon: const Icon(Icons.remove),
                      ),
                      const SizedBox(width: 16),
                      Text(
                        '$_dailySteps',
                        style: textTheme.headlineMedium?.copyWith(
                          fontWeight: FontWeight.bold,
                          color: colorScheme.primary,
                        ),
                      ),
                      const SizedBox(width: 16),
                      IconButton.filledTonal(
                        onPressed: () {
                          setState(() {
                            _dailySteps =
                                (_dailySteps + 500).clamp(1000, 30000);
                          });
                        },
                        icon: const Icon(Icons.add),
                      ),
                    ],
                  ),
                ],
              ),
            ),
          ),

          const SizedBox(height: 24),

          // Save Button
          SizedBox(
            width: double.infinity,
            child: FilledButton(
              onPressed: _isSavingGoals ? null : _saveGoals,
              child: _isSavingGoals
                  ? const SizedBox(
                      width: 20,
                      height: 20,
                      child: CircularProgressIndicator(
                        strokeWidth: 2,
                        color: Colors.white,
                      ),
                    )
                  : const Text('Save Goals'),
            ),
          ),

          const SizedBox(height: 32),
        ],
      ),
    );
  }

  Widget _buildPreferencesTab() {
    final colorScheme = Theme.of(context).colorScheme;
    final textTheme = Theme.of(context).textTheme;

    return SingleChildScrollView(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // Data Mode
          Text(
            'Data Mode',
            style:
                textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w600),
          ),
          const SizedBox(height: 12),
          _buildRadioCard(
            title: 'Default Mode',
            description:
                'Automatically sync data from connected devices and use AI-powered recommendations.',
            value: DataMode.defaultMode,
            groupValue: _dataMode,
            onChanged: (value) {
              if (value != null) setState(() => _dataMode = value);
            },
          ),
          const SizedBox(height: 8),
          _buildRadioCard(
            title: 'Manual Mode',
            description:
                'Manually enter all workout data. No automatic syncing or AI recommendations.',
            value: DataMode.manual,
            groupValue: _dataMode,
            onChanged: (value) {
              if (value != null) setState(() => _dataMode = value);
            },
          ),

          const SizedBox(height: 24),

          // Reminders
          Text(
            'Reminders',
            style:
                textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w600),
          ),
          const SizedBox(height: 12),
          Card(
            child: Column(
              children: [
                SwitchListTile(
                  title: const Text('Workout Reminders'),
                  subtitle: const Text('Get reminded to complete your workouts'),
                  value: _workoutReminders,
                  onChanged: (value) {
                    setState(() => _workoutReminders = value);
                  },
                ),
                const Divider(height: 1),
                SwitchListTile(
                  title: const Text('Rest Day Reminders'),
                  subtitle: const Text('Get reminded to take rest days'),
                  value: _restDayReminders,
                  onChanged: (value) {
                    setState(() => _restDayReminders = value);
                  },
                ),
              ],
            ),
          ),

          const SizedBox(height: 24),

          // Workout Duration Preference
          Text(
            'Preferred Workout Duration',
            style:
                textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w600),
          ),
          const SizedBox(height: 12),
          Wrap(
            spacing: 8,
            children: [15, 30, 45, 60].map((duration) {
              final isSelected = _workoutDuration == duration;
              return ChoiceChip(
                label: Text('$duration min'),
                selected: isSelected,
                onSelected: (selected) {
                  if (selected) {
                    setState(() => _workoutDuration = duration);
                  }
                },
                selectedColor: colorScheme.primaryContainer,
                labelStyle: TextStyle(
                  color: isSelected
                      ? colorScheme.onPrimaryContainer
                      : colorScheme.onSurface,
                ),
              );
            }).toList(),
          ),

          const SizedBox(height: 32),

          // Save Button
          SizedBox(
            width: double.infinity,
            child: FilledButton(
              onPressed: _isSavingPreferences ? null : _savePreferences,
              child: _isSavingPreferences
                  ? const SizedBox(
                      width: 20,
                      height: 20,
                      child: CircularProgressIndicator(
                        strokeWidth: 2,
                        color: Colors.white,
                      ),
                    )
                  : const Text('Save Preferences'),
            ),
          ),

          const SizedBox(height: 32),
        ],
      ),
    );
  }

  Widget _buildRadioCard<T>({
    required String title,
    required String description,
    required T value,
    required T groupValue,
    required ValueChanged<T?> onChanged,
  }) {
    final colorScheme = Theme.of(context).colorScheme;
    final textTheme = Theme.of(context).textTheme;
    final isSelected = value == groupValue;

    return Card(
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(12),
        side: BorderSide(
          color: isSelected ? colorScheme.primary : colorScheme.outlineVariant,
          width: isSelected ? 2 : 1,
        ),
      ),
      child: InkWell(
        borderRadius: BorderRadius.circular(12),
        onTap: () => onChanged(value),
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Row(
            children: [
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      title,
                      style: textTheme.titleSmall?.copyWith(
                        fontWeight: FontWeight.w600,
                        color: isSelected
                            ? colorScheme.primary
                            : colorScheme.onSurface,
                      ),
                    ),
                    const SizedBox(height: 4),
                    Text(
                      description,
                      style: textTheme.bodySmall?.copyWith(
                        color: colorScheme.onSurfaceVariant,
                      ),
                    ),
                  ],
                ),
              ),
              Radio<T>(
                value: value,
                groupValue: groupValue,
                onChanged: onChanged,
              ),
            ],
          ),
        ),
      ),
    );
  }
}
