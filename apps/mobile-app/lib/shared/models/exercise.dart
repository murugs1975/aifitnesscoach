class Exercise {
  final String id;
  final String name;
  final int? sets;
  final int? reps;
  final int? durationSeconds;
  final double? weight;
  final String? instructions;
  final String? videoUrl;
  final List<String> muscleGroups;
  final String? equipment;

  const Exercise({
    required this.id,
    required this.name,
    this.sets,
    this.reps,
    this.durationSeconds,
    this.weight,
    this.instructions,
    this.videoUrl,
    this.muscleGroups = const [],
    this.equipment,
  });

  Exercise copyWith({
    String? id,
    String? name,
    int? sets,
    int? reps,
    int? durationSeconds,
    double? weight,
    String? instructions,
    String? videoUrl,
    List<String>? muscleGroups,
    String? equipment,
  }) {
    return Exercise(
      id: id ?? this.id,
      name: name ?? this.name,
      sets: sets ?? this.sets,
      reps: reps ?? this.reps,
      durationSeconds: durationSeconds ?? this.durationSeconds,
      weight: weight ?? this.weight,
      instructions: instructions ?? this.instructions,
      videoUrl: videoUrl ?? this.videoUrl,
      muscleGroups: muscleGroups ?? this.muscleGroups,
      equipment: equipment ?? this.equipment,
    );
  }

  factory Exercise.fromJson(Map<String, dynamic> json) {
    return Exercise(
      id: json['id'] as String,
      name: json['name'] as String,
      sets: json['sets'] as int?,
      reps: json['reps'] as int?,
      durationSeconds: json['durationSeconds'] as int?,
      weight: (json['weight'] as num?)?.toDouble(),
      instructions: json['instructions'] as String?,
      videoUrl: json['videoUrl'] as String?,
      muscleGroups: (json['muscleGroups'] as List<dynamic>?)
              ?.map((e) => e as String)
              .toList() ??
          [],
      equipment: json['equipment'] as String?,
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'name': name,
      'sets': sets,
      'reps': reps,
      'durationSeconds': durationSeconds,
      'weight': weight,
      'instructions': instructions,
      'videoUrl': videoUrl,
      'muscleGroups': muscleGroups,
      'equipment': equipment,
    };
  }

  String get setsRepsDisplay {
    if (sets != null && reps != null) {
      return '$sets x $reps';
    }
    if (durationSeconds != null) {
      final minutes = durationSeconds! ~/ 60;
      final seconds = durationSeconds! % 60;
      if (minutes > 0) {
        return seconds > 0 ? '${minutes}m ${seconds}s' : '${minutes}m';
      }
      return '${seconds}s';
    }
    return '';
  }
}
