import 'package:flutter/material.dart';

enum MoodType {
  great,
  good,
  okay,
  bad,
  terrible,
}

extension MoodTypeExtension on MoodType {
  String get label {
    switch (this) {
      case MoodType.great:
        return 'Great';
      case MoodType.good:
        return 'Good';
      case MoodType.okay:
        return 'Okay';
      case MoodType.bad:
        return 'Bad';
      case MoodType.terrible:
        return 'Terrible';
    }
  }

  IconData get icon {
    switch (this) {
      case MoodType.great:
        return Icons.sentiment_very_satisfied;
      case MoodType.good:
        return Icons.sentiment_satisfied;
      case MoodType.okay:
        return Icons.sentiment_neutral;
      case MoodType.bad:
        return Icons.sentiment_dissatisfied;
      case MoodType.terrible:
        return Icons.sentiment_very_dissatisfied;
    }
  }
}

class MoodLog {
  final MoodType mood;
  final DateTime timestamp;
  final String? notes;

  MoodLog({
    required this.mood,
    required this.timestamp,
    this.notes,
  });
}
