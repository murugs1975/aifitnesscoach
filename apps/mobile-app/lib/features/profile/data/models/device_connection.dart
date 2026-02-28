import 'package:flutter/material.dart';

enum DeviceType {
  fitbit,
  appleWatch,
  garmin,
  samsungHealth,
  googleFit,
  other;

  String get label {
    switch (this) {
      case DeviceType.fitbit:
        return 'Fitbit';
      case DeviceType.appleWatch:
        return 'Apple Watch';
      case DeviceType.garmin:
        return 'Garmin';
      case DeviceType.samsungHealth:
        return 'Samsung Health';
      case DeviceType.googleFit:
        return 'Google Fit';
      case DeviceType.other:
        return 'Other';
    }
  }

  IconData get icon {
    switch (this) {
      case DeviceType.fitbit:
        return Icons.watch;
      case DeviceType.appleWatch:
        return Icons.watch;
      case DeviceType.garmin:
        return Icons.watch;
      case DeviceType.samsungHealth:
        return Icons.phone_android;
      case DeviceType.googleFit:
        return Icons.phone_android;
      case DeviceType.other:
        return Icons.devices_other;
    }
  }
}

class DeviceConnection {
  final String id;
  final String name;
  final DeviceType type;
  final bool isConnected;
  final DateTime? lastSyncAt;
  final int? batteryLevel;

  const DeviceConnection({
    required this.id,
    required this.name,
    required this.type,
    this.isConnected = false,
    this.lastSyncAt,
    this.batteryLevel,
  });

  DeviceConnection copyWith({
    String? id,
    String? name,
    DeviceType? type,
    bool? isConnected,
    DateTime? lastSyncAt,
    int? batteryLevel,
  }) {
    return DeviceConnection(
      id: id ?? this.id,
      name: name ?? this.name,
      type: type ?? this.type,
      isConnected: isConnected ?? this.isConnected,
      lastSyncAt: lastSyncAt ?? this.lastSyncAt,
      batteryLevel: batteryLevel ?? this.batteryLevel,
    );
  }
}
