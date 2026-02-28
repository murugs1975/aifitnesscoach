class HealthMetric {
  final String id;
  final HealthMetricType type;
  final double value;
  final String unit;
  final DateTime timestamp;
  final String? source;

  const HealthMetric({
    required this.id,
    required this.type,
    required this.value,
    required this.unit,
    required this.timestamp,
    this.source,
  });

  factory HealthMetric.fromJson(Map<String, dynamic> json) {
    return HealthMetric(
      id: json['id'] as String,
      type: HealthMetricType.values.firstWhere(
        (e) => e.name == json['type'],
        orElse: () => HealthMetricType.steps,
      ),
      value: (json['value'] as num).toDouble(),
      unit: json['unit'] as String,
      timestamp: DateTime.parse(json['timestamp'] as String),
      source: json['source'] as String?,
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'type': type.name,
      'value': value,
      'unit': unit,
      'timestamp': timestamp.toIso8601String(),
      'source': source,
    };
  }

  @override
  bool operator ==(Object other) {
    if (identical(this, other)) return true;
    return other is HealthMetric && other.id == id;
  }

  @override
  int get hashCode => id.hashCode;

  static String defaultUnit(HealthMetricType type) {
    return switch (type) {
      HealthMetricType.steps => 'steps',
      HealthMetricType.heartRate => 'bpm',
      HealthMetricType.calories => 'kcal',
      HealthMetricType.distance => 'km',
      HealthMetricType.activeMinutes => 'min',
      HealthMetricType.sleep => 'hours',
      HealthMetricType.weight => 'kg',
      HealthMetricType.bloodPressure => 'mmHg',
      HealthMetricType.bloodGlucose => 'mg/dL',
      HealthMetricType.bodyFat => '%',
      HealthMetricType.hydration => 'ml',
    };
  }
}

enum HealthMetricType {
  steps,
  heartRate,
  calories,
  distance,
  activeMinutes,
  sleep,
  weight,
  bloodPressure,
  bloodGlucose,
  bodyFat,
  hydration,
}
