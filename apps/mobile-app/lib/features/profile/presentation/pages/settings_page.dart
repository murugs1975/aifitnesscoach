import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../../shared/models/user_profile.dart';
import '../controllers/profile_controller.dart';
import '../widgets/settings_tile.dart';

class SettingsPage extends ConsumerStatefulWidget {
  const SettingsPage({super.key});

  @override
  ConsumerState<SettingsPage> createState() => _SettingsPageState();
}

class _SettingsPageState extends ConsumerState<SettingsPage> {
  bool _shareProgress = true;
  bool _anonymousMode = false;

  Future<void> _showClearCacheDialog() async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Clear Cache'),
        content: const Text(
          'This will clear all cached data. You may need to re-download some content. Continue?',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(context, true),
            child: const Text('Clear'),
          ),
        ],
      ),
    );

    if (confirmed == true && mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Cache cleared successfully')),
      );
    }
  }

  Future<void> _showDeleteAccountDialog() async {
    final firstConfirm = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Delete Account'),
        content: const Text(
          'Are you sure you want to delete your account? This action cannot be undone. All your data will be permanently removed.',
        ),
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
            child: const Text('Delete'),
          ),
        ],
      ),
    );

    if (firstConfirm != true || !mounted) return;

    final secondConfirm = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Final Confirmation'),
        content: const Text(
          'This is your last chance. Deleting your account will permanently erase all your workouts, progress, and personal data. Are you absolutely sure?',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text('Keep Account'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(context, true),
            style: FilledButton.styleFrom(
              backgroundColor: Theme.of(context).colorScheme.error,
            ),
            child: const Text('Delete Permanently'),
          ),
        ],
      ),
    );

    if (secondConfirm == true && mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
            content: Text('Account deletion requested. Processing...')),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final profileAsync = ref.watch(profileProvider);
    final colorScheme = Theme.of(context).colorScheme;

    return Scaffold(
      appBar: AppBar(
        title: const Text('Settings'),
      ),
      body: profileAsync.when(
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (error, _) => Center(child: Text('Error: $error')),
        data: (profile) {
          final preferences =
              profile?.preferences ?? const UserPreferences();

          return ListView(
            children: [
              // Appearance Section
              const SettingsSectionHeader(title: 'Appearance'),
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
                title: 'Accent Color',
                subtitle: 'Blue',
                leading: Icons.palette_outlined,
                trailing: Container(
                  width: 24,
                  height: 24,
                  decoration: BoxDecoration(
                    color: colorScheme.primary,
                    shape: BoxShape.circle,
                  ),
                ),
                onTap: () {
                  ScaffoldMessenger.of(context).showSnackBar(
                    const SnackBar(
                        content: Text('Color picker coming soon')),
                  );
                },
              ),

              // Units Section
              const SettingsSectionHeader(title: 'Units'),
              _buildRadioTile<String>(
                title: 'Metric',
                subtitle: 'kg, km, cm',
                value: 'metric',
                groupValue: preferences.measurementUnit,
                leading: Icons.straighten_outlined,
                onChanged: (value) {
                  if (value != null) {
                    ref.read(profileProvider.notifier).updatePreferences(
                          preferences.copyWith(measurementUnit: value),
                        );
                  }
                },
              ),
              _buildRadioTile<String>(
                title: 'Imperial',
                subtitle: 'lbs, mi, in',
                value: 'imperial',
                groupValue: preferences.measurementUnit,
                leading: Icons.straighten_outlined,
                onChanged: (value) {
                  if (value != null) {
                    ref.read(profileProvider.notifier).updatePreferences(
                          preferences.copyWith(measurementUnit: value),
                        );
                  }
                },
              ),

              // Language Section
              const SettingsSectionHeader(title: 'Language'),
              Padding(
                padding: const EdgeInsets.symmetric(horizontal: 16),
                child: DropdownButtonFormField<String>(
                  value: preferences.language,
                  decoration: const InputDecoration(
                    prefixIcon: Icon(Icons.language),
                    border: OutlineInputBorder(),
                  ),
                  items: const [
                    DropdownMenuItem(
                      value: 'en',
                      child: Text('English'),
                    ),
                    DropdownMenuItem(
                      value: 'es',
                      child: Text('Spanish'),
                    ),
                    DropdownMenuItem(
                      value: 'fr',
                      child: Text('French'),
                    ),
                  ],
                  onChanged: (value) {
                    if (value != null) {
                      ref.read(profileProvider.notifier).updatePreferences(
                            preferences.copyWith(language: value),
                          );
                    }
                  },
                ),
              ),

              // Privacy Section
              const SettingsSectionHeader(title: 'Privacy'),
              SettingsTile(
                title: 'Share Progress',
                subtitle: 'Allow others to see your achievements',
                leading: Icons.share_outlined,
                trailing: Switch(
                  value: _shareProgress,
                  onChanged: (value) {
                    setState(() => _shareProgress = value);
                  },
                ),
              ),
              SettingsTile(
                title: 'Anonymous Mode',
                subtitle: 'Hide your identity in leaderboards',
                leading: Icons.visibility_off_outlined,
                trailing: Switch(
                  value: _anonymousMode,
                  onChanged: (value) {
                    setState(() => _anonymousMode = value);
                  },
                ),
              ),

              // Storage Section
              const SettingsSectionHeader(title: 'Storage'),
              SettingsTile(
                title: 'Clear Cache',
                subtitle: 'Storage used: 24 MB',
                leading: Icons.storage_outlined,
                onTap: _showClearCacheDialog,
              ),

              // Danger Zone
              const SettingsSectionHeader(title: 'Danger Zone'),
              SettingsTile(
                title: 'Delete Account',
                subtitle: 'Permanently remove your account and data',
                leading: Icons.delete_forever_outlined,
                titleColor: colorScheme.error,
                trailing: Icon(
                  Icons.chevron_right,
                  color: colorScheme.error,
                ),
                onTap: _showDeleteAccountDialog,
              ),

              const SizedBox(height: 32),
            ],
          );
        },
      ),
    );
  }

  Widget _buildRadioTile<T>({
    required String title,
    String? subtitle,
    required T value,
    required T groupValue,
    required IconData leading,
    required ValueChanged<T?> onChanged,
  }) {
    return ListTile(
      leading: Icon(leading, color: Theme.of(context).colorScheme.onSurfaceVariant),
      title: Text(title),
      subtitle: subtitle != null ? Text(subtitle) : null,
      trailing: Radio<T>(
        value: value,
        groupValue: groupValue,
        onChanged: onChanged,
      ),
      onTap: () => onChanged(value),
      contentPadding: const EdgeInsets.symmetric(horizontal: 16),
    );
  }
}
