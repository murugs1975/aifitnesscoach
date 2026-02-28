import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../widgets/settings_tile.dart';

class NotificationsSettingsPage extends ConsumerStatefulWidget {
  const NotificationsSettingsPage({super.key});

  @override
  ConsumerState<NotificationsSettingsPage> createState() =>
      _NotificationsSettingsPageState();
}

class _NotificationsSettingsPageState
    extends ConsumerState<NotificationsSettingsPage> {
  // Master toggle
  bool _notificationsEnabled = true;

  // Workouts
  bool _workoutReminders = true;
  bool _workoutCompletion = true;
  bool _newWorkoutSuggestions = false;

  // Health
  bool _dailyStepGoal = true;
  bool _weeklySummary = true;
  bool _healthAlerts = true;

  // Social
  bool _coachMessages = true;
  bool _achievementUnlocked = true;

  // Marketing
  bool _tipsAndArticles = false;
  bool _productUpdates = false;

  // Quiet hours
  TimeOfDay _quietHoursFrom = const TimeOfDay(hour: 22, minute: 0);
  TimeOfDay _quietHoursTo = const TimeOfDay(hour: 7, minute: 0);

  Future<void> _pickTime({required bool isFrom}) async {
    final initialTime = isFrom ? _quietHoursFrom : _quietHoursTo;
    final picked = await showTimePicker(
      context: context,
      initialTime: initialTime,
    );

    if (picked != null) {
      setState(() {
        if (isFrom) {
          _quietHoursFrom = picked;
        } else {
          _quietHoursTo = picked;
        }
      });
    }
  }

  String _formatTime(TimeOfDay time) {
    final hour = time.hourOfPeriod == 0 ? 12 : time.hourOfPeriod;
    final minute = time.minute.toString().padLeft(2, '0');
    final period = time.period == DayPeriod.am ? 'AM' : 'PM';
    return '$hour:$minute $period';
  }

  @override
  Widget build(BuildContext context) {
    final colorScheme = Theme.of(context).colorScheme;
    final textTheme = Theme.of(context).textTheme;

    return Scaffold(
      appBar: AppBar(
        title: const Text('Notifications'),
      ),
      body: ListView(
        children: [
          // Master toggle
          Padding(
            padding: const EdgeInsets.all(16),
            child: Card(
              child: SwitchListTile(
                title: Text(
                  'Enable Notifications',
                  style: textTheme.titleMedium?.copyWith(
                    fontWeight: FontWeight.w600,
                  ),
                ),
                subtitle: Text(
                  _notificationsEnabled
                      ? 'You will receive notifications'
                      : 'All notifications are turned off',
                ),
                value: _notificationsEnabled,
                onChanged: (value) {
                  setState(() => _notificationsEnabled = value);
                },
              ),
            ),
          ),

          if (_notificationsEnabled) ...[
            // Workouts Section
            const SettingsSectionHeader(title: 'Workouts'),
            SwitchListTile(
              title: const Text('Workout Reminders'),
              subtitle: const Text('Remind you when it\'s time to work out'),
              value: _workoutReminders,
              onChanged: (value) {
                setState(() => _workoutReminders = value);
              },
              contentPadding: const EdgeInsets.symmetric(horizontal: 16),
            ),
            SwitchListTile(
              title: const Text('Workout Completion'),
              subtitle: const Text('Celebrate when you finish a workout'),
              value: _workoutCompletion,
              onChanged: (value) {
                setState(() => _workoutCompletion = value);
              },
              contentPadding: const EdgeInsets.symmetric(horizontal: 16),
            ),
            SwitchListTile(
              title: const Text('New Workout Suggestions'),
              subtitle:
                  const Text('Get notified about new workout recommendations'),
              value: _newWorkoutSuggestions,
              onChanged: (value) {
                setState(() => _newWorkoutSuggestions = value);
              },
              contentPadding: const EdgeInsets.symmetric(horizontal: 16),
            ),

            // Health Section
            const SettingsSectionHeader(title: 'Health'),
            SwitchListTile(
              title: const Text('Daily Step Goal'),
              subtitle: const Text('Alert when you reach your step goal'),
              value: _dailyStepGoal,
              onChanged: (value) {
                setState(() => _dailyStepGoal = value);
              },
              contentPadding: const EdgeInsets.symmetric(horizontal: 16),
            ),
            SwitchListTile(
              title: const Text('Weekly Summary'),
              subtitle: const Text('Get a summary of your weekly progress'),
              value: _weeklySummary,
              onChanged: (value) {
                setState(() => _weeklySummary = value);
              },
              contentPadding: const EdgeInsets.symmetric(horizontal: 16),
            ),
            SwitchListTile(
              title: const Text('Health Alerts'),
              subtitle:
                  const Text('Important health-related notifications'),
              value: _healthAlerts,
              onChanged: (value) {
                setState(() => _healthAlerts = value);
              },
              contentPadding: const EdgeInsets.symmetric(horizontal: 16),
            ),

            // Social Section
            const SettingsSectionHeader(title: 'Social'),
            SwitchListTile(
              title: const Text('Coach Messages'),
              subtitle: const Text('Messages from your AI coach'),
              value: _coachMessages,
              onChanged: (value) {
                setState(() => _coachMessages = value);
              },
              contentPadding: const EdgeInsets.symmetric(horizontal: 16),
            ),
            SwitchListTile(
              title: const Text('Achievement Unlocked'),
              subtitle: const Text('Celebrate your achievements'),
              value: _achievementUnlocked,
              onChanged: (value) {
                setState(() => _achievementUnlocked = value);
              },
              contentPadding: const EdgeInsets.symmetric(horizontal: 16),
            ),

            // Marketing Section
            const SettingsSectionHeader(title: 'Marketing'),
            SwitchListTile(
              title: const Text('Tips & Articles'),
              subtitle: const Text('Fitness tips and health articles'),
              value: _tipsAndArticles,
              onChanged: (value) {
                setState(() => _tipsAndArticles = value);
              },
              contentPadding: const EdgeInsets.symmetric(horizontal: 16),
            ),
            SwitchListTile(
              title: const Text('Product Updates'),
              subtitle:
                  const Text('New features and app improvements'),
              value: _productUpdates,
              onChanged: (value) {
                setState(() => _productUpdates = value);
              },
              contentPadding: const EdgeInsets.symmetric(horizontal: 16),
            ),

            // Quiet Hours Section
            const SettingsSectionHeader(title: 'Schedule'),
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 16),
              child: Card(
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'Quiet Hours',
                        style: textTheme.titleSmall?.copyWith(
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                      const SizedBox(height: 4),
                      Text(
                        'No notifications will be sent during this time',
                        style: textTheme.bodySmall?.copyWith(
                          color: colorScheme.onSurfaceVariant,
                        ),
                      ),
                      const SizedBox(height: 16),
                      Row(
                        children: [
                          Expanded(
                            child: _buildTimePicker(
                              label: 'From',
                              time: _quietHoursFrom,
                              onTap: () => _pickTime(isFrom: true),
                            ),
                          ),
                          const SizedBox(width: 16),
                          Expanded(
                            child: _buildTimePicker(
                              label: 'To',
                              time: _quietHoursTo,
                              onTap: () => _pickTime(isFrom: false),
                            ),
                          ),
                        ],
                      ),
                    ],
                  ),
                ),
              ),
            ),
          ],

          const SizedBox(height: 32),
        ],
      ),
    );
  }

  Widget _buildTimePicker({
    required String label,
    required TimeOfDay time,
    required VoidCallback onTap,
  }) {
    final colorScheme = Theme.of(context).colorScheme;
    final textTheme = Theme.of(context).textTheme;

    return InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(8),
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 12),
        decoration: BoxDecoration(
          border: Border.all(color: colorScheme.outlineVariant),
          borderRadius: BorderRadius.circular(8),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              label,
              style: textTheme.labelSmall?.copyWith(
                color: colorScheme.onSurfaceVariant,
              ),
            ),
            const SizedBox(height: 4),
            Row(
              children: [
                Icon(Icons.access_time,
                    size: 16, color: colorScheme.primary),
                const SizedBox(width: 8),
                Text(
                  _formatTime(time),
                  style: textTheme.bodyLarge?.copyWith(
                    fontWeight: FontWeight.w500,
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}
