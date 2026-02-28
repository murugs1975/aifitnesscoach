import 'package:fl_chart/fl_chart.dart';
import 'package:flutter/material.dart';

import 'package:ai_fitness_coach/shared/models/workout.dart';

/// Pie chart showing distribution of workouts by type, with a color-coded legend.
class WorkoutTypePieChart extends StatefulWidget {
  final Map<WorkoutType, int> workoutsByType;

  const WorkoutTypePieChart({
    super.key,
    required this.workoutsByType,
  });

  @override
  State<WorkoutTypePieChart> createState() => _WorkoutTypePieChartState();
}

class _WorkoutTypePieChartState extends State<WorkoutTypePieChart> {
  int _touchedIndex = -1;

  /// Color palette for each workout type section.
  static const List<Color> _sectionColors = [
    Color(0xFF4F46E5), // indigo
    Color(0xFF10B981), // emerald
    Color(0xFFF59E0B), // amber
    Color(0xFFEF4444), // red
    Color(0xFF8B5CF6), // violet
    Color(0xFF06B6D4), // cyan
    Color(0xFFF97316), // orange
    Color(0xFFEC4899), // pink
    Color(0xFF14B8A6), // teal
    Color(0xFF6366F1), // indigo variant
  ];

  @override
  Widget build(BuildContext context) {
    if (widget.workoutsByType.isEmpty) {
      return const SizedBox(
        height: 250,
        child: Center(
          child: Text('No workout data available'),
        ),
      );
    }

    final entries = widget.workoutsByType.entries.toList();
    final total = entries.fold<int>(0, (sum, e) => sum + e.value);

    return Column(
      children: [
        SizedBox(
          height: 200,
          child: PieChart(
            PieChartData(
              pieTouchData: PieTouchData(
                enabled: true,
                touchCallback: (event, response) {
                  setState(() {
                    if (response != null &&
                        response.touchedSection != null &&
                        event is! FlPointerExitEvent) {
                      _touchedIndex =
                          response.touchedSection!.touchedSectionIndex;
                    } else {
                      _touchedIndex = -1;
                    }
                  });
                },
              ),
              sectionsSpace: 2,
              centerSpaceRadius: 40,
              sections: List.generate(entries.length, (index) {
                final entry = entries[index];
                final isTouched = index == _touchedIndex;
                final percentage = (entry.value / total * 100);
                final color =
                    _sectionColors[index % _sectionColors.length];

                return PieChartSectionData(
                  value: entry.value.toDouble(),
                  title: isTouched
                      ? '${percentage.toStringAsFixed(1)}%'
                      : '',
                  color: color,
                  radius: isTouched ? 60 : 50,
                  titleStyle: const TextStyle(
                    fontSize: 12,
                    fontWeight: FontWeight.bold,
                    color: Colors.white,
                  ),
                  borderSide: isTouched
                      ? BorderSide(color: color.withAlpha(200), width: 2)
                      : BorderSide.none,
                );
              }),
            ),
            swapAnimationDuration: const Duration(milliseconds: 300),
          ),
        ),
        const SizedBox(height: 16),
        // Legend
        Wrap(
          spacing: 16,
          runSpacing: 8,
          alignment: WrapAlignment.center,
          children: List.generate(entries.length, (index) {
            final entry = entries[index];
            final color = _sectionColors[index % _sectionColors.length];
            return _LegendItem(
              color: color,
              label: entry.key.label,
              count: entry.value,
              isHighlighted: index == _touchedIndex,
            );
          }),
        ),
      ],
    );
  }
}

class _LegendItem extends StatelessWidget {
  final Color color;
  final String label;
  final int count;
  final bool isHighlighted;

  const _LegendItem({
    required this.color,
    required this.label,
    required this.count,
    this.isHighlighted = false,
  });

  @override
  Widget build(BuildContext context) {
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Container(
          width: 12,
          height: 12,
          decoration: BoxDecoration(
            color: color,
            shape: BoxShape.circle,
            boxShadow: isHighlighted
                ? [
                    BoxShadow(
                      color: color.withAlpha(128),
                      blurRadius: 4,
                      spreadRadius: 1,
                    ),
                  ]
                : null,
          ),
        ),
        const SizedBox(width: 4),
        Text(
          '$label ($count)',
          style: Theme.of(context).textTheme.bodySmall?.copyWith(
                fontWeight: isHighlighted ? FontWeight.bold : FontWeight.normal,
              ),
        ),
      ],
    );
  }
}
