import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:ai_fitness_coach/core/network/api_status.dart';

/// Icons for each service shown in the expanded banner.
const _serviceIcons = <String, IconData>{
  'user': Icons.person_outline,
  'health': Icons.favorite_outline,
  'coaching': Icons.fitness_center,
  'chat': Icons.chat_bubble_outline,
  'voice': Icons.mic_none,
  'ml': Icons.insights,
  'admin': Icons.admin_panel_settings_outlined,
  'knowledge': Icons.menu_book_outlined,
};

/// Status label from HTTP status code.
String _statusLabel(int? code) {
  if (code == null) return 'Connection Error';
  switch (code) {
    case 500:
      return '500 Server Error';
    case 502:
      return '502 Bad Gateway';
    case 503:
      return '503 Unavailable';
    case 504:
      return '504 Timeout';
    default:
      return '$code Error';
  }
}

/// End-user-friendly banner that shows which features are temporarily
/// unavailable, with expandable service and endpoint details.
class ConnectionBanner extends ConsumerStatefulWidget {
  const ConnectionBanner({super.key});

  @override
  ConsumerState<ConnectionBanner> createState() => _ConnectionBannerState();
}

class _ConnectionBannerState extends ConsumerState<ConnectionBanner> {
  bool _expanded = false;

  @override
  Widget build(BuildContext context) {
    final services = ref.watch(failedServicesProvider);
    final endpoints = ref.watch(apiStatusProvider);

    if (services.isEmpty) return const SizedBox.shrink();

    final count = services.length;
    final names = services.map((s) => s.label).join(', ');

    // Group endpoints by service for the detail view
    final grouped = <String, List<FailedEndpoint>>{};
    for (final ep in endpoints) {
      grouped.putIfAbsent(ep.service, () => []).add(ep);
    }

    return Material(
      child: Container(
        width: double.infinity,
        color: Colors.amber.shade50,
        child: SafeArea(
          bottom: false,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              // Header row — always visible
              InkWell(
                onTap: () => setState(() => _expanded = !_expanded),
                child: Padding(
                  padding:
                      const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
                  child: Row(
                    children: [
                      Icon(Icons.cloud_off_outlined,
                          size: 18, color: Colors.amber.shade800),
                      const SizedBox(width: 10),
                      Expanded(
                        child: Text(
                          count == 1
                              ? '$names is temporarily unavailable'
                              : '$count features temporarily unavailable',
                          style: TextStyle(
                            fontSize: 13,
                            fontWeight: FontWeight.w500,
                            color: Colors.amber.shade900,
                          ),
                        ),
                      ),
                      Icon(
                        _expanded
                            ? Icons.keyboard_arrow_up
                            : Icons.keyboard_arrow_down,
                        size: 20,
                        color: Colors.amber.shade700,
                      ),
                    ],
                  ),
                ),
              ),

              // Expanded — show service + endpoint details
              if (_expanded) ...[
                Divider(height: 1, color: Colors.amber.shade200),
                Padding(
                  padding: const EdgeInsets.fromLTRB(16, 8, 16, 4),
                  child: Align(
                    alignment: Alignment.centerLeft,
                    child: Text(
                      'Some features temporarily unavailable:',
                      style: TextStyle(
                        fontSize: 11,
                        color: Colors.amber.shade800,
                        fontWeight: FontWeight.w500,
                      ),
                    ),
                  ),
                ),
                ...grouped.entries.map((entry) {
                  final serviceId = entry.key;
                  final serviceEndpoints = entry.value;
                  final label = serviceLabels[serviceId] ?? serviceId;
                  final icon =
                      _serviceIcons[serviceId] ?? Icons.extension_outlined;

                  return Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      // Service header
                      Padding(
                        padding: const EdgeInsets.symmetric(
                            horizontal: 16, vertical: 6),
                        child: Row(
                          children: [
                            Icon(icon,
                                size: 16, color: Colors.amber.shade700),
                            const SizedBox(width: 8),
                            Text(
                              label,
                              style: TextStyle(
                                fontSize: 13,
                                fontWeight: FontWeight.w600,
                                color: Colors.amber.shade900,
                              ),
                            ),
                            const SizedBox(width: 8),
                            Container(
                              padding: const EdgeInsets.symmetric(
                                  horizontal: 8, vertical: 2),
                              decoration: BoxDecoration(
                                color: Colors.amber.shade100,
                                borderRadius: BorderRadius.circular(10),
                              ),
                              child: Text(
                                'Offline',
                                style: TextStyle(
                                  fontSize: 10,
                                  fontWeight: FontWeight.w600,
                                  color: Colors.amber.shade800,
                                ),
                              ),
                            ),
                          ],
                        ),
                      ),
                      // Endpoint details under each service
                      ...serviceEndpoints.map((ep) => Padding(
                            padding: const EdgeInsets.only(
                                left: 44, right: 16, bottom: 3),
                            child: Row(
                              children: [
                                Container(
                                  padding: const EdgeInsets.symmetric(
                                      horizontal: 4, vertical: 1),
                                  decoration: BoxDecoration(
                                    color: Colors.amber.shade100,
                                    borderRadius: BorderRadius.circular(3),
                                  ),
                                  child: Text(
                                    ep.method,
                                    style: TextStyle(
                                      fontSize: 9,
                                      fontWeight: FontWeight.w700,
                                      fontFamily: 'monospace',
                                      color: Colors.amber.shade800,
                                    ),
                                  ),
                                ),
                                const SizedBox(width: 6),
                                Expanded(
                                  child: Text(
                                    ep.path,
                                    style: TextStyle(
                                      fontSize: 11,
                                      fontFamily: 'monospace',
                                      color: Colors.amber.shade700,
                                    ),
                                    overflow: TextOverflow.ellipsis,
                                  ),
                                ),
                                const SizedBox(width: 6),
                                Text(
                                  _statusLabel(ep.statusCode),
                                  style: TextStyle(
                                    fontSize: 10,
                                    color: Colors.amber.shade600,
                                  ),
                                ),
                              ],
                            ),
                          )),
                    ],
                  );
                }),
                const SizedBox(height: 8),
              ],
            ],
          ),
        ),
      ),
    );
  }
}
