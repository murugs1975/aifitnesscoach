import 'exercise.dart';

class Workout {
  final String id;
  final String name;
  final WorkoutType type;
  final int durationMinutes;
  final int? caloriesBurned;
  final DateTime scheduledAt;
  final DateTime? completedAt;
  final List<Exercise> exercises;
  final WorkoutStatus status;
  final String? notes;
  final int? difficultyRating;

  const Workout({
    required this.id,
    required this.name,
    required this.type,
    required this.durationMinutes,
    this.caloriesBurned,
    required this.scheduledAt,
    this.completedAt,
    this.exercises = const [],
    this.status = WorkoutStatus.scheduled,
    this.notes,
    this.difficultyRating,
  });

  bool get isCompleted => status == WorkoutStatus.completed;
  bool get isInProgress => status == WorkoutStatus.inProgress;
  bool get isScheduled => status == WorkoutStatus.scheduled;

  Workout copyWith({
    String? id,
    String? name,
    WorkoutType? type,
    int? durationMinutes,
    int? caloriesBurned,
    DateTime? scheduledAt,
    DateTime? completedAt,
    List<Exercise>? exercises,
    WorkoutStatus? status,
    String? notes,
    int? difficultyRating,
  }) {
    return Workout(
      id: id ?? this.id,
      name: name ?? this.name,
      type: type ?? this.type,
      durationMinutes: durationMinutes ?? this.durationMinutes,
      caloriesBurned: caloriesBurned ?? this.caloriesBurned,
      scheduledAt: scheduledAt ?? this.scheduledAt,
      completedAt: completedAt ?? this.completedAt,
      exercises: exercises ?? this.exercises,
      status: status ?? this.status,
      notes: notes ?? this.notes,
      difficultyRating: difficultyRating ?? this.difficultyRating,
    );
  }

  factory Workout.fromJson(Map<String, dynamic> json) {
    return Workout(
      id: json['id'] as String,
      name: json['name'] as String,
      type: WorkoutType.values.firstWhere(
        (e) => e.name == json['type'],
        orElse: () => WorkoutType.strength,
      ),
      durationMinutes: json['durationMinutes'] as int,
      caloriesBurned: json['caloriesBurned'] as int?,
      scheduledAt: DateTime.parse(json['scheduledAt'] as String),
      completedAt: json['completedAt'] != null
          ? DateTime.parse(json['completedAt'] as String)
          : null,
      exercises: (json['exercises'] as List<dynamic>?)
              ?.map((e) => Exercise.fromJson(e as Map<String, dynamic>))
              .toList() ??
          [],
      status: WorkoutStatus.values.firstWhere(
        (e) => e.name == json['status'],
        orElse: () => WorkoutStatus.scheduled,
      ),
      notes: json['notes'] as String?,
      difficultyRating: json['difficultyRating'] as int?,
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'name': name,
      'type': type.name,
      'durationMinutes': durationMinutes,
      'caloriesBurned': caloriesBurned,
      'scheduledAt': scheduledAt.toIso8601String(),
      'completedAt': completedAt?.toIso8601String(),
      'exercises': exercises.map((e) => e.toJson()).toList(),
      'status': status.name,
      'notes': notes,
      'difficultyRating': difficultyRating,
    };
  }

  @override
  bool operator ==(Object other) {
    if (identical(this, other)) return true;
    return other is Workout && other.id == id;
  }

  @override
  int get hashCode => id.hashCode;
}

enum WorkoutType {
  strength('Strength', '💪'),
  cardio('Cardio', '🏃'),
  hiit('HIIT', '🔥'),
  yoga('Yoga', '🧘'),
  pilates('Pilates', '🤸'),
  cycling('Cycling', '🚴'),
  running('Running', '🏃'),
  swimming('Swimming', '🏊'),
  stretching('Stretching', '🙆'),
  custom('Custom', '⭐');

  final String label;
  final String emoji;
  const WorkoutType(this.label, this.emoji);
}

enum WorkoutStatus {
  scheduled,
  inProgress,
  completed,
  skipped,
  cancelled,
}
