import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../../shared/models/user_profile.dart';
import '../../../../shared/providers/auth_provider.dart';
import '../controllers/profile_controller.dart';
import '../widgets/profile_header.dart';
import '../widgets/stats_row.dart';
import '../widgets/settings_tile.dart';

class ProfilePage extends ConsumerWidget {
  const ProfilePage({super.key});

  Future<void> _showSignOutDialog(BuildContext context, WidgetRef ref) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Sign Out'),
        content: const Text('Are you sure you want to sign out?'),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(context, true),
            style: FilledButton.styleFrom(
              backgroundColor: Theme.of(context).colorScheme.error,
            ),
            child: const Text('Sign Out'),
          ),
        ],
      ),
    );

    if (confirmed == true) {
      await ref.read(authStateProvider.notifier).signOut();
      if (context.mounted) {
        context.goNamed('login');
      }
    }
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final profileAsync = ref.watch(profileProvider);
    final colorScheme = Theme.of(context).colorScheme;

    return Scaffold(
      appBar: AppBar(
        title: const Text('Profile'),
        centerTitle: true,
      ),
      body: profileAsync.when(
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (error, _) => Center(
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Icon(Icons.error_outline, size: 48, color: colorScheme.error),
              const SizedBox(height: 16),
              Text(
                'Failed to load profile',
                style: Theme.of(context).textTheme.bodyLarge,
              ),
              const SizedBox(height: 8),
              Text(
                error.toString(),
                style: Theme.of(context).textTheme.bodySmall?.copyWith(
                      color: colorScheme.onSurfaceVariant,
                    ),
              ),
            ],
          ),
        ),
        data: (profile) {
          if (profile == null) {
            return const Center(child: Text('No profile found'));
          }
          return _buildProfileContent(context, ref, profile);
        },
      ),
    );
  }

  Widget _buildProfileContent(
    BuildContext context,
    WidgetRef ref,
    UserProfile profile,
  ) {
    final colorScheme = Theme.of(context).colorScheme;
    final preferences = profile.preferences ?? const UserPreferences();

    return ListView(
      children: [
        // Profile Header
        ProfileHeader(
          profile: profile,
          onEditProfile: () => context.pushNamed('edit-profile'),
        ),

        const SizedBox(height: 8),

        // Stats Row
        StatsRow(profile: profile),

        const SizedBox(height: 8),

        // Account Section
        const SettingsSectionHeader(title: 'Account'),
        SettingsTile(
          title: 'Edit Profile',
          leading: Icons.person_outline,
          onTap: () => context.pushNamed('edit-profile'),
        ),
        SettingsTile(
          title: 'Goals & Preferences',
          leading: Icons.flag_outlined,
          onTap: () => context.pushNamed('goals-preferences'),
        ),

        // Plans Section
        const SettingsSectionHeader(title: 'Plans'),
        SettingsTile(
          title: 'My Plans',
          subtitle: 'Workout, Nutrition & Recovery',
          leading: Icons.assignment_outlined,
          onTap: () => context.pushNamed('my-plans'),
        ),

        // Data Section
        const SettingsSectionHeader(title: 'Data'),
        SettingsTile(
          title: 'Connected Devices',
          leading: Icons.devices_outlined,
          onTap: () => context.pushNamed('connected-devices'),
        ),
        SettingsTile(
          title: 'Data Mode',
          subtitle: preferences.dataMode == DataMode.manual
              ? 'Manual Mode'
              : 'Default Mode',
          leading: Icons.data_usage_outlined,
          onTap: () => context.pushNamed('goals-preferences'),
        ),

        // Preferences Section
        const SettingsSectionHeader(title: 'Preferences'),
        SettingsTile(
          title: 'Notifications',
          leading: Icons.notifications_outlined,
          onTap: () => context.pushNamed('notifications-settings'),
        ),
        SettingsTile(
          title: 'Dark Mode',
          leading: Icons.dark_mode_outlined,
          trailing: Switch(
            value: preferences.darkMode,
            onChanged: (value) {
              ref.read(profileProvider.notifier).updatePreferences(
                    preferences.copyWith(darkMode: value),
                  );
            },
          ),
        ),
        SettingsTile(
          title: 'Units',
          subtitle: preferences.measurementUnit == 'metric'
              ? 'Metric'
              : 'Imperial',
          leading: Icons.straighten_outlined,
          onTap: () => context.pushNamed('settings'),
        ),
        SettingsTile(
          title: 'Language',
          subtitle: _getLanguageName(preferences.language),
          leading: Icons.language_outlined,
          onTap: () => context.pushNamed('settings'),
        ),

        // Support Section
        const SettingsSectionHeader(title: 'Support'),
        SettingsTile(
          title: 'Help & Support',
          leading: Icons.help_outline,
          onTap: () => context.pushNamed('help-support'),
        ),
        SettingsTile(
          title: 'About',
          leading: Icons.info_outline,
          onTap: () => context.pushNamed('about'),
        ),

        // Sign Out
        const SizedBox(height: 16),
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: 16),
          child: OutlinedButton(
            onPressed: () => _showSignOutDialog(context, ref),
            style: OutlinedButton.styleFrom(
              foregroundColor: colorScheme.error,
              side: BorderSide(color: colorScheme.error),
              padding: const EdgeInsets.symmetric(vertical: 12),
            ),
            child: const Text('Sign Out'),
          ),
        ),

        const SizedBox(height: 32),
      ],
    );
  }

  String _getLanguageName(String code) {
    switch (code) {
      case 'en':
        return 'English';
      case 'es':
        return 'Spanish';
      case 'fr':
        return 'French';
      default:
        return 'English';
    }
  }
}
