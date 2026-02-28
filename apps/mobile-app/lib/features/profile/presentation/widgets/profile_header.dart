import 'package:flutter/material.dart';

import '../../../../shared/models/user_profile.dart';

class ProfileHeader extends StatelessWidget {
  final UserProfile profile;
  final VoidCallback onEditProfile;

  const ProfileHeader({
    super.key,
    required this.profile,
    required this.onEditProfile,
  });

  String _getInitials() {
    final name = profile.displayName ?? profile.email;
    final parts = name.trim().split(' ');
    if (parts.length >= 2) {
      return '${parts[0][0]}${parts[1][0]}'.toUpperCase();
    }
    return name.isNotEmpty ? name[0].toUpperCase() : '?';
  }

  @override
  Widget build(BuildContext context) {
    final colorScheme = Theme.of(context).colorScheme;
    final textTheme = Theme.of(context).textTheme;

    return Column(
      children: [
        const SizedBox(height: 24),
        GestureDetector(
          onTap: () {
            // Hero animation placeholder for full-screen avatar view
            if (profile.photoUrl != null) {
              showDialog(
                context: context,
                builder: (context) => Dialog(
                  backgroundColor: Colors.transparent,
                  child: Hero(
                    tag: 'profile-avatar',
                    child: CircleAvatar(
                      radius: 120,
                      backgroundImage: NetworkImage(profile.photoUrl!),
                    ),
                  ),
                ),
              );
            }
          },
          child: Hero(
            tag: 'profile-avatar',
            child: CircleAvatar(
              radius: 40,
              backgroundColor: colorScheme.primaryContainer,
              backgroundImage: profile.photoUrl != null
                  ? NetworkImage(profile.photoUrl!)
                  : null,
              child: profile.photoUrl == null
                  ? Text(
                      _getInitials(),
                      style: textTheme.headlineMedium?.copyWith(
                        color: colorScheme.onPrimaryContainer,
                        fontWeight: FontWeight.bold,
                      ),
                    )
                  : null,
            ),
          ),
        ),
        const SizedBox(height: 12),
        Text(
          profile.displayName ?? 'No Name',
          style: textTheme.titleLarge?.copyWith(
            fontWeight: FontWeight.bold,
          ),
        ),
        const SizedBox(height: 4),
        Text(
          profile.email,
          style: textTheme.bodyMedium?.copyWith(
            color: colorScheme.onSurfaceVariant,
          ),
        ),
        const SizedBox(height: 8),
        TextButton(
          onPressed: onEditProfile,
          child: const Text('Edit Profile'),
        ),
        const SizedBox(height: 8),
      ],
    );
  }
}
