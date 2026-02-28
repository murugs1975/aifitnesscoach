import '../../models/exercise.dart';
import '../../models/workout.dart';

class MockExerciseDatabase {
  /// Map of exercise ID to workout type for categorization
  static final Map<String, WorkoutType> _exerciseTypes = {};

  static final List<Exercise> allExercises = _buildExercises();

  static List<Exercise> _buildExercises() {
    final exercises = <Exercise>[];

    void add(Exercise e, WorkoutType type) {
      _exerciseTypes[e.id] = type;
      exercises.add(e);
    }

    // Strength - Upper Body
    add(const Exercise(
      id: 'ex-1', name: 'Bench Press',
      instructions: 'Lie on a flat bench and press the barbell upward.',
      muscleGroups: ['Chest', 'Triceps', 'Shoulders'],
      equipment: 'Barbell, Bench', sets: 4, reps: 10,
    ), WorkoutType.strength);

    add(const Exercise(
      id: 'ex-2', name: 'Dumbbell Rows',
      instructions: 'Bend over and pull a dumbbell to your hip.',
      muscleGroups: ['Back', 'Biceps'],
      equipment: 'Dumbbell', sets: 3, reps: 12,
    ), WorkoutType.strength);

    add(const Exercise(
      id: 'ex-3', name: 'Overhead Press',
      instructions: 'Press the barbell overhead from shoulder height.',
      muscleGroups: ['Shoulders', 'Triceps'],
      equipment: 'Barbell', sets: 4, reps: 8,
    ), WorkoutType.strength);

    add(const Exercise(
      id: 'ex-4', name: 'Pull-ups',
      instructions: 'Hang from a bar and pull your chin above it.',
      muscleGroups: ['Back', 'Biceps', 'Core'],
      equipment: 'Pull-up Bar', sets: 3, reps: 8,
    ), WorkoutType.strength);

    add(const Exercise(
      id: 'ex-5', name: 'Bicep Curls',
      instructions: 'Curl dumbbells from hip to shoulder level.',
      muscleGroups: ['Biceps'],
      equipment: 'Dumbbell', sets: 3, reps: 12,
    ), WorkoutType.strength);

    add(const Exercise(
      id: 'ex-6', name: 'Tricep Dips',
      instructions: 'Lower and raise your body using parallel bars.',
      muscleGroups: ['Triceps', 'Chest', 'Shoulders'],
      equipment: 'Dip Station', sets: 3, reps: 10,
    ), WorkoutType.strength);

    add(const Exercise(
      id: 'ex-7', name: 'Lateral Raises',
      instructions: 'Raise dumbbells to the side until arms are parallel to floor.',
      muscleGroups: ['Shoulders'],
      equipment: 'Dumbbell', sets: 3, reps: 15,
    ), WorkoutType.strength);

    add(const Exercise(
      id: 'ex-8', name: 'Push-ups',
      instructions: 'Lower and push your body up from the floor.',
      muscleGroups: ['Chest', 'Triceps', 'Shoulders', 'Core'],
      sets: 3, reps: 15,
    ), WorkoutType.strength);

    // Strength - Lower Body
    add(const Exercise(
      id: 'ex-9', name: 'Barbell Squats',
      instructions: 'Place barbell on shoulders and squat down to parallel.',
      muscleGroups: ['Quadriceps', 'Glutes', 'Hamstrings'],
      equipment: 'Barbell, Squat Rack', sets: 4, reps: 10,
    ), WorkoutType.strength);

    add(const Exercise(
      id: 'ex-10', name: 'Deadlifts',
      instructions: 'Lift barbell from the floor to hip height.',
      muscleGroups: ['Back', 'Glutes', 'Hamstrings', 'Core'],
      equipment: 'Barbell', sets: 4, reps: 8,
    ), WorkoutType.strength);

    add(const Exercise(
      id: 'ex-11', name: 'Lunges',
      instructions: 'Step forward and lower your back knee toward the ground.',
      muscleGroups: ['Quadriceps', 'Glutes', 'Hamstrings'],
      equipment: 'Dumbbell', sets: 3, reps: 12,
    ), WorkoutType.strength);

    add(const Exercise(
      id: 'ex-12', name: 'Leg Press',
      instructions: 'Push the platform away using your legs.',
      muscleGroups: ['Quadriceps', 'Glutes'],
      equipment: 'Leg Press Machine', sets: 4, reps: 12,
    ), WorkoutType.strength);

    add(const Exercise(
      id: 'ex-13', name: 'Calf Raises',
      instructions: 'Rise onto your toes and lower back down.',
      muscleGroups: ['Calves'],
      sets: 3, reps: 20,
    ), WorkoutType.strength);

    add(const Exercise(
      id: 'ex-14', name: 'Romanian Deadlift',
      instructions: 'Hinge at hips with slight knee bend, lowering barbell along legs.',
      muscleGroups: ['Hamstrings', 'Glutes', 'Back'],
      equipment: 'Barbell', sets: 3, reps: 10,
    ), WorkoutType.strength);

    // Core
    add(const Exercise(
      id: 'ex-15', name: 'Plank',
      instructions: 'Hold a push-up position with straight arms.',
      muscleGroups: ['Core', 'Shoulders'],
      sets: 3, reps: 1, durationSeconds: 60,
    ), WorkoutType.strength);

    add(const Exercise(
      id: 'ex-16', name: 'Russian Twists',
      instructions: 'Sit with feet off the floor and twist side to side.',
      muscleGroups: ['Core', 'Obliques'],
      sets: 3, reps: 20,
    ), WorkoutType.strength);

    add(const Exercise(
      id: 'ex-17', name: 'Hanging Leg Raises',
      instructions: 'Hang from a bar and raise your legs to parallel.',
      muscleGroups: ['Core', 'Hip Flexors'],
      equipment: 'Pull-up Bar', sets: 3, reps: 12,
    ), WorkoutType.strength);

    // Cardio
    add(const Exercise(
      id: 'ex-18', name: 'Treadmill Run',
      instructions: 'Run at a steady pace on the treadmill.',
      muscleGroups: ['Legs', 'Cardiovascular'],
      equipment: 'Treadmill', sets: 1, reps: 1, durationSeconds: 1800,
    ), WorkoutType.cardio);

    add(const Exercise(
      id: 'ex-19', name: 'Stationary Bike',
      instructions: 'Cycle at moderate intensity.',
      muscleGroups: ['Legs', 'Cardiovascular'],
      equipment: 'Stationary Bike', sets: 1, reps: 1, durationSeconds: 1800,
    ), WorkoutType.cycling);

    add(const Exercise(
      id: 'ex-20', name: 'Jump Rope',
      instructions: 'Jump over a rope at a steady pace.',
      muscleGroups: ['Legs', 'Shoulders', 'Cardiovascular'],
      equipment: 'Jump Rope', sets: 5, reps: 1, durationSeconds: 120,
    ), WorkoutType.cardio);

    add(const Exercise(
      id: 'ex-21', name: 'Rowing Machine',
      instructions: 'Row at moderate intensity on the machine.',
      muscleGroups: ['Back', 'Arms', 'Legs', 'Cardiovascular'],
      equipment: 'Rowing Machine', sets: 1, reps: 1, durationSeconds: 1200,
    ), WorkoutType.cardio);

    add(const Exercise(
      id: 'ex-22', name: 'Elliptical Trainer',
      instructions: 'Use the elliptical at moderate pace.',
      muscleGroups: ['Legs', 'Arms', 'Cardiovascular'],
      equipment: 'Elliptical', sets: 1, reps: 1, durationSeconds: 1800,
    ), WorkoutType.cardio);

    // HIIT
    add(const Exercise(
      id: 'ex-23', name: 'Burpees',
      instructions: 'Drop to a push-up, jump up, and clap overhead.',
      muscleGroups: ['Full Body', 'Cardiovascular'],
      sets: 4, reps: 10,
    ), WorkoutType.hiit);

    add(const Exercise(
      id: 'ex-24', name: 'Mountain Climbers',
      instructions: 'In plank position, drive knees to chest alternately.',
      muscleGroups: ['Core', 'Shoulders', 'Cardiovascular'],
      sets: 4, reps: 20,
    ), WorkoutType.hiit);

    add(const Exercise(
      id: 'ex-25', name: 'Box Jumps',
      instructions: 'Jump onto a box and step back down.',
      muscleGroups: ['Legs', 'Glutes', 'Cardiovascular'],
      equipment: 'Box', sets: 4, reps: 10,
    ), WorkoutType.hiit);

    add(const Exercise(
      id: 'ex-26', name: 'Kettlebell Swings',
      instructions: 'Swing a kettlebell from between your legs to chest height.',
      muscleGroups: ['Glutes', 'Hamstrings', 'Core', 'Shoulders'],
      equipment: 'Kettlebell', sets: 4, reps: 15,
    ), WorkoutType.hiit);

    add(const Exercise(
      id: 'ex-27', name: 'Sprint Intervals',
      instructions: 'Alternate between sprinting and walking.',
      muscleGroups: ['Legs', 'Cardiovascular'],
      sets: 8, reps: 1, durationSeconds: 30,
    ), WorkoutType.hiit);

    add(const Exercise(
      id: 'ex-28', name: 'Battle Ropes',
      instructions: 'Slam ropes up and down for maximum intensity.',
      muscleGroups: ['Arms', 'Shoulders', 'Core', 'Cardiovascular'],
      equipment: 'Battle Ropes', sets: 4, reps: 1, durationSeconds: 30,
    ), WorkoutType.hiit);

    // Yoga
    add(const Exercise(
      id: 'ex-29', name: 'Sun Salutation',
      instructions: 'A flowing sequence of 12 yoga poses.',
      muscleGroups: ['Full Body', 'Flexibility'],
      equipment: 'Yoga Mat', sets: 3, reps: 1, durationSeconds: 180,
    ), WorkoutType.yoga);

    add(const Exercise(
      id: 'ex-30', name: 'Warrior Pose',
      instructions: 'Stand with legs wide, front knee bent, arms extended.',
      muscleGroups: ['Legs', 'Core', 'Shoulders'],
      equipment: 'Yoga Mat', sets: 2, reps: 1, durationSeconds: 60,
    ), WorkoutType.yoga);

    add(const Exercise(
      id: 'ex-31', name: 'Downward Dog',
      instructions: 'Form an inverted V shape with your body.',
      muscleGroups: ['Shoulders', 'Hamstrings', 'Calves'],
      equipment: 'Yoga Mat', sets: 3, reps: 1, durationSeconds: 45,
    ), WorkoutType.yoga);

    add(const Exercise(
      id: 'ex-32', name: 'Tree Pose',
      instructions: 'Stand on one leg with the other foot against inner thigh.',
      muscleGroups: ['Legs', 'Core'],
      equipment: 'Yoga Mat', sets: 2, reps: 1, durationSeconds: 45,
    ), WorkoutType.yoga);

    add(const Exercise(
      id: 'ex-33', name: "Child's Pose",
      instructions: 'Kneel and fold forward with arms extended.',
      muscleGroups: ['Back', 'Hips', 'Flexibility'],
      equipment: 'Yoga Mat', sets: 2, reps: 1, durationSeconds: 60,
    ), WorkoutType.yoga);

    // Stretching
    add(const Exercise(
      id: 'ex-34', name: 'Hamstring Stretch',
      instructions: 'Sit and reach toward your toes with legs extended.',
      muscleGroups: ['Hamstrings'],
      sets: 2, reps: 1, durationSeconds: 30,
    ), WorkoutType.stretching);

    add(const Exercise(
      id: 'ex-35', name: 'Quad Stretch',
      instructions: 'Stand on one leg and pull the other foot to your glute.',
      muscleGroups: ['Quadriceps'],
      sets: 2, reps: 1, durationSeconds: 30,
    ), WorkoutType.stretching);

    add(const Exercise(
      id: 'ex-36', name: 'Shoulder Stretch',
      instructions: 'Pull one arm across your chest using the other arm.',
      muscleGroups: ['Shoulders'],
      sets: 2, reps: 1, durationSeconds: 30,
    ), WorkoutType.stretching);

    add(const Exercise(
      id: 'ex-37', name: 'Hip Flexor Stretch',
      instructions: 'Lunge position with back knee on ground, push hips forward.',
      muscleGroups: ['Hip Flexors', 'Quadriceps'],
      sets: 2, reps: 1, durationSeconds: 30,
    ), WorkoutType.stretching);

    add(const Exercise(
      id: 'ex-38', name: 'Cat-Cow Stretch',
      instructions: 'On all fours, alternate arching and rounding your back.',
      muscleGroups: ['Back', 'Core'],
      sets: 2, reps: 10,
    ), WorkoutType.stretching);

    // Pilates
    add(const Exercise(
      id: 'ex-39', name: 'The Hundred',
      instructions: 'Pump arms while holding legs at 45 degrees.',
      muscleGroups: ['Core'],
      equipment: 'Mat', sets: 1, reps: 100,
    ), WorkoutType.pilates);

    add(const Exercise(
      id: 'ex-40', name: 'Roll Up',
      instructions: 'Lie flat and slowly roll up to a seated position.',
      muscleGroups: ['Core', 'Flexibility'],
      equipment: 'Mat', sets: 3, reps: 8,
    ), WorkoutType.pilates);

    add(const Exercise(
      id: 'ex-41', name: 'Single Leg Circle',
      instructions: 'Lie on back and circle one leg in the air.',
      muscleGroups: ['Core', 'Hip Flexors'],
      equipment: 'Mat', sets: 2, reps: 10,
    ), WorkoutType.pilates);

    // Swimming
    add(const Exercise(
      id: 'ex-42', name: 'Freestyle Laps',
      instructions: 'Swim freestyle at a moderate pace.',
      muscleGroups: ['Full Body', 'Cardiovascular'],
      equipment: 'Pool', sets: 1, reps: 20,
    ), WorkoutType.swimming);

    add(const Exercise(
      id: 'ex-43', name: 'Backstroke Laps',
      instructions: 'Swim backstroke at a moderate pace.',
      muscleGroups: ['Back', 'Arms', 'Cardiovascular'],
      equipment: 'Pool', sets: 1, reps: 10,
    ), WorkoutType.swimming);

    add(const Exercise(
      id: 'ex-44', name: 'Breaststroke Laps',
      instructions: 'Swim breaststroke at a moderate pace.',
      muscleGroups: ['Chest', 'Legs', 'Cardiovascular'],
      equipment: 'Pool', sets: 1, reps: 10,
    ), WorkoutType.swimming);

    // Running
    add(const Exercise(
      id: 'ex-45', name: 'Easy Run',
      instructions: 'Run at a comfortable conversational pace.',
      muscleGroups: ['Legs', 'Cardiovascular'],
      sets: 1, reps: 1, durationSeconds: 1800,
    ), WorkoutType.running);

    add(const Exercise(
      id: 'ex-46', name: 'Tempo Run',
      instructions: 'Run at a comfortably hard pace.',
      muscleGroups: ['Legs', 'Cardiovascular'],
      sets: 1, reps: 1, durationSeconds: 1200,
    ), WorkoutType.running);

    add(const Exercise(
      id: 'ex-47', name: 'Interval Run',
      instructions: 'Alternate between fast and slow running.',
      muscleGroups: ['Legs', 'Cardiovascular'],
      sets: 6, reps: 1, durationSeconds: 120,
    ), WorkoutType.running);

    add(const Exercise(
      id: 'ex-48', name: 'Hill Sprints',
      instructions: 'Sprint uphill and walk back down.',
      muscleGroups: ['Legs', 'Glutes', 'Cardiovascular'],
      sets: 8, reps: 1, durationSeconds: 20,
    ), WorkoutType.running);

    return exercises;
  }

  static WorkoutType? getExerciseType(String exerciseId) {
    return _exerciseTypes[exerciseId];
  }

  static List<Exercise> getByType(WorkoutType type) {
    return allExercises
        .where((e) => _exerciseTypes[e.id] == type)
        .toList();
  }

  static List<Exercise> getByMuscleGroup(String muscleGroup) {
    return allExercises
        .where((e) => e.muscleGroups.contains(muscleGroup))
        .toList();
  }

  static List<String> get allMuscleGroups {
    final groups = <String>{};
    for (final exercise in allExercises) {
      groups.addAll(exercise.muscleGroups);
    }
    return groups.toList()..sort();
  }

  static List<String> get allEquipment {
    final equipment = <String>{};
    for (final exercise in allExercises) {
      if (exercise.equipment != null) {
        equipment.add(exercise.equipment!);
      }
    }
    return equipment.toList()..sort();
  }

  static Exercise? getById(String id) {
    try {
      return allExercises.firstWhere((e) => e.id == id);
    } catch (_) {
      return null;
    }
  }

  static List<Exercise> search(String query) {
    final lower = query.toLowerCase();
    return allExercises.where((e) {
      return e.name.toLowerCase().contains(lower) ||
          (e.instructions?.toLowerCase().contains(lower) ?? false) ||
          e.muscleGroups.any((g) => g.toLowerCase().contains(lower));
    }).toList();
  }
}
