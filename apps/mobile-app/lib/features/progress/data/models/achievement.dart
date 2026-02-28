import 'package:flutter/material.dart';

/// Represents a fitness achievement/badge that users can unlock.
class Achievement {
  final String id;
  final String title;
  final String description;
  final IconData iconData;
  final bool isUnlocked;
  final DateTime? unlockedAt;
  final AchievementCategory category;

  const Achievement({
    required this.id,
    required this.title,
    required this.description,
    required this.iconData,
    this.isUnlocked = false,
    this.unlockedAt,
    required this.category,
  });

  Achievement copyWith({
    String? id,
    String? title,
    String? description,
    IconData? iconData,
    bool? isUnlocked,
    DateTime? unlockedAt,
    AchievementCategory? category,
  }) {
    return Achievement(
      id: id ?? this.id,
      title: title ?? this.title,
      description: description ?? this.description,
      iconData: iconData ?? this.iconData,
      isUnlocked: isUnlocked ?? this.isUnlocked,
      unlockedAt: unlockedAt ?? this.unlockedAt,
      category: category ?? this.category,
    );
  }

  /// All predefined achievements available in the app.
  static List<Achievement> get predefined => [
        const Achievement(
          id: 'first_workout',
          title: 'First Workout',
          description: 'Complete your very first workout. Every journey begins with a single step!',
          iconData: Icons.fitness_center,
          category: AchievementCategory.workout,
        ),
        const Achievement(
          id: '10_workouts',
          title: '10 Workouts',
          description: 'Complete 10 workouts. You are building a solid foundation!',
          iconData: Icons.looks_one,
          category: AchievementCategory.workout,
        ),
        const Achievement(
          id: '50_workouts',
          title: '50 Workouts',
          description: 'Complete 50 workouts. You are a dedicated athlete!',
          iconData: Icons.star,
          category: AchievementCategory.workout,
        ),
        const Achievement(
          id: '100_workouts',
          title: '100 Workouts',
          description: 'Complete 100 workouts. Welcome to the century club!',
          iconData: Icons.emoji_events,
          category: AchievementCategory.milestone,
        ),
        const Achievement(
          id: '7_day_streak',
          title: '7-Day Streak',
          description: 'Work out 7 days in a row. Consistency is key!',
          iconData: Icons.local_fire_department,
          category: AchievementCategory.consistency,
        ),
        const Achievement(
          id: '30_day_streak',
          title: '30-Day Streak',
          description: 'Work out 30 days in a row. You have made it a habit!',
          iconData: Icons.whatshot,
          category: AchievementCategory.consistency,
        ),
        const Achievement(
          id: '90_day_streak',
          title: '90-Day Streak',
          description: 'Work out 90 days in a row. You are unstoppable!',
          iconData: Icons.military_tech,
          category: AchievementCategory.consistency,
        ),
        const Achievement(
          id: 'first_5k_steps',
          title: 'First 5K Steps',
          description: 'Walk 5,000 steps in a single day.',
          iconData: Icons.directions_walk,
          category: AchievementCategory.health,
        ),
        const Achievement(
          id: '10k_steps_day',
          title: '10K Steps Day',
          description: 'Walk 10,000 steps in a single day. Great job staying active!',
          iconData: Icons.directions_run,
          category: AchievementCategory.health,
        ),
        const Achievement(
          id: 'weight_goal_reached',
          title: 'Weight Goal Reached',
          description: 'Reach your target weight. Amazing transformation!',
          iconData: Icons.monitor_weight,
          category: AchievementCategory.health,
        ),
        const Achievement(
          id: 'tried_all_types',
          title: 'Tried All Types',
          description: 'Try every workout type at least once. Variety is the spice of fitness!',
          iconData: Icons.category,
          category: AchievementCategory.milestone,
        ),
        const Achievement(
          id: 'early_bird',
          title: 'Early Bird',
          description: 'Complete a workout before 7 AM. The early bird gets the gains!',
          iconData: Icons.wb_sunny,
          category: AchievementCategory.milestone,
        ),
      ];
}

/// Categories for grouping achievements.
enum AchievementCategory {
  workout('Workout'),
  consistency('Consistency'),
  health('Health'),
  milestone('Milestone');

  final String label;
  const AchievementCategory(this.label);
}
