class WorkoutPlan {
  final String? id;
  final String? userId;
  final String name;
  final String? description;
  final String difficultyLevel;
  final int durationWeeks;
  final int workoutsPerWeek;
  final List<String> focusAreas;
  final List<String> equipmentRequired;
  final String? targetDate;
  final String status;
  final DateTime? createdAt;
  final DateTime? updatedAt;

  const WorkoutPlan({
    this.id,
    this.userId,
    required this.name,
    this.description,
    this.difficultyLevel = 'intermediate',
    this.durationWeeks = 4,
    this.workoutsPerWeek = 3,
    this.focusAreas = const [],
    this.equipmentRequired = const [],
    this.targetDate,
    this.status = 'active',
    this.createdAt,
    this.updatedAt,
  });

  factory WorkoutPlan.fromJson(Map<String, dynamic> json) {
    return WorkoutPlan(
      id: json['id'] as String?,
      userId: json['user_id'] as String?,
      name: json['name'] as String? ?? 'Workout Plan',
      description: json['description'] as String?,
      difficultyLevel: json['difficulty_level'] as String? ?? 'intermediate',
      durationWeeks: json['duration_weeks'] as int? ?? 4,
      workoutsPerWeek: json['workouts_per_week'] as int? ?? 3,
      focusAreas: (json['focus_areas'] as List<dynamic>?)
              ?.map((e) => e as String)
              .toList() ??
          [],
      equipmentRequired: (json['equipment_required'] as List<dynamic>?)
              ?.map((e) => e as String)
              .toList() ??
          [],
      targetDate: json['target_date'] as String?,
      status: json['status'] as String? ?? 'active',
      createdAt: json['created_at'] != null
          ? DateTime.parse(json['created_at'] as String)
          : null,
      updatedAt: json['updated_at'] != null
          ? DateTime.parse(json['updated_at'] as String)
          : null,
    );
  }

  Map<String, dynamic> toJson() => {
        if (id != null) 'id': id,
        'name': name,
        'description': description,
        'difficulty_level': difficultyLevel,
        'duration_weeks': durationWeeks,
        'workouts_per_week': workoutsPerWeek,
        'focus_areas': focusAreas,
        'equipment_required': equipmentRequired,
        'target_date': targetDate,
        'status': status,
      };
}

class NutritionPlan {
  final String? id;
  final String? userId;
  final int? dailyCalories;
  final int? proteinGrams;
  final int? carbGrams;
  final int? fatGrams;
  final Map<String, dynamic>? mealSuggestions;
  final String? targetDate;
  final String status;
  final DateTime? createdAt;

  const NutritionPlan({
    this.id,
    this.userId,
    this.dailyCalories,
    this.proteinGrams,
    this.carbGrams,
    this.fatGrams,
    this.mealSuggestions,
    this.targetDate,
    this.status = 'active',
    this.createdAt,
  });

  factory NutritionPlan.fromJson(Map<String, dynamic> json) {
    return NutritionPlan(
      id: json['id'] as String?,
      userId: json['user_id'] as String?,
      dailyCalories: json['daily_calories'] as int?,
      proteinGrams: json['protein_grams'] as int?,
      carbGrams: json['carb_grams'] as int?,
      fatGrams: json['fat_grams'] as int?,
      mealSuggestions: json['meal_suggestions'] as Map<String, dynamic>?,
      targetDate: json['target_date'] as String?,
      status: json['status'] as String? ?? 'active',
      createdAt: json['created_at'] != null
          ? DateTime.parse(json['created_at'] as String)
          : null,
    );
  }

  Map<String, dynamic> toJson() => {
        if (id != null) 'id': id,
        'daily_calories': dailyCalories,
        'protein_grams': proteinGrams,
        'carb_grams': carbGrams,
        'fat_grams': fatGrams,
        'meal_suggestions': mealSuggestions,
        'target_date': targetDate,
        'status': status,
      };
}

class RecoveryPlan {
  final String? id;
  final String? userId;
  final String name;
  final String? description;
  final List<String> focusAreas;
  final Map<String, dynamic>? recommendations;
  final String? targetDate;
  final String status;
  final DateTime? createdAt;
  final DateTime? updatedAt;

  const RecoveryPlan({
    this.id,
    this.userId,
    required this.name,
    this.description,
    this.focusAreas = const [],
    this.recommendations,
    this.targetDate,
    this.status = 'active',
    this.createdAt,
    this.updatedAt,
  });

  factory RecoveryPlan.fromJson(Map<String, dynamic> json) {
    return RecoveryPlan(
      id: json['id'] as String?,
      userId: json['user_id'] as String?,
      name: json['name'] as String? ?? 'Recovery Plan',
      description: json['description'] as String?,
      focusAreas: (json['focus_areas'] as List<dynamic>?)
              ?.map((e) => e as String)
              .toList() ??
          [],
      recommendations: json['recommendations'] as Map<String, dynamic>?,
      targetDate: json['target_date'] as String?,
      status: json['status'] as String? ?? 'active',
      createdAt: json['created_at'] != null
          ? DateTime.parse(json['created_at'] as String)
          : null,
      updatedAt: json['updated_at'] != null
          ? DateTime.parse(json['updated_at'] as String)
          : null,
    );
  }

  Map<String, dynamic> toJson() => {
        if (id != null) 'id': id,
        'name': name,
        'description': description,
        'focus_areas': focusAreas,
        'recommendations': recommendations,
        'target_date': targetDate,
        'status': status,
      };
}
