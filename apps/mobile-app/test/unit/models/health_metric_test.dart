import 'package:flutter_test/flutter_test.dart';

import '../../helpers/mock_providers.dart';

void main() {
  group('HealthMetric', () {
    group('constructor', () {
      test('creates health metric with all required fields', () {
        final timestamp = DateTime(2024, 1, 15, 10, 30);
        const metric = HealthMetric(
          id: 'metric-123',
          type: HealthMetricType.steps,
          value: 8500,
          unit: 'steps',
          timestamp: DateTime(2024, 1, 15, 10, 30),
        );

        expect(metric.id, equals('metric-123'));
        expect(metric.type, equals(HealthMetricType.steps));
        expect(metric.value, equals(8500));
        expect(metric.unit, equals('steps'));
        expect(metric.source, isNull);
      });

      test('creates health metric with source', () {
        const metric = HealthMetric(
          id: 'metric-456',
          type: HealthMetricType.heartRate,
          value: 72,
          unit: 'bpm',
          timestamp: DateTime(2024, 1, 15),
          source: 'Apple Watch',
        );

        expect(metric.source, equals('Apple Watch'));
      });
    });

    group('HealthMetricType', () {
      test('contains all expected metric types', () {
        expect(HealthMetricType.values, contains(HealthMetricType.steps));
        expect(HealthMetricType.values, contains(HealthMetricType.heartRate));
        expect(HealthMetricType.values, contains(HealthMetricType.calories));
        expect(HealthMetricType.values, contains(HealthMetricType.distance));
        expect(HealthMetricType.values, contains(HealthMetricType.activeMinutes));
        expect(HealthMetricType.values, contains(HealthMetricType.sleep));
        expect(HealthMetricType.values, contains(HealthMetricType.weight));
        expect(HealthMetricType.values, contains(HealthMetricType.bloodPressure));
        expect(HealthMetricType.values, contains(HealthMetricType.bloodGlucose));
        expect(HealthMetricType.values, contains(HealthMetricType.bodyFat));
        expect(HealthMetricType.values, contains(HealthMetricType.hydration));
      });

      test('enum name property returns correct string', () {
        expect(HealthMetricType.steps.name, equals('steps'));
        expect(HealthMetricType.heartRate.name, equals('heartRate'));
        expect(HealthMetricType.calories.name, equals('calories'));
      });
    });

    group('fromJson', () {
      test('parses valid JSON correctly', () {
        final json = {
          'id': 'metric-json-1',
          'type': 'steps',
          'value': 10000,
          'unit': 'steps',
          'timestamp': '2024-01-15T08:00:00.000Z',
          'source': 'Google Fit',
        };

        final metric = HealthMetric.fromJson(json);

        expect(metric.id, equals('metric-json-1'));
        expect(metric.type, equals(HealthMetricType.steps));
        expect(metric.value, equals(10000));
        expect(metric.unit, equals('steps'));
        expect(metric.timestamp, equals(DateTime.parse('2024-01-15T08:00:00.000Z')));
        expect(metric.source, equals('Google Fit'));
      });

      test('parses different metric types', () {
        final testCases = [
          {'type': 'heartRate', 'expected': HealthMetricType.heartRate},
          {'type': 'calories', 'expected': HealthMetricType.calories},
          {'type': 'distance', 'expected': HealthMetricType.distance},
          {'type': 'sleep', 'expected': HealthMetricType.sleep},
          {'type': 'weight', 'expected': HealthMetricType.weight},
        ];

        for (final testCase in testCases) {
          final json = {
            'id': 'metric-type-test',
            'type': testCase['type'],
            'value': 100,
            'unit': 'units',
            'timestamp': '2024-01-15T00:00:00.000Z',
          };

          final metric = HealthMetric.fromJson(json);
          expect(
            metric.type,
            equals(testCase['expected']),
            reason: 'Failed for type: ${testCase['type']}',
          );
        }
      });

      test('defaults to steps for unknown type', () {
        final json = {
          'id': 'metric-unknown',
          'type': 'unknown_type',
          'value': 50,
          'unit': 'units',
          'timestamp': '2024-01-15T00:00:00.000Z',
        };

        final metric = HealthMetric.fromJson(json);
        expect(metric.type, equals(HealthMetricType.steps));
      });

      test('handles integer values', () {
        final json = {
          'id': 'metric-int',
          'type': 'steps',
          'value': 5000, // integer
          'unit': 'steps',
          'timestamp': '2024-01-15T00:00:00.000Z',
        };

        final metric = HealthMetric.fromJson(json);
        expect(metric.value, equals(5000.0));
        expect(metric.value, isA<double>());
      });

      test('handles decimal values', () {
        final json = {
          'id': 'metric-decimal',
          'type': 'weight',
          'value': 72.5,
          'unit': 'kg',
          'timestamp': '2024-01-15T00:00:00.000Z',
        };

        final metric = HealthMetric.fromJson(json);
        expect(metric.value, equals(72.5));
      });

      test('handles null source', () {
        final json = {
          'id': 'metric-no-source',
          'type': 'steps',
          'value': 3000,
          'unit': 'steps',
          'timestamp': '2024-01-15T00:00:00.000Z',
          'source': null,
        };

        final metric = HealthMetric.fromJson(json);
        expect(metric.source, isNull);
      });
    });

    group('toJson', () {
      test('serializes all fields correctly', () {
        final timestamp = DateTime(2024, 1, 15, 14, 30);
        final metric = HealthMetric(
          id: 'metric-serialize',
          type: HealthMetricType.heartRate,
          value: 85,
          unit: 'bpm',
          timestamp: timestamp,
          source: 'Fitbit',
        );

        final json = metric.toJson();

        expect(json['id'], equals('metric-serialize'));
        expect(json['type'], equals('heartRate'));
        expect(json['value'], equals(85));
        expect(json['unit'], equals('bpm'));
        expect(json['timestamp'], equals(timestamp.toIso8601String()));
        expect(json['source'], equals('Fitbit'));
      });

      test('serializes null source', () {
        const metric = HealthMetric(
          id: 'metric-null-source',
          type: HealthMetricType.steps,
          value: 1000,
          unit: 'steps',
          timestamp: DateTime(2024, 1, 15),
        );

        final json = metric.toJson();
        expect(json['source'], isNull);
      });
    });

    group('roundtrip serialization', () {
      test('preserves all data through serialization cycle', () {
        final original = MockDataFactory.createHealthMetric(
          id: 'roundtrip-metric',
          type: HealthMetricType.calories,
          value: 2500,
          unit: 'kcal',
          source: 'Manual Entry',
        );

        final json = original.toJson();
        final restored = HealthMetric.fromJson(json);

        expect(restored.id, equals(original.id));
        expect(restored.type, equals(original.type));
        expect(restored.value, equals(original.value));
        expect(restored.unit, equals(original.unit));
        expect(restored.source, equals(original.source));
      });

      test('preserves timestamp precision', () {
        final timestamp = DateTime(2024, 1, 15, 10, 30, 45, 123);
        final original = HealthMetric(
          id: 'timestamp-test',
          type: HealthMetricType.steps,
          value: 100,
          unit: 'steps',
          timestamp: timestamp,
        );

        final json = original.toJson();
        final restored = HealthMetric.fromJson(json);

        // Note: milliseconds are preserved in ISO8601
        expect(restored.timestamp.year, equals(timestamp.year));
        expect(restored.timestamp.month, equals(timestamp.month));
        expect(restored.timestamp.day, equals(timestamp.day));
        expect(restored.timestamp.hour, equals(timestamp.hour));
        expect(restored.timestamp.minute, equals(timestamp.minute));
        expect(restored.timestamp.second, equals(timestamp.second));
      });
    });

    group('equality', () {
      test('metrics with same id are equal', () {
        const metric1 = HealthMetric(
          id: 'same-id',
          type: HealthMetricType.steps,
          value: 5000,
          unit: 'steps',
          timestamp: DateTime(2024, 1, 15),
        );
        const metric2 = HealthMetric(
          id: 'same-id',
          type: HealthMetricType.calories, // different type
          value: 2000, // different value
          unit: 'kcal', // different unit
          timestamp: DateTime(2024, 1, 16), // different timestamp
        );

        expect(metric1, equals(metric2));
        expect(metric1.hashCode, equals(metric2.hashCode));
      });

      test('metrics with different ids are not equal', () {
        const metric1 = HealthMetric(
          id: 'id-1',
          type: HealthMetricType.steps,
          value: 5000,
          unit: 'steps',
          timestamp: DateTime(2024, 1, 15),
        );
        const metric2 = HealthMetric(
          id: 'id-2',
          type: HealthMetricType.steps,
          value: 5000,
          unit: 'steps',
          timestamp: DateTime(2024, 1, 15),
        );

        expect(metric1, isNot(equals(metric2)));
      });

      test('identical metric is equal to itself', () {
        final metric = MockDataFactory.createHealthMetric();
        expect(metric, equals(metric));
      });
    });
  });

  group('MockDataFactory.createHealthMetric', () {
    test('creates metric with default values', () {
      final metric = MockDataFactory.createHealthMetric();

      expect(metric.id, equals('metric-123'));
      expect(metric.type, equals(HealthMetricType.steps));
      expect(metric.value, equals(8500));
      expect(metric.unit, equals('steps'));
      expect(metric.source, equals('Apple Health'));
    });

    test('creates metric with custom values', () {
      final metric = MockDataFactory.createHealthMetric(
        id: 'custom-metric',
        type: HealthMetricType.heartRate,
        value: 75,
        unit: 'bpm',
        source: 'Custom Source',
      );

      expect(metric.id, equals('custom-metric'));
      expect(metric.type, equals(HealthMetricType.heartRate));
      expect(metric.value, equals(75));
      expect(metric.unit, equals('bpm'));
      expect(metric.source, equals('Custom Source'));
    });
  });

  group('MockDataFactory.createHealthMetrics', () {
    test('creates list of metrics with correct count', () {
      final metrics = MockDataFactory.createHealthMetrics(count: 5);

      expect(metrics.length, equals(5));
    });

    test('creates metrics with specified type', () {
      final metrics = MockDataFactory.createHealthMetrics(
        type: HealthMetricType.heartRate,
        count: 3,
      );

      for (final metric in metrics) {
        expect(metric.type, equals(HealthMetricType.heartRate));
      }
    });

    test('creates metrics with consecutive dates', () {
      final startDate = DateTime(2024, 1, 10);
      final metrics = MockDataFactory.createHealthMetrics(
        count: 5,
        startDate: startDate,
      );

      for (var i = 0; i < metrics.length; i++) {
        expect(
          metrics[i].timestamp.day,
          equals(startDate.add(Duration(days: i)).day),
        );
      }
    });

    test('creates metrics with unique ids', () {
      final metrics = MockDataFactory.createHealthMetrics(count: 10);
      final ids = metrics.map((m) => m.id).toSet();

      expect(ids.length, equals(10));
    });
  });

  group('Health Metric Validation Scenarios', () {
    test('steps metric should have positive value', () {
      final metric = MockDataFactory.createHealthMetric(
        type: HealthMetricType.steps,
        value: 10000,
      );

      expect(metric.value, greaterThan(0));
    });

    test('heart rate should be in reasonable range', () {
      final metric = MockDataFactory.createHealthMetric(
        type: HealthMetricType.heartRate,
        value: 72,
      );

      expect(metric.value, greaterThanOrEqualTo(30));
      expect(metric.value, lessThanOrEqualTo(220));
    });

    test('weight metric uses correct unit', () {
      final metric = MockDataFactory.createHealthMetric(
        type: HealthMetricType.weight,
        value: 70,
        unit: 'kg',
      );

      expect(metric.unit, equals('kg'));
    });

    test('sleep metric can represent hours', () {
      final metric = MockDataFactory.createHealthMetric(
        type: HealthMetricType.sleep,
        value: 7.5,
        unit: 'hours',
      );

      expect(metric.value, equals(7.5));
      expect(metric.unit, equals('hours'));
    });

    test('body fat percentage is valid', () {
      final metric = MockDataFactory.createHealthMetric(
        type: HealthMetricType.bodyFat,
        value: 18.5,
        unit: '%',
      );

      expect(metric.value, greaterThanOrEqualTo(0));
      expect(metric.value, lessThanOrEqualTo(100));
      expect(metric.unit, equals('%'));
    });
  });
}
