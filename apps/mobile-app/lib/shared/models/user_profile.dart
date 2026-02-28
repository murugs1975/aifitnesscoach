class UserProfile {
  final String id;
  final String email;
  final String? displayName;
  final String? photoUrl;
  final DateTime createdAt;
  final DateTime updatedAt;
  final UserGoals? goals;
  final UserPreferences? preferences;
  final String? registrationStatus;

  const UserProfile({
    required this.id,
    required this.email,
    this.displayName,
    this.photoUrl,
    required this.createdAt,
    required this.updatedAt,
    this.goals,
    this.preferences,
    this.registrationStatus,
  });

  UserProfile copyWith({
    String? id,
    String? email,
    String? displayName,
    String? photoUrl,
    DateTime? createdAt,
    DateTime? updatedAt,
    UserGoals? goals,
    UserPreferences? preferences,
    String? registrationStatus,
  }) {
    return UserProfile(
      id: id ?? this.id,
      email: email ?? this.email,
      displayName: displayName ?? this.displayName,
      photoUrl: photoUrl ?? this.photoUrl,
      createdAt: createdAt ?? this.createdAt,
      updatedAt: updatedAt ?? this.updatedAt,
      goals: goals ?? this.goals,
      preferences: preferences ?? this.preferences,
      registrationStatus: registrationStatus ?? this.registrationStatus,
    );
  }

  factory UserProfile.fromJson(Map<String, dynamic> json) {
    return UserProfile(
      id: json['id'] as String,
      email: json['email'] as String,
      displayName: json['displayName'] as String? ?? json['display_name'] as String?,
      photoUrl: json['photoUrl'] as String? ?? json['photo_url'] as String?,
      createdAt: DateTime.parse(json['createdAt'] as String? ?? json['created_at'] as String),
      updatedAt: DateTime.parse(json['updatedAt'] as String? ?? json['updated_at'] as String),
      goals: json['goals'] != null
          ? UserGoals.fromJson(json['goals'] as Map<String, dynamic>)
          : null,
      preferences: json['preferences'] != null
          ? UserPreferences.fromJson(
              json['preferences'] as Map<String, dynamic>)
          : null,
      registrationStatus: json['registrationStatus'] as String? ?? json['registration_status'] as String?,
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'email': email,
      'displayName': displayName,
      'photoUrl': photoUrl,
      'createdAt': createdAt.toIso8601String(),
      'updatedAt': updatedAt.toIso8601String(),
      'goals': goals?.toJson(),
      'preferences': preferences?.toJson(),
      'registrationStatus': registrationStatus,
    };
  }

  @override
  bool operator ==(Object other) {
    if (identical(this, other)) return true;
    return other is UserProfile &&
        other.id == id &&
        other.email == email &&
        other.displayName == displayName;
  }

  @override
  int get hashCode => Object.hash(id, email, displayName);
}

class UserGoals {
  final double? targetWeight;
  final int? weeklyWorkouts;
  final int? dailyCalories;
  final int? dailySteps;

  const UserGoals({
    this.targetWeight,
    this.weeklyWorkouts,
    this.dailyCalories,
    this.dailySteps,
  });

  UserGoals copyWith({
    double? targetWeight,
    int? weeklyWorkouts,
    int? dailyCalories,
    int? dailySteps,
  }) {
    return UserGoals(
      targetWeight: targetWeight ?? this.targetWeight,
      weeklyWorkouts: weeklyWorkouts ?? this.weeklyWorkouts,
      dailyCalories: dailyCalories ?? this.dailyCalories,
      dailySteps: dailySteps ?? this.dailySteps,
    );
  }

  factory UserGoals.fromJson(Map<String, dynamic> json) {
    return UserGoals(
      targetWeight: (json['targetWeight'] as num?)?.toDouble(),
      weeklyWorkouts: json['weeklyWorkouts'] as int?,
      dailyCalories: json['dailyCalories'] as int?,
      dailySteps: json['dailySteps'] as int?,
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'targetWeight': targetWeight,
      'weeklyWorkouts': weeklyWorkouts,
      'dailyCalories': dailyCalories,
      'dailySteps': dailySteps,
    };
  }
}

class UserPreferences {
  final bool darkMode;
  final bool notifications;
  final String measurementUnit;
  final String language;
  final DataMode dataMode;

  const UserPreferences({
    this.darkMode = false,
    this.notifications = true,
    this.measurementUnit = 'metric',
    this.language = 'en',
    this.dataMode = DataMode.defaultMode,
  });

  UserPreferences copyWith({
    bool? darkMode,
    bool? notifications,
    String? measurementUnit,
    String? language,
    DataMode? dataMode,
  }) {
    return UserPreferences(
      darkMode: darkMode ?? this.darkMode,
      notifications: notifications ?? this.notifications,
      measurementUnit: measurementUnit ?? this.measurementUnit,
      language: language ?? this.language,
      dataMode: dataMode ?? this.dataMode,
    );
  }

  factory UserPreferences.fromJson(Map<String, dynamic> json) {
    return UserPreferences(
      darkMode: json['darkMode'] as bool? ?? false,
      notifications: json['notifications'] as bool? ?? true,
      measurementUnit: json['measurementUnit'] as String? ?? 'metric',
      language: json['language'] as String? ?? 'en',
      dataMode: DataMode.values.firstWhere(
        (e) => e.name == json['dataMode'],
        orElse: () => DataMode.defaultMode,
      ),
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'darkMode': darkMode,
      'notifications': notifications,
      'measurementUnit': measurementUnit,
      'language': language,
      'dataMode': dataMode.name,
    };
  }
}

enum DataMode {
  defaultMode,
  manual,
}
