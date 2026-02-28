import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../data/models/device_connection.dart';

final devicesProvider =
    StateNotifierProvider<DeviceSyncNotifier, List<DeviceConnection>>((ref) {
  return DeviceSyncNotifier();
});

class DeviceSyncNotifier extends StateNotifier<List<DeviceConnection>> {
  final Map<String, bool> _syncingState = {};

  DeviceSyncNotifier()
      : super([
          DeviceConnection(
            id: 'fitbit-001',
            name: 'Fitbit Charge 5',
            type: DeviceType.fitbit,
            isConnected: true,
            lastSyncAt: DateTime.now().subtract(const Duration(hours: 2)),
            batteryLevel: 78,
          ),
          const DeviceConnection(
            id: 'apple-watch-001',
            name: 'Apple Watch Series 9',
            type: DeviceType.appleWatch,
            isConnected: false,
            lastSyncAt: null,
            batteryLevel: null,
          ),
          DeviceConnection(
            id: 'google-fit-001',
            name: 'Google Fit',
            type: DeviceType.googleFit,
            isConnected: true,
            lastSyncAt: DateTime.now().subtract(const Duration(minutes: 30)),
            batteryLevel: null,
          ),
        ]);

  bool isSyncing(String deviceId) => _syncingState[deviceId] ?? false;

  Future<void> connectDevice(String id) async {
    final index = state.indexWhere((d) => d.id == id);
    if (index == -1) return;

    _syncingState[id] = true;
    state = [...state];

    await Future<void>.delayed(const Duration(milliseconds: 1500));

    final updated = state[index].copyWith(
      isConnected: true,
      lastSyncAt: DateTime.now(),
      batteryLevel: state[index].type == DeviceType.googleFit ||
              state[index].type == DeviceType.samsungHealth
          ? null
          : 85,
    );

    final newState = [...state];
    newState[index] = updated;
    _syncingState[id] = false;
    state = newState;
  }

  void disconnectDevice(String id) {
    final index = state.indexWhere((d) => d.id == id);
    if (index == -1) return;

    final updated = state[index].copyWith(
      isConnected: false,
    );

    final newState = [...state];
    newState[index] = updated;
    state = newState;
  }

  Future<void> syncDevice(String id) async {
    final index = state.indexWhere((d) => d.id == id);
    if (index == -1) return;
    if (!state[index].isConnected) return;

    _syncingState[id] = true;
    state = [...state];

    await Future<void>.delayed(const Duration(seconds: 2));

    final updated = state[index].copyWith(
      lastSyncAt: DateTime.now(),
    );

    final newState = [...state];
    newState[index] = updated;
    _syncingState[id] = false;
    state = newState;
  }
}
