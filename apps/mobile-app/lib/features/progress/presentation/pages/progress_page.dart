import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'package:ai_fitness_coach/core/theme/app_theme.dart';

import '../controllers/progress_controller.dart';
import 'health_tab.dart';
import 'nutrition_tab.dart';
import 'overview_tab.dart';
import 'weight_tab.dart';
import 'workouts_tab.dart';

/// Main progress/analytics page with 4 tabs: Overview, Weight, Workouts, Health.
/// Includes a date range picker button in the app bar.
class ProgressPage extends ConsumerStatefulWidget {
  const ProgressPage({super.key});

  @override
  ConsumerState<ProgressPage> createState() => _ProgressPageState();
}

class _ProgressPageState extends ConsumerState<ProgressPage>
    with TickerProviderStateMixin {
  late final TabController _tabController;

  static const _tabs = [
    Tab(text: 'Overview'),
    Tab(text: 'Weight'),
    Tab(text: 'Workouts'),
    Tab(text: 'Health'),
    Tab(text: 'Nutrition'),
  ];

  @override
  void initState() {
    super.initState();
    _tabController = TabController(length: _tabs.length, vsync: this);
  }

  @override
  void dispose() {
    _tabController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final dateRange = ref.watch(selectedDateRangeProvider);
    final theme = Theme.of(context);

    return Scaffold(
      appBar: AppBar(
        title: const Text('Progress'),
        actions: [
          // Date range picker button
          TextButton.icon(
            onPressed: () => _pickDateRange(context, ref, dateRange),
            icon: const Icon(Icons.date_range, size: 18),
            label: Text(
              _formatDateRange(dateRange),
              style: theme.textTheme.labelMedium,
            ),
          ),
          const SizedBox(width: 4),
        ],
        bottom: TabBar(
          controller: _tabController,
          tabs: _tabs,
          labelColor: AppTheme.primaryColor,
          unselectedLabelColor: theme.colorScheme.onSurfaceVariant,
          indicatorColor: AppTheme.primaryColor,
          indicatorSize: TabBarIndicatorSize.label,
        ),
      ),
      body: TabBarView(
        controller: _tabController,
        children: const [
          OverviewTab(),
          WeightTab(),
          WorkoutsTab(),
          HealthTab(),
          NutritionTab(),
        ],
      ),
    );
  }

  Future<void> _pickDateRange(
    BuildContext context,
    WidgetRef ref,
    DateTimeRange currentRange,
  ) async {
    final now = DateTime.now();
    final picked = await showDateRangePicker(
      context: context,
      firstDate: now.subtract(const Duration(days: 365)),
      lastDate: now,
      initialDateRange: currentRange,
      builder: (context, child) {
        return Theme(
          data: Theme.of(context).copyWith(
            colorScheme: Theme.of(context).colorScheme.copyWith(
                  primary: AppTheme.primaryColor,
                ),
          ),
          child: child!,
        );
      },
    );

    if (picked != null) {
      ref.read(selectedDateRangeProvider.notifier).state = picked;
      // Invalidate providers so they re-fetch with the new range.
      ref.invalidate(progressDataProvider);
      ref.invalidate(weeklyCountsProvider);
      ref.invalidate(healthMetricsForTypeProvider);
    }
  }

  String _formatDateRange(DateTimeRange range) {
    final daysDiff = range.end.difference(range.start).inDays;
    if (daysDiff <= 7) return 'Last 7 days';
    if (daysDiff <= 14) return 'Last 2 weeks';
    if (daysDiff <= 31) return 'Last 30 days';
    if (daysDiff <= 62) return 'Last 2 months';
    if (daysDiff <= 93) return 'Last 3 months';
    return '${_shortDate(range.start)} - ${_shortDate(range.end)}';
  }

  String _shortDate(DateTime date) {
    const months = [
      'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
      'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec',
    ];
    return '${months[date.month - 1]} ${date.day}';
  }
}
