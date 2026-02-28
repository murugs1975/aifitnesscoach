class HealthTrend {
  final String metricType;
  final String period;
  final String aggregation;
  final List<TrendDataPoint> dataPoints;
  final TrendStatistics statistics;

  const HealthTrend({
    required this.metricType,
    required this.period,
    this.aggregation = 'daily',
    this.dataPoints = const [],
    required this.statistics,
  });

  factory HealthTrend.fromJson(Map<String, dynamic> json) {
    return HealthTrend(
      metricType: json['metric_type'] as String? ?? '',
      period: json['period'] as String? ?? '7d',
      aggregation: json['aggregation'] as String? ?? 'daily',
      dataPoints: (json['data_points'] as List<dynamic>?)
              ?.map((e) => TrendDataPoint.fromJson(e as Map<String, dynamic>))
              .toList() ??
          [],
      statistics: json['statistics'] != null
          ? TrendStatistics.fromJson(json['statistics'] as Map<String, dynamic>)
          : const TrendStatistics(),
    );
  }
}

class TrendDataPoint {
  final DateTime date;
  final double value;
  final String? source;

  const TrendDataPoint({
    required this.date,
    required this.value,
    this.source,
  });

  factory TrendDataPoint.fromJson(Map<String, dynamic> json) {
    return TrendDataPoint(
      date: DateTime.parse(json['date'] as String),
      value: (json['value'] as num).toDouble(),
      source: json['source'] as String?,
    );
  }
}

class TrendStatistics {
  final double average;
  final double minVal;
  final double maxVal;
  final String trend;
  final double trendPercentage;

  const TrendStatistics({
    this.average = 0,
    this.minVal = 0,
    this.maxVal = 0,
    this.trend = 'stable',
    this.trendPercentage = 0,
  });

  factory TrendStatistics.fromJson(Map<String, dynamic> json) {
    return TrendStatistics(
      average: (json['average'] as num?)?.toDouble() ?? 0,
      minVal: (json['min'] as num?)?.toDouble() ?? 0,
      maxVal: (json['max'] as num?)?.toDouble() ?? 0,
      trend: json['trend'] as String? ?? 'stable',
      trendPercentage:
          (json['trend_percentage'] as num?)?.toDouble() ?? 0,
    );
  }
}
