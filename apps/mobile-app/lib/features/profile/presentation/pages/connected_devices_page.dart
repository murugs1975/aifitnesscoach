import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:ai_fitness_coach/shared/models/device_link.dart';
import 'package:ai_fitness_coach/shared/providers/auth_provider.dart';
import 'package:ai_fitness_coach/shared/providers/repository_providers.dart';
import 'package:ai_fitness_coach/shared/repositories/api/api_user_repository.dart';
import '../controllers/device_sync_controller.dart';
import '../widgets/device_connection_card.dart';

/// Provider that fetches the device link for the current user.
final deviceLinkProvider = FutureProvider.autoDispose<DeviceLink?>((ref) async {
  final authState = ref.watch(authStateProvider);
  final userId = authState.user?.id;
  if (userId == null) return null;

  final repo = ref.read(userRepositoryProvider) as ApiUserRepository;
  return repo.getDeviceLink(userId);
});

class ConnectedDevicesPage extends ConsumerWidget {
  const ConnectedDevicesPage({super.key});

  void _scanForDevices(BuildContext context) {
    ScaffoldMessenger.of(context).showSnackBar(
      const SnackBar(
        content: Text('Scanning for devices...'),
        duration: Duration(seconds: 2),
      ),
    );

    Future.delayed(const Duration(seconds: 2), () {
      if (context.mounted) {
        ScaffoldMessenger.of(context).hideCurrentSnackBar();
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text('No new devices found'),
            duration: Duration(seconds: 2),
          ),
        );
      }
    });
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final devices = ref.watch(devicesProvider);
    final notifier = ref.read(devicesProvider.notifier);
    final deviceLinkAsync = ref.watch(deviceLinkProvider);

    return Scaffold(
      appBar: AppBar(
        title: const Text('Connected Devices'),
      ),
      body: Column(
        children: [
          // Linked Wearable Data Account section
          deviceLinkAsync.when(
            data: (link) => _WearableDataCard(link: link),
            loading: () => const Padding(
              padding: EdgeInsets.all(16),
              child: Center(child: CircularProgressIndicator()),
            ),
            error: (_, __) => const SizedBox.shrink(),
          ),

          Expanded(
            child: devices.isEmpty
                ? Center(
                    child: Column(
                      mainAxisAlignment: MainAxisAlignment.center,
                      children: [
                        Icon(
                          Icons.devices_outlined,
                          size: 64,
                          color: Theme.of(context).colorScheme.onSurfaceVariant,
                        ),
                        const SizedBox(height: 16),
                        Text(
                          'No devices connected',
                          style:
                              Theme.of(context).textTheme.titleMedium?.copyWith(
                                    color: Theme.of(context)
                                        .colorScheme
                                        .onSurfaceVariant,
                                  ),
                        ),
                        const SizedBox(height: 8),
                        Text(
                          'Add a device to start syncing your health data',
                          style:
                              Theme.of(context).textTheme.bodyMedium?.copyWith(
                                    color: Theme.of(context)
                                        .colorScheme
                                        .onSurfaceVariant,
                                  ),
                        ),
                      ],
                    ),
                  )
                : ListView.builder(
                    padding: const EdgeInsets.symmetric(vertical: 8),
                    itemCount: devices.length,
                    itemBuilder: (context, index) {
                      final device = devices[index];
                      return DeviceConnectionCard(
                        device: device,
                        isSyncing: notifier.isSyncing(device.id),
                        onConnect: () => notifier.connectDevice(device.id),
                        onDisconnect: () =>
                            notifier.disconnectDevice(device.id),
                        onSync: () => notifier.syncDevice(device.id),
                      );
                    },
                  ),
          ),
          Padding(
            padding: const EdgeInsets.all(16),
            child: SizedBox(
              width: double.infinity,
              child: FilledButton.icon(
                onPressed: () => _scanForDevices(context),
                icon: const Icon(Icons.add),
                label: const Text('Add Device'),
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _WearableDataCard extends StatelessWidget {
  final DeviceLink? link;
  const _WearableDataCard({this.link});

  @override
  Widget build(BuildContext context) {
    final colorScheme = Theme.of(context).colorScheme;

    return Card(
      margin: const EdgeInsets.all(16),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Icon(Icons.monitor_heart_outlined, color: colorScheme.primary),
                const SizedBox(width: 8),
                Text(
                  'Linked Wearable Data',
                  style: Theme.of(context).textTheme.titleSmall,
                ),
              ],
            ),
            const SizedBox(height: 12),
            if (link != null) ...[
              Row(
                children: [
                  Icon(Icons.check_circle, size: 16, color: colorScheme.primary),
                  const SizedBox(width: 8),
                  Text(
                    link!.deviceUserName,
                    style: Theme.of(context).textTheme.bodyLarge?.copyWith(
                          fontWeight: FontWeight.w600,
                        ),
                  ),
                ],
              ),
              const SizedBox(height: 4),
              Padding(
                padding: const EdgeInsets.only(left: 24),
                child: Text(
                  link!.deviceUserEmail,
                  style: Theme.of(context).textTheme.bodySmall?.copyWith(
                        color: colorScheme.onSurfaceVariant,
                      ),
                ),
              ),
            ] else ...[
              Text(
                'No wearable data account linked.',
                style: Theme.of(context).textTheme.bodyMedium?.copyWith(
                      color: colorScheme.onSurfaceVariant,
                    ),
              ),
              const SizedBox(height: 4),
              Text(
                'Contact your administrator to link your wearable data.',
                style: Theme.of(context).textTheme.bodySmall?.copyWith(
                      color: colorScheme.onSurfaceVariant,
                    ),
              ),
            ],
          ],
        ),
      ),
    );
  }
}
