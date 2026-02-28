import 'package:flutter/material.dart';

import '../../data/models/device_connection.dart';

class DeviceConnectionCard extends StatelessWidget {
  final DeviceConnection device;
  final bool isSyncing;
  final VoidCallback onConnect;
  final VoidCallback onDisconnect;
  final VoidCallback onSync;

  const DeviceConnectionCard({
    super.key,
    required this.device,
    required this.isSyncing,
    required this.onConnect,
    required this.onDisconnect,
    required this.onSync,
  });

  String _formatLastSync(DateTime? lastSync) {
    if (lastSync == null) return 'Never synced';

    final now = DateTime.now();
    final difference = now.difference(lastSync);

    if (difference.inMinutes < 1) {
      return 'Just now';
    } else if (difference.inMinutes < 60) {
      final mins = difference.inMinutes;
      return '$mins ${mins == 1 ? 'minute' : 'minutes'} ago';
    } else if (difference.inHours < 24) {
      final hours = difference.inHours;
      return '$hours ${hours == 1 ? 'hour' : 'hours'} ago';
    } else {
      final days = difference.inDays;
      return '$days ${days == 1 ? 'day' : 'days'} ago';
    }
  }

  Widget _buildBatteryIndicator(BuildContext context, int level) {
    final colorScheme = Theme.of(context).colorScheme;
    Color batteryColor;
    IconData batteryIcon;

    if (level > 60) {
      batteryColor = Colors.green;
      batteryIcon = Icons.battery_full;
    } else if (level > 20) {
      batteryColor = Colors.orange;
      batteryIcon = Icons.battery_3_bar;
    } else {
      batteryColor = colorScheme.error;
      batteryIcon = Icons.battery_1_bar;
    }

    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Icon(batteryIcon, size: 16, color: batteryColor),
        const SizedBox(width: 4),
        Text(
          '$level%',
          style: Theme.of(context).textTheme.bodySmall?.copyWith(
                color: batteryColor,
              ),
        ),
      ],
    );
  }

  @override
  Widget build(BuildContext context) {
    final colorScheme = Theme.of(context).colorScheme;
    final textTheme = Theme.of(context).textTheme;

    return Card(
      margin: const EdgeInsets.symmetric(horizontal: 16, vertical: 6),
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Container(
                  width: 48,
                  height: 48,
                  decoration: BoxDecoration(
                    color: device.isConnected
                        ? colorScheme.primaryContainer
                        : colorScheme.surfaceContainerHighest,
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: Icon(
                    device.type.icon,
                    color: device.isConnected
                        ? colorScheme.onPrimaryContainer
                        : colorScheme.onSurfaceVariant,
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        device.name,
                        style: textTheme.titleMedium?.copyWith(
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                      const SizedBox(height: 2),
                      Row(
                        children: [
                          Container(
                            width: 8,
                            height: 8,
                            decoration: BoxDecoration(
                              shape: BoxShape.circle,
                              color: device.isConnected
                                  ? Colors.green
                                  : colorScheme.outline,
                            ),
                          ),
                          const SizedBox(width: 6),
                          Text(
                            device.isConnected ? 'Connected' : 'Disconnected',
                            style: textTheme.bodySmall?.copyWith(
                              color: device.isConnected
                                  ? Colors.green
                                  : colorScheme.onSurfaceVariant,
                            ),
                          ),
                        ],
                      ),
                    ],
                  ),
                ),
                if (device.batteryLevel != null && device.isConnected)
                  _buildBatteryIndicator(context, device.batteryLevel!),
              ],
            ),
            if (device.isConnected) ...[
              const SizedBox(height: 12),
              Row(
                children: [
                  Icon(
                    Icons.sync,
                    size: 14,
                    color: colorScheme.onSurfaceVariant,
                  ),
                  const SizedBox(width: 4),
                  Text(
                    'Last synced: ${_formatLastSync(device.lastSyncAt)}',
                    style: textTheme.bodySmall?.copyWith(
                      color: colorScheme.onSurfaceVariant,
                    ),
                  ),
                ],
              ),
            ],
            const SizedBox(height: 12),
            Row(
              mainAxisAlignment: MainAxisAlignment.end,
              children: [
                if (device.isConnected) ...[
                  OutlinedButton.icon(
                    onPressed: isSyncing ? null : onSync,
                    icon: isSyncing
                        ? const SizedBox(
                            width: 16,
                            height: 16,
                            child: CircularProgressIndicator(strokeWidth: 2),
                          )
                        : const Icon(Icons.sync, size: 18),
                    label: Text(isSyncing ? 'Syncing...' : 'Sync'),
                  ),
                  const SizedBox(width: 8),
                  FilledButton.tonal(
                    onPressed: isSyncing ? null : onDisconnect,
                    child: const Text('Disconnect'),
                  ),
                ] else
                  FilledButton.icon(
                    onPressed: isSyncing ? null : onConnect,
                    icon: isSyncing
                        ? const SizedBox(
                            width: 16,
                            height: 16,
                            child: CircularProgressIndicator(
                              strokeWidth: 2,
                              color: Colors.white,
                            ),
                          )
                        : const Icon(Icons.link, size: 18),
                    label: Text(isSyncing ? 'Connecting...' : 'Connect'),
                  ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}
