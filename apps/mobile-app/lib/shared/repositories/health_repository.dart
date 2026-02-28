import '../models/health_metric.dart';
import '../models/health_trend.dart';

abstract class HealthRepository {
  Future<List<HealthMetric>> getMetrics({
    required HealthMetricType type,
    DateTime? from,
    DateTime? to,
  });
  Future<Map<HealthMetricType, HealthMetric>> getTodaySummary();
  Future<HealthMetric> addMetric(HealthMetric metric);
  Future<void> syncWithDevice();
  Stream<HealthMetric> get metricStream;

  /// Fetch health trends for all metric types.
  Future<List<HealthTrend>> getTrends({String period = '7d'});
}
