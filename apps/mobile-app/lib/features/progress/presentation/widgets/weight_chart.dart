import 'package:fl_chart/fl_chart.dart';
import 'package:flutter/material.dart';
import 'package:intl/intl.dart';

import 'package:ai_fitness_coach/core/theme/app_theme.dart';
import 'package:ai_fitness_coach/shared/models/health_metric.dart';

/// LineChart displaying weight data over time with an optional target weight
/// reference line and a gradient fill below the curve.
class WeightChart extends StatefulWidget {
  final List<HealthMetric> weightData;
  final double? targetWeight;

  const WeightChart({
    super.key,
    required this.weightData,
    this.targetWeight,
  });

  @override
  State<WeightChart> createState() => _WeightChartState();
}

class _WeightChartState extends State<WeightChart> {
  int? _touchedIndex;

  @override
  Widget build(BuildContext context) {
    if (widget.weightData.isEmpty) {
      return const SizedBox(
        height: 250,
        child: Center(
          child: Text('No weight data available'),
        ),
      );
    }

    final spots = <FlSpot>[];
    final dateLabels = <int, String>{};

    for (int i = 0; i < widget.weightData.length; i++) {
      final metric = widget.weightData[i];
      spots.add(FlSpot(i.toDouble(), metric.value));
      dateLabels[i] = DateFormat('MMM d').format(metric.timestamp);
    }

    // Compute y-axis bounds.
    final allValues = widget.weightData.map((m) => m.value).toList();
    if (widget.targetWeight != null) allValues.add(widget.targetWeight!);
    final minY = (allValues.reduce((a, b) => a < b ? a : b) - 2).floorToDouble();
    final maxY = (allValues.reduce((a, b) => a > b ? a : b) + 2).ceilToDouble();

    return SizedBox(
      height: 250,
      child: LineChart(
        LineChartData(
          minY: minY,
          maxY: maxY,
          gridData: FlGridData(
            show: true,
            drawVerticalLine: false,
            horizontalInterval: ((maxY - minY) / 5).clamp(1, 100),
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
                reservedSize: 44,
                getTitlesWidget: (value, meta) {
                  return Padding(
                    padding: const EdgeInsets.only(right: 4),
                    child: Text(
                      value.toStringAsFixed(0),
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
            touchCallback: (event, response) {
              if (response?.lineBarSpots != null &&
                  response!.lineBarSpots!.isNotEmpty) {
                setState(() {
                  _touchedIndex = response.lineBarSpots!.first.spotIndex;
                });
              } else {
                setState(() {
                  _touchedIndex = null;
                });
              }
            },
            touchTooltipData: LineTouchTooltipData(
              getTooltipItems: (touchedSpots) {
                return touchedSpots.map((spot) {
                  final idx = spot.spotIndex;
                  final date = idx < widget.weightData.length
                      ? DateFormat('MMM d, y')
                          .format(widget.weightData[idx].timestamp)
                      : '';
                  return LineTooltipItem(
                    '$date\n${spot.y.toStringAsFixed(1)} kg',
                    TextStyle(
                      color: Colors.white,
                      fontWeight: FontWeight.bold,
                      fontSize: 12,
                    ),
                  );
                }).toList();
              },
            ),
          ),
          extraLinesData: ExtraLinesData(
            horizontalLines: [
              if (widget.targetWeight != null)
                HorizontalLine(
                  y: widget.targetWeight!,
                  color: AppTheme.secondaryColor,
                  strokeWidth: 2,
                  dashArray: [8, 4],
                  label: HorizontalLineLabel(
                    show: true,
                    alignment: Alignment.topRight,
                    padding: const EdgeInsets.only(right: 4, bottom: 4),
                    style: TextStyle(
                      color: AppTheme.secondaryColor,
                      fontWeight: FontWeight.bold,
                      fontSize: 11,
                    ),
                    labelResolver: (_) =>
                        'Target: ${widget.targetWeight!.toStringAsFixed(1)} kg',
                  ),
                ),
            ],
          ),
          lineBarsData: [
            LineChartBarData(
              spots: spots,
              isCurved: true,
              curveSmoothness: 0.3,
              color: AppTheme.primaryColor,
              barWidth: 3,
              isStrokeCapRound: true,
              dotData: FlDotData(
                show: true,
                getDotPainter: (spot, percent, barData, index) {
                  final isHighlighted = index == _touchedIndex;
                  return FlDotCirclePainter(
                    radius: isHighlighted ? 6 : 3,
                    color: isHighlighted
                        ? AppTheme.primaryColor
                        : AppTheme.primaryLight,
                    strokeWidth: isHighlighted ? 2 : 0,
                    strokeColor: Colors.white,
                  );
                },
              ),
              belowBarData: BarAreaData(
                show: true,
                gradient: LinearGradient(
                  begin: Alignment.topCenter,
                  end: Alignment.bottomCenter,
                  colors: [
                    AppTheme.primaryColor.withAlpha(77),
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
}
