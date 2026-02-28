import 'package:fl_chart/fl_chart.dart';
import 'package:flutter/material.dart';

import 'package:ai_fitness_coach/core/theme/app_theme.dart';

/// A bar chart displaying workout frequency per week for the last N weeks.
class WorkoutFrequencyChart extends StatefulWidget {
  final List<int> weeklyCounts;

  const WorkoutFrequencyChart({
    super.key,
    required this.weeklyCounts,
  });

  @override
  State<WorkoutFrequencyChart> createState() => _WorkoutFrequencyChartState();
}

class _WorkoutFrequencyChartState extends State<WorkoutFrequencyChart> {
  int _touchedIndex = -1;

  @override
  Widget build(BuildContext context) {
    if (widget.weeklyCounts.isEmpty) {
      return const SizedBox(
        height: 220,
        child: Center(
          child: Text('No workout data available'),
        ),
      );
    }

    final maxCount = widget.weeklyCounts.isEmpty
        ? 7.0
        : widget.weeklyCounts
            .reduce((a, b) => a > b ? a : b)
            .toDouble()
            .clamp(1, 100);

    return SizedBox(
      height: 220,
      child: BarChart(
        BarChartData(
          maxY: maxCount + 1,
          alignment: BarChartAlignment.spaceAround,
          barTouchData: BarTouchData(
            enabled: true,
            touchCallback: (event, response) {
              setState(() {
                if (response != null &&
                    response.spot != null &&
                    event is! FlPointerExitEvent) {
                  _touchedIndex = response.spot!.touchedBarGroupIndex;
                } else {
                  _touchedIndex = -1;
                }
              });
            },
            touchTooltipData: BarTouchTooltipData(
              getTooltipItem: (group, groupIndex, rod, rodIndex) {
                return BarTooltipItem(
                  '${rod.toY.toInt()} workouts',
                  const TextStyle(
                    color: Colors.white,
                    fontWeight: FontWeight.bold,
                    fontSize: 12,
                  ),
                );
              },
            ),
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
                getTitlesWidget: (value, meta) {
                  final weekNumber = value.toInt() + 1;
                  return Padding(
                    padding: const EdgeInsets.only(top: 8),
                    child: Text(
                      'Wk $weekNumber',
                      style: Theme.of(context).textTheme.labelSmall,
                    ),
                  );
                },
              ),
            ),
            leftTitles: AxisTitles(
              sideTitles: SideTitles(
                showTitles: true,
                reservedSize: 32,
                interval: 1,
                getTitlesWidget: (value, meta) {
                  if (value == value.roundToDouble() && value >= 0) {
                    return Padding(
                      padding: const EdgeInsets.only(right: 4),
                      child: Text(
                        value.toInt().toString(),
                        style: Theme.of(context).textTheme.labelSmall,
                      ),
                    );
                  }
                  return const SizedBox.shrink();
                },
              ),
            ),
          ),
          gridData: FlGridData(
            show: true,
            drawVerticalLine: false,
            horizontalInterval: 1,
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
          borderData: FlBorderData(show: false),
          barGroups: List.generate(widget.weeklyCounts.length, (index) {
            final isTouched = index == _touchedIndex;
            return BarChartGroupData(
              x: index,
              barRods: [
                BarChartRodData(
                  toY: widget.weeklyCounts[index].toDouble(),
                  color: isTouched
                      ? AppTheme.primaryDark
                      : AppTheme.primaryColor,
                  width: isTouched ? 20 : 16,
                  borderRadius: const BorderRadius.vertical(
                    top: Radius.circular(6),
                  ),
                  backDrawRodData: BackgroundBarChartRodData(
                    show: true,
                    toY: maxCount + 1,
                    color: Theme.of(context)
                        .colorScheme
                        .surfaceContainerHighest
                        .withAlpha(128),
                  ),
                ),
              ],
            );
          }),
        ),
        swapAnimationDuration: const Duration(milliseconds: 300),
      ),
    );
  }
}
