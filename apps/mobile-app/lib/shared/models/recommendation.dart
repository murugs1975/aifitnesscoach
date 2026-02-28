enum RecommendationType { workout, nutrition, recovery }

enum RecommendationStatus { suggested, accepted, inProgress, completed, skipped }

class Recommendation {
  final String id;
  final String? conversationId;
  final String? messageId;
  final RecommendationType type;
  final String title;
  final String description;
  final Map<String, dynamic>? details;
  final RecommendationStatus status;
  final DateTime createdAt;

  const Recommendation({
    required this.id,
    this.conversationId,
    this.messageId,
    required this.type,
    required this.title,
    required this.description,
    this.details,
    this.status = RecommendationStatus.suggested,
    required this.createdAt,
  });

  factory Recommendation.fromJson(Map<String, dynamic> json) {
    return Recommendation(
      id: json['id'] as String,
      conversationId: json['conversation_id'] as String?,
      messageId: json['message_id'] as String?,
      type: _parseType(json['type'] as String? ?? 'workout'),
      title: json['title'] as String? ?? '',
      description: json['description'] as String? ?? '',
      details: json['details'] as Map<String, dynamic>?,
      status: _parseStatus(json['status'] as String? ?? 'suggested'),
      createdAt: json['created_at'] != null
          ? DateTime.parse(json['created_at'] as String)
          : DateTime.now(),
    );
  }

  static RecommendationType _parseType(String type) {
    switch (type) {
      case 'nutrition':
        return RecommendationType.nutrition;
      case 'recovery':
        return RecommendationType.recovery;
      default:
        return RecommendationType.workout;
    }
  }

  static RecommendationStatus _parseStatus(String status) {
    switch (status) {
      case 'accepted':
        return RecommendationStatus.accepted;
      case 'in_progress':
        return RecommendationStatus.inProgress;
      case 'completed':
        return RecommendationStatus.completed;
      case 'skipped':
        return RecommendationStatus.skipped;
      default:
        return RecommendationStatus.suggested;
    }
  }

  Recommendation copyWith({RecommendationStatus? status}) {
    return Recommendation(
      id: id,
      conversationId: conversationId,
      messageId: messageId,
      type: type,
      title: title,
      description: description,
      details: details,
      status: status ?? this.status,
      createdAt: createdAt,
    );
  }
}
