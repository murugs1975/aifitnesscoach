import 'dart:async';

import 'package:dio/dio.dart';
import 'package:ai_fitness_coach/core/network/api_status.dart';
import 'package:ai_fitness_coach/core/network/api_client.dart';
import '../../models/health_metric.dart';
import '../../models/health_trend.dart';
import '../health_repository.dart';

class ApiHealthRepository implements HealthRepository {
  final Dio _dio;
  final String _userId;
  final _metricStreamController = StreamController<HealthMetric>.broadcast();

  ApiHealthRepository(ApiStatusNotifier status, {required String userId})
      : _dio = createDioForService('health', status: status),
        _userId = userId;

  @override
  Future<List<HealthMetric>> getMetrics({
    required HealthMetricType type,
    DateTime? from,
    DateTime? to,
  }) async {
    try {
      final queryParams = <String, dynamic>{
        'type': type.name,
      };
      if (from != null) queryParams['from'] = from.toIso8601String();
      if (to != null) queryParams['to'] = to.toIso8601String();

      final response = await _dio.get(
        '/health/$_userId/metrics',
        queryParameters: queryParams,
      );

      // API returns {items: [...], total, limit, offset, has_more} wrapper
      final responseData = response.data;
      final List<dynamic> list;
      if (responseData is Map<String, dynamic> &&
          responseData.containsKey('items')) {
        list = responseData['items'] as List<dynamic>;
      } else if (responseData is List<dynamic>) {
        list = responseData;
      } else {
        return [];
      }
      return list
          .map((e) => HealthMetric.fromJson(e as Map<String, dynamic>))
          .toList();
    } on DioException {
      return [];
    }
  }

  /// Map from summary field name to (HealthMetricType, value key, unit).
  static const _summaryFields = <String, (HealthMetricType, String, String)>{
    'steps': (HealthMetricType.steps, 'total', 'steps'),
    'calories': (HealthMetricType.calories, 'total', 'kcal'),
    'sleep': (HealthMetricType.sleep, 'duration_minutes', 'min'),
    'heart_rate': (HealthMetricType.heartRate, 'resting', 'bpm'),
    'active_minutes': (HealthMetricType.activeMinutes, 'total', 'min'),
    'weight': (HealthMetricType.weight, 'value', 'kg'),
  };

  @override
  Future<Map<HealthMetricType, HealthMetric>> getTodaySummary() async {
    try {
      final response = await _dio.get('/health/$_userId/summary');

      final data = response.data as Map<String, dynamic>;
      final summary = <HealthMetricType, HealthMetric>{};
      final now = DateTime.now();

      // The API returns HealthSummary: {user_id, date, period, steps: {total, goal}, ...}
      for (final entry in _summaryFields.entries) {
        final fieldData = data[entry.key];
        if (fieldData is Map<String, dynamic>) {
          final (type, valueKey, unit) = entry.value;
          final value = (fieldData[valueKey] as num?)?.toDouble() ?? 0;
          summary[type] = HealthMetric(
            id: 'summary-${entry.key}',
            type: type,
            value: value,
            unit: unit,
            timestamp: now,
          );
        }
      }

      return summary;
    } on DioException {
      return {};
    }
  }

  @override
  Future<HealthMetric> addMetric(HealthMetric metric) async {
    final response = await _dio.post(
      '/health/$_userId/metrics',
      data: metric.toJson(),
    );
    final result = HealthMetric.fromJson(response.data);
    _metricStreamController.add(result);
    return result;
  }

  @override
  Future<void> syncWithDevice() async {
    await _dio.post('/health/$_userId/sync');
  }

  @override
  Stream<HealthMetric> get metricStream => _metricStreamController.stream;

  @override
  Future<List<HealthTrend>> getTrends({String period = '7d'}) async {
    try {
      final response = await _dio.get(
        '/health/$_userId/trends',
        queryParameters: {'period': period},
      );
      final data = response.data;
      final List<dynamic> list;
      if (data is Map<String, dynamic> && data.containsKey('trends')) {
        list = data['trends'] as List<dynamic>;
      } else if (data is List<dynamic>) {
        list = data;
      } else {
        return [];
      }
      return list
          .map((e) => HealthTrend.fromJson(e as Map<String, dynamic>))
          .toList();
    } on DioException {
      return [];
    }
  }
}
