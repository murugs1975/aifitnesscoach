import 'package:flutter_riverpod/flutter_riverpod.dart';

/// User-friendly labels for each backend service.
const serviceLabels = <String, String>{
  'user': 'Profile',
  'health': 'Health Tracking',
  'coaching': 'Workouts',
  'chat': 'AI Coach Chat',
  'voice': 'Voice',
  'ml': 'Insights',
  'admin': 'Admin',
  'knowledge': 'Knowledge Base',
};

/// Represents a single failed API endpoint.
class FailedEndpoint {
  final String service;
  final String method;
  final String path;
  final int? statusCode;
  final DateTime timestamp;

  FailedEndpoint({
    required this.service,
    required this.method,
    required this.path,
    this.statusCode,
  }) : timestamp = DateTime.now();

  String get key => '${method.toUpperCase()} $path';
}

/// Summary of a failed service for display in the banner.
class FailedService {
  final String id;
  final String label;
  final int endpointCount;

  const FailedService({
    required this.id,
    required this.label,
    required this.endpointCount,
  });
}

/// Tracks per-endpoint API failures across all services.
///
/// Each failed API call is recorded with its service, HTTP method, path,
/// and status code. The [ConnectionBanner] widget watches [apiStatusProvider]
/// to show a user-friendly list of which features are unavailable.
class ApiStatusNotifier extends StateNotifier<List<FailedEndpoint>> {
  ApiStatusNotifier() : super([]);

  /// Record a failed API call.
  void addFailure(String service, String method, String path,
      {int? statusCode}) {
    final key = '${method.toUpperCase()} $path';
    final updated = state.where((e) => e.key != key).toList();
    updated.add(FailedEndpoint(
      service: service,
      method: method.toUpperCase(),
      path: path,
      statusCode: statusCode,
    ));
    state = updated;
  }

  /// Clear a previously failed endpoint (API recovered).
  void removeFailure(String method, String path) {
    final key = '${method.toUpperCase()} $path';
    final newState = state.where((e) => e.key != key).toList();
    if (newState.length != state.length) {
      state = newState;
    }
  }

  void clearAll() {
    if (state.isNotEmpty) state = [];
  }

  bool get hasFailures => state.isNotEmpty;
}

/// Provides the list of currently failed endpoints.
final apiStatusProvider =
    StateNotifierProvider<ApiStatusNotifier, List<FailedEndpoint>>((ref) {
  return ApiStatusNotifier();
});

/// Provides a de-duplicated, user-friendly list of failed services.
final failedServicesProvider = Provider<List<FailedService>>((ref) {
  final endpoints = ref.watch(apiStatusProvider);
  final grouped = <String, int>{};
  for (final ep in endpoints) {
    grouped[ep.service] = (grouped[ep.service] ?? 0) + 1;
  }
  return grouped.entries
      .map((e) => FailedService(
            id: e.key,
            label: serviceLabels[e.key] ?? e.key,
            endpointCount: e.value,
          ))
      .toList();
});

/// Convenience: `true` when any endpoint has failed.
final apiDownProvider = Provider<bool>((ref) {
  return ref.watch(apiStatusProvider).isNotEmpty;
});
