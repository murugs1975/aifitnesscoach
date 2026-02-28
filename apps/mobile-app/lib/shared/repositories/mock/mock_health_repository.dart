import 'dart:async';
import 'dart:math';
import '../../models/health_metric.dart';
import '../../models/health_trend.dart';
import '../health_repository.dart';

class MockHealthRepository implements HealthRepository {
  final Map<HealthMetricType, List<HealthMetric>> _metrics = {};
  final StreamController<HealthMetric> _metricStreamController =
      StreamController<HealthMetric>.broadcast();

  MockHealthRepository() {
    _generateHistoricalData();
  }

  void _generateHistoricalData() {
    final random = Random(42); // Reproducible randomness
    final now = DateTime.now();

    for (int dayOffset = 29; dayOffset >= 0; dayOffset--) {
      final date = now.subtract(Duration(days: dayOffset));
      final dayOfWeek = date.weekday;
      final isWeekend = dayOfWeek == DateTime.saturday || dayOfWeek == DateTime.sunday;

      // Steps: weekdays 7000-12000, weekends 4000-8000
      final steps = isWeekend
          ? 4000 + random.nextInt(4001)
          : 7000 + random.nextInt(5001);
      _addMetricToHistory(HealthMetric(
        id: 'steps-$dayOffset',
        type: HealthMetricType.steps,
        value: steps.toDouble(),
        unit: 'steps',
        timestamp: date,
        source: _getSource(dayOffset),
      ));

      // Heart rate: resting 58-68 bpm with daily variance
      final heartRate = 58 + random.nextInt(11) + (random.nextDouble() * 2 - 1);
      _addMetricToHistory(HealthMetric(
        id: 'hr-$dayOffset',
        type: HealthMetricType.heartRate,
        value: heartRate,
        unit: 'bpm',
        timestamp: date,
        source: _getSource(dayOffset),
      ));

      // Calories: 1800-2500 correlated with steps
      final calories = 1800 + ((steps - 4000) / 8000 * 700).round();
      _addMetricToHistory(HealthMetric(
        id: 'cal-$dayOffset',
        type: HealthMetricType.calories,
        value: calories.toDouble(),
        unit: 'kcal',
        timestamp: date,
        source: _getSource(dayOffset),
      ));

      // Distance: 3-10 km correlated with steps
      final distance = 3.0 + ((steps - 4000) / 8000 * 7);
      _addMetricToHistory(HealthMetric(
        id: 'dist-$dayOffset',
        type: HealthMetricType.distance,
        value: distance,
        unit: 'km',
        timestamp: date,
        source: _getSource(dayOffset),
      ));

      // Active minutes: 20-60 min
      final activeMinutes = 20 + random.nextInt(41);
      _addMetricToHistory(HealthMetric(
        id: 'active-$dayOffset',
        type: HealthMetricType.activeMinutes,
        value: activeMinutes.toDouble(),
        unit: 'minutes',
        timestamp: date,
        source: _getSource(dayOffset),
      ));

      // Sleep: 6.0-8.5 hours
      final sleep = 6.0 + random.nextDouble() * 2.5;
      _addMetricToHistory(HealthMetric(
        id: 'sleep-$dayOffset',
        type: HealthMetricType.sleep,
        value: double.parse(sleep.toStringAsFixed(1)),
        unit: 'hours',
        timestamp: date.subtract(const Duration(hours: 8)),
        source: _getSource(dayOffset),
      ));

      // Weight: Start at 75.0kg, decrease by ~0.07kg/day with ±0.3 random variance
      final baseWeight = 75.0 - (dayOffset * 0.07);
      final weight = baseWeight + (random.nextDouble() * 0.6 - 0.3);
      _addMetricToHistory(HealthMetric(
        id: 'weight-$dayOffset',
        type: HealthMetricType.weight,
        value: double.parse(weight.toStringAsFixed(1)),
        unit: 'kg',
        timestamp: date,
        source: null, // Manual entry
      ));

      // Body fat: Start at 22%, decrease by ~0.03%/day
      final bodyFat = 22.0 - (dayOffset * 0.03) + (random.nextDouble() * 0.2 - 0.1);
      _addMetricToHistory(HealthMetric(
        id: 'bf-$dayOffset',
        type: HealthMetricType.bodyFat,
        value: double.parse(bodyFat.toStringAsFixed(1)),
        unit: '%',
        timestamp: date,
        source: null, // Manual entry
      ));

      // Hydration: 1500-2500 ml
      final hydration = 1500 + random.nextInt(1001);
      _addMetricToHistory(HealthMetric(
        id: 'hydration-$dayOffset',
        type: HealthMetricType.hydration,
        value: hydration.toDouble(),
        unit: 'ml',
        timestamp: date,
        source: null, // Manual entry
      ));

      // Blood pressure: systolic 110-125, diastolic 70-80
      final systolic = 110 + random.nextInt(16);
      _addMetricToHistory(HealthMetric(
        id: 'bp-$dayOffset',
        type: HealthMetricType.bloodPressure,
        value: systolic.toDouble(),
        unit: 'mmHg',
        timestamp: date,
        source: null, // Manual entry
      ));

      // Blood glucose: 80-100 mg/dL
      final glucose = 80 + random.nextInt(21);
      _addMetricToHistory(HealthMetric(
        id: 'glucose-$dayOffset',
        type: HealthMetricType.bloodGlucose,
        value: glucose.toDouble(),
        unit: 'mg/dL',
        timestamp: date,
        source: null, // Manual entry
      ));
    }
  }

  String? _getSource(int dayOffset) {
    final mod = dayOffset % 3;
    switch (mod) {
      case 0:
        return 'Apple Health';
      case 1:
        return 'Fitbit';
      default:
        return null;
    }
  }

  void _addMetricToHistory(HealthMetric metric) {
    _metrics.putIfAbsent(metric.type, () => []).add(metric);
  }

  @override
  Future<Map<HealthMetricType, HealthMetric>> getTodaySummary() async {
    await Future.delayed(const Duration(milliseconds: 250));

    final summary = <HealthMetricType, HealthMetric>{};

    for (final type in HealthMetricType.values) {
      final metricsForType = _metrics[type];
      if (metricsForType != null && metricsForType.isNotEmpty) {
        // Get the latest metric for this type
        summary[type] = metricsForType.last;
      }
    }

    return summary;
  }

  @override
  Future<List<HealthMetric>> getMetrics({
    required HealthMetricType type,
    DateTime? from,
    DateTime? to,
  }) async {
    await Future.delayed(const Duration(milliseconds: 350));

    final metricsForType = _metrics[type] ?? [];
    var filtered = metricsForType.where((_) => true);

    if (from != null) {
      filtered = filtered.where(
        (m) => m.timestamp.isAfter(from) ||
               m.timestamp.isAtSameMomentAs(from),
      );
    }

    if (to != null) {
      filtered = filtered.where(
        (m) => m.timestamp.isBefore(to) ||
               m.timestamp.isAtSameMomentAs(to),
      );
    }

    return filtered.toList()..sort((a, b) => a.timestamp.compareTo(b.timestamp));
  }

  @override
  Future<HealthMetric> addMetric(HealthMetric metric) async {
    await Future.delayed(const Duration(milliseconds: 200));

    _metrics.putIfAbsent(metric.type, () => []).add(metric);
    _metricStreamController.add(metric);

    return metric;
  }

  @override
  Future<void> syncWithDevice() async {
    await Future.delayed(const Duration(milliseconds: 1500));

    final random = Random();
    final now = DateTime.now();

    // Generate a few new metrics from the device
    final newMetrics = [
      HealthMetric(
        id: 'sync-steps-${now.millisecondsSinceEpoch}',
        type: HealthMetricType.steps,
        value: (8000 + random.nextInt(3000)).toDouble(),
        unit: 'steps',
        timestamp: now,
        source: 'Device Sync',
      ),
      HealthMetric(
        id: 'sync-hr-${now.millisecondsSinceEpoch}',
        type: HealthMetricType.heartRate,
        value: 62 + random.nextDouble() * 8,
        unit: 'bpm',
        timestamp: now,
        source: 'Device Sync',
      ),
      HealthMetric(
        id: 'sync-cal-${now.millisecondsSinceEpoch}',
        type: HealthMetricType.calories,
        value: (2000 + random.nextInt(400)).toDouble(),
        unit: 'kcal',
        timestamp: now,
        source: 'Device Sync',
      ),
    ];

    for (final metric in newMetrics) {
      _metrics.putIfAbsent(metric.type, () => []).add(metric);
      _metricStreamController.add(metric);
    }
  }

  @override
  Stream<HealthMetric> get metricStream => _metricStreamController.stream;

  @override
  Future<List<HealthTrend>> getTrends({String period = '7d'}) async {
    await Future.delayed(const Duration(milliseconds: 300));
    return [
      HealthTrend(
        metricType: 'steps',
        period: period,
        statistics: const TrendStatistics(
          average: 8500,
          minVal: 4200,
          maxVal: 12000,
          trend: 'increasing',
          trendPercentage: 12.5,
        ),
      ),
      HealthTrend(
        metricType: 'calories',
        period: period,
        statistics: const TrendStatistics(
          average: 2100,
          minVal: 1800,
          maxVal: 2500,
          trend: 'stable',
          trendPercentage: 1.2,
        ),
      ),
      HealthTrend(
        metricType: 'heart_rate',
        period: period,
        statistics: const TrendStatistics(
          average: 63,
          minVal: 58,
          maxVal: 68,
          trend: 'decreasing',
          trendPercentage: -3.1,
        ),
      ),
    ];
  }

  void dispose() {
    _metricStreamController.close();
  }
}
