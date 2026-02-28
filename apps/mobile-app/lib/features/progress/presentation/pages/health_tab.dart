import 'dart:math' as math;

import 'package:fl_chart/fl_chart.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:intl/intl.dart';

import 'package:ai_fitness_coach/core/theme/app_theme.dart';
import 'package:ai_fitness_coach/shared/models/health_metric.dart';
import 'package:ai_fitness_coach/shared/models/health_trend.dart';
import 'package:ai_fitness_coach/shared/widgets/error_view.dart';
import 'package:ai_fitness_coach/shared/widgets/loading_shimmer.dart';

import '../controllers/progress_controller.dart';

/// Health tab showing a dropdown to select a metric type, a line chart of
/// the selected metric over time, and summary statistics (avg, min, max).
class HealthTab extends ConsumerWidget {
  const HealthTab({super.key});

  /// The metric types available in the dropdown.
  static const _selectableTypes = [
    HealthMetricType.steps,
    HealthMetricType.heartRate,
    HealthMetricType.calories,
    HealthMetricType.distance,
    HealthMetricType.activeMinutes,
    HealthMetricType.sleep,
    HealthMetricType.bloodPressure,
    HealthMetricType.bloodGlucose,
    HealthMetricType.bodyFat,
    HealthMetricType.hydration,
  ];

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final selectedType = ref.watch(selectedHealthMetricTypeProvider);
    final metricsAsync = ref.watch(healthMetricsForTypeProvider);
    final trendsAsync = ref.watch(healthTrendsProvider);

    return SingleChildScrollView(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // --- Trend Summary ---
          trendsAsync.when(
            loading: () => const SizedBox.shrink(),
            error: (_, __) => const SizedBox.shrink(),
            data: (trends) {
              if (trends.isEmpty) return const SizedBox.shrink();
              return _TrendSummaryCard(trends: trends);
            },
          ),

          const SizedBox(height: 16),

          // --- Metric Type Dropdown ---
          Card(
            child: Padding(
              padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
              child: Row(
                children: [
                  Icon(
                    Icons.bar_chart,
                    color: AppTheme.primaryColor,
                    size: 20,
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: DropdownButtonHideUnderline(
                      child: DropdownButton<HealthMetricType>(
                        value: selectedType,
                        isExpanded: true,
                        items: _selectableTypes.map((type) {
                          return DropdownMenuItem(
                            value: type,
                            child: Text(
                              _metricTypeLabel(type),
                              style: Theme.of(context).textTheme.bodyMedium,
                            ),
                          );
                        }).toList(),
                        onChanged: (type) {
                          if (type != null) {
                            ref
                                .read(selectedHealthMetricTypeProvider.notifier)
                                .state = type;
                          }
                        },
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ),

          const SizedBox(height: 24),

          // --- Chart + Stats ---
          metricsAsync.when(
            loading: () => const ShimmerList(itemCount: 2),
            error: (error, stack) => ErrorView(
              message: error.toString(),
              onRetry: () => ref.invalidate(healthMetricsForTypeProvider),
            ),
            data: (metrics) {
              if (metrics.isEmpty) {
                return SizedBox(
                  height: 300,
                  child: Center(
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Icon(
                          Icons.show_chart,
                          size: 64,
                          color: Theme.of(context).colorScheme.outlineVariant,
                        ),
                        const SizedBox(height: 16),
                        Text(
                          'No ${_metricTypeLabel(selectedType).toLowerCase()} data',
                          style:
                              Theme.of(context).textTheme.titleMedium?.copyWith(
                                    color: Theme.of(context)
                                        .colorScheme
                                        .onSurfaceVariant,
                                  ),
                        ),
                        const SizedBox(height: 4),
                        Text(
                          'Start tracking to see your trends here.',
                          style:
                              Theme.of(context).textTheme.bodySmall?.copyWith(
                                    color: Theme.of(context)
                                        .colorScheme
                                        .onSurfaceVariant,
                                  ),
                        ),
                      ],
                    ),
                  ),
                );
              }

              final values = metrics.map((m) => m.value).toList();
              final avg = values.reduce((a, b) => a + b) / values.length;
              final minVal = values.reduce(math.min);
              final maxVal = values.reduce(math.max);
              final unit = HealthMetric.defaultUnit(selectedType);

              return Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  // Stats row
                  _HealthStatsRow(
                    average: avg,
                    min: minVal,
                    max: maxVal,
                    unit: unit,
                  ),

                  const SizedBox(height: 24),

                  // Chart title
                  Text(
                    '${_metricTypeLabel(selectedType)} Trend',
                    style:
                        Theme.of(context).textTheme.titleMedium?.copyWith(
                              fontWeight: FontWeight.bold,
                            ),
                  ),
                  const SizedBox(height: 12),

                  // Line chart
                  _HealthLineChart(
                    metrics: metrics,
                    unit: unit,
                  ),
                ],
              );
            },
          ),

          const SizedBox(height: 24),
        ],
      ),
    );
  }

  String _metricTypeLabel(HealthMetricType type) {
    return switch (type) {
      HealthMetricType.steps => 'Steps',
      HealthMetricType.heartRate => 'Heart Rate',
      HealthMetricType.calories => 'Calories',
      HealthMetricType.distance => 'Distance',
      HealthMetricType.activeMinutes => 'Active Minutes',
      HealthMetricType.sleep => 'Sleep',
      HealthMetricType.weight => 'Weight',
      HealthMetricType.bloodPressure => 'Blood Pressure',
      HealthMetricType.bloodGlucose => 'Blood Glucose',
      HealthMetricType.bodyFat => 'Body Fat',
      HealthMetricType.hydration => 'Hydration',
    };
  }
}

class _HealthStatsRow extends StatelessWidget {
  final double average;
  final double min;
  final double max;
  final String unit;

  const _HealthStatsRow({
    required this.average,
    required this.min,
    required this.max,
    required this.unit,
  });

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);

    return Card(
      child: Padding(
        padding: const EdgeInsets.symmetric(vertical: 20, horizontal: 8),
        child: Row(
          mainAxisAlignment: MainAxisAlignment.spaceEvenly,
          children: [
            _MetricStat(
              label: 'Average',
              value: _formatValue(average),
              unit: unit,
              color: AppTheme.primaryColor,
            ),
            Container(
              width: 1,
              height: 40,
              color: theme.colorScheme.outlineVariant,
            ),
            _MetricStat(
              label: 'Min',
              value: _formatValue(min),
              unit: unit,
              color: AppTheme.infoColor,
            ),
            Container(
              width: 1,
              height: 40,
              color: theme.colorScheme.outlineVariant,
            ),
            _MetricStat(
              label: 'Max',
              value: _formatValue(max),
              unit: unit,
              color: AppTheme.warningColor,
            ),
          ],
        ),
      ),
    );
  }

  String _formatValue(double value) {
    if (value >= 10000) {
      return '${(value / 1000).toStringAsFixed(1)}k';
    }
    if (value == value.roundToDouble()) {
      return value.toInt().toString();
    }
    return value.toStringAsFixed(1);
  }
}

class _MetricStat extends StatelessWidget {
  final String label;
  final String value;
  final String unit;
  final Color color;

  const _MetricStat({
    required this.label,
    required this.value,
    required this.unit,
    required this.color,
  });

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);

    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        Text(
          label,
          style: theme.textTheme.bodySmall?.copyWith(
            color: theme.colorScheme.onSurfaceVariant,
          ),
        ),
        const SizedBox(height: 4),
        Text(
          value,
          style: theme.textTheme.titleMedium?.copyWith(
            fontWeight: FontWeight.bold,
            color: color,
          ),
        ),
        Text(
          unit,
          style: theme.textTheme.labelSmall?.copyWith(
            color: theme.colorScheme.onSurfaceVariant,
          ),
        ),
      ],
    );
  }
}

class _HealthLineChart extends StatefulWidget {
  final List<HealthMetric> metrics;
  final String unit;

  const _HealthLineChart({
    required this.metrics,
    required this.unit,
  });

  @override
  State<_HealthLineChart> createState() => _HealthLineChartState();
}

class _HealthLineChartState extends State<_HealthLineChart> {
  @override
  Widget build(BuildContext context) {
    final spots = <FlSpot>[];
    final dateLabels = <int, String>{};

    for (int i = 0; i < widget.metrics.length; i++) {
      spots.add(FlSpot(i.toDouble(), widget.metrics[i].value));
      dateLabels[i] = DateFormat('MMM d').format(widget.metrics[i].timestamp);
    }

    final values = widget.metrics.map((m) => m.value).toList();
    final dataMin = values.reduce(math.min);
    final dataMax = values.reduce(math.max);
    final range = dataMax - dataMin;
    final padding = range > 0 ? range * 0.15 : dataMax * 0.1;
    final minY = (dataMin - padding).floorToDouble();
    final maxY = (dataMax + padding).ceilToDouble();

    return SizedBox(
      height: 250,
      child: LineChart(
        LineChartData(
          minY: minY,
          maxY: maxY,
          gridData: FlGridData(
            show: true,
            drawVerticalLine: false,
            horizontalInterval: ((maxY - minY) / 5).clamp(1, 100000),
            getDrawingHorizontalLine: (value) {
              return FlLine(
                color: Theme.of(context)
                    .colorScheme
                    .outlineVariant
                    .withAlpha(77),
                strokeWidth: 1,
              );
            },
          ),
          titlesData: FlTitlesData(
            topTitles: const AxisTitles(
              sideTitles: SideTitles(showTitles: false),
            ),
            rightTitles: const AxisTitles(
              sideTitles: SideTitles(showTitles: false),
            ),
            bottomTitles: AxisTitles(
              sideTitles: SideTitles(
                showTitles: true,
                reservedSize: 32,
                interval: (spots.length / 5).ceilToDouble().clamp(1, 100),
                getTitlesWidget: (value, meta) {
                  final idx = value.toInt();
                  if (dateLabels.containsKey(idx)) {
                    return Padding(
                      padding: const EdgeInsets.only(top: 8),
                      child: Text(
                        dateLabels[idx]!,
                        style: Theme.of(context).textTheme.labelSmall,
                      ),
                    );
                  }
                  return const SizedBox.shrink();
                },
              ),
            ),
            leftTitles: AxisTitles(
              sideTitles: SideTitles(
                showTitles: true,
                reservedSize: 48,
                getTitlesWidget: (value, meta) {
                  return Padding(
                    padding: const EdgeInsets.only(right: 4),
                    child: Text(
                      _formatAxisValue(value),
                      style: Theme.of(context).textTheme.labelSmall,
                    ),
                  );
                },
              ),
            ),
          ),
          borderData: FlBorderData(show: false),
          lineTouchData: LineTouchData(
            handleBuiltInTouches: true,
            touchTooltipData: LineTouchTooltipData(
              getTooltipItems: (touchedSpots) {
                return touchedSpots.map((spot) {
                  final idx = spot.spotIndex;
                  final date = idx < widget.metrics.length
                      ? DateFormat('MMM d, y')
                          .format(widget.metrics[idx].timestamp)
                      : '';
                  return LineTooltipItem(
                    '$date\n${spot.y.toStringAsFixed(1)} ${widget.unit}',
                    const TextStyle(
                      color: Colors.white,
                      fontWeight: FontWeight.bold,
                      fontSize: 12,
                    ),
                  );
                }).toList();
              },
            ),
          ),
          lineBarsData: [
            LineChartBarData(
              spots: spots,
              isCurved: true,
              curveSmoothness: 0.3,
              color: AppTheme.primaryColor,
              barWidth: 2.5,
              isStrokeCapRound: true,
              dotData: FlDotData(
                show: spots.length <= 30,
                getDotPainter: (spot, percent, barData, index) {
                  return FlDotCirclePainter(
                    radius: 3,
                    color: AppTheme.primaryLight,
                    strokeWidth: 0,
                  );
                },
              ),
              belowBarData: BarAreaData(
                show: true,
                gradient: LinearGradient(
                  begin: Alignment.topCenter,
                  end: Alignment.bottomCenter,
                  colors: [
                    AppTheme.primaryColor.withAlpha(51),
                    AppTheme.primaryColor.withAlpha(5),
                  ],
                ),
              ),
            ),
          ],
        ),
        duration: const Duration(milliseconds: 300),
      ),
    );
  }

  String _formatAxisValue(double value) {
    if (value.abs() >= 10000) {
      return '${(value / 1000).toStringAsFixed(0)}k';
    }
    if (value == value.roundToDouble()) {
      return value.toInt().toString();
    }
    return value.toStringAsFixed(1);
  }
}

class _TrendSummaryCard extends StatelessWidget {
  final List<HealthTrend> trends;

  const _TrendSummaryCard({required this.trends});

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);

    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('Trends (Last 7 Days)',
                style: theme.textTheme.titleSmall
                    ?.copyWith(fontWeight: FontWeight.bold)),
            const SizedBox(height: 12),
            ...trends.take(4).map((trend) {
              final stats = trend.statistics;
              final isUp = stats.trend == 'increasing';
              final isDown = stats.trend == 'decreasing';
              final trendIcon = isUp
                  ? Icons.trending_up
                  : isDown
                      ? Icons.trending_down
                      : Icons.trending_flat;
              final trendColor = isUp
                  ? Colors.green
                  : isDown
                      ? Colors.red
                      : theme.colorScheme.onSurfaceVariant;
              final pctText = stats.trendPercentage != 0
                  ? '${stats.trendPercentage > 0 ? '+' : ''}${stats.trendPercentage.toStringAsFixed(1)}%'
                  : 'Stable';

              return Padding(
                padding: const EdgeInsets.only(bottom: 8),
                child: Row(
                  children: [
                    Icon(trendIcon, size: 18, color: trendColor),
                    const SizedBox(width: 8),
                    Expanded(
                      child: Text(
                        _formatMetricType(trend.metricType),
                        style: theme.textTheme.bodySmall,
                      ),
                    ),
                    Text(
                      pctText,
                      style: theme.textTheme.bodySmall?.copyWith(
                        fontWeight: FontWeight.w600,
                        color: trendColor,
                      ),
                    ),
                  ],
                ),
              );
            }),
          ],
        ),
      ),
    );
  }

  String _formatMetricType(String type) {
    return type
        .replaceAll('_', ' ')
        .split(' ')
        .map((w) => w.isNotEmpty ? '${w[0].toUpperCase()}${w.substring(1)}' : '')
        .join(' ');
  }
}
