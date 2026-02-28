import 'recommendation.dart';
import 'ai_context.dart';

class MessageMetadata {
  final int? tokensUsed;
  final String? model;
  final double? voiceDurationSeconds;
  final double? confidence;
  final bool hasExplanation;

  const MessageMetadata({
    this.tokensUsed,
    this.model,
    this.voiceDurationSeconds,
    this.confidence,
    this.hasExplanation = false,
  });

  factory MessageMetadata.fromJson(Map<String, dynamic> json) {
    return MessageMetadata(
      tokensUsed: json['tokens_used'] as int?,
      model: json['model'] as String?,
      voiceDurationSeconds:
          (json['voice_duration_seconds'] as num?)?.toDouble(),
      confidence: (json['confidence'] as num?)?.toDouble(),
      hasExplanation: json['has_explanation'] as bool? ?? false,
    );
  }
}

class ChatMessage {
  final String id;
  final String content;
  final bool isUser;
  final DateTime timestamp;
  final MessageStatus status;
  final String? contentType;
  final List<String>? suggestions;
  final List<Recommendation>? recommendations;
  final MessageMetadata? metadata;
  final AIContextSummary? aiContext;

  const ChatMessage({
    required this.id,
    required this.content,
    required this.isUser,
    required this.timestamp,
    this.status = MessageStatus.sent,
    this.contentType,
    this.suggestions,
    this.recommendations,
    this.metadata,
    this.aiContext,
  });

  factory ChatMessage.fromJson(Map<String, dynamic> json) {
    // Support both API format (role/created_at) and local format (isUser/timestamp)
    final bool isUser;
    if (json.containsKey('isUser')) {
      isUser = json['isUser'] as bool;
    } else {
      isUser = json['role'] == 'user';
    }

    final DateTime timestamp;
    if (json.containsKey('timestamp')) {
      timestamp = DateTime.parse(json['timestamp'] as String);
    } else if (json.containsKey('created_at')) {
      timestamp = DateTime.parse(json['created_at'] as String);
    } else {
      timestamp = DateTime.now();
    }

    // Parse recommendations
    List<Recommendation>? recommendations;
    if (json['recommendations'] is List) {
      recommendations = (json['recommendations'] as List<dynamic>)
          .map((e) => Recommendation.fromJson(e as Map<String, dynamic>))
          .toList();
    }

    // Parse metadata
    MessageMetadata? metadata;
    if (json['metadata'] is Map<String, dynamic>) {
      metadata =
          MessageMetadata.fromJson(json['metadata'] as Map<String, dynamic>);
    }

    // Parse AI context
    AIContextSummary? aiContext;
    if (json['ai_context'] is Map<String, dynamic>) {
      aiContext = AIContextSummary.fromJson(
          json['ai_context'] as Map<String, dynamic>);
    }

    return ChatMessage(
      id: json['id'] as String,
      content: json['content'] as String,
      isUser: isUser,
      timestamp: timestamp,
      status: MessageStatus.values.firstWhere(
        (e) => e.name == (json['status'] as String?),
        orElse: () => MessageStatus.sent,
      ),
      contentType: json['content_type'] as String?,
      suggestions: (json['suggestions'] as List<dynamic>?)
          ?.map((e) => e as String)
          .toList(),
      recommendations: recommendations,
      metadata: metadata,
      aiContext: aiContext,
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'id': id,
      'content': content,
      'isUser': isUser,
      'timestamp': timestamp.toIso8601String(),
      'status': status.name,
      'content_type': contentType,
      'suggestions': suggestions,
    };
  }

  ChatMessage copyWith({
    String? id,
    String? content,
    bool? isUser,
    DateTime? timestamp,
    MessageStatus? status,
    String? contentType,
    List<String>? suggestions,
    List<Recommendation>? recommendations,
    MessageMetadata? metadata,
    AIContextSummary? aiContext,
  }) {
    return ChatMessage(
      id: id ?? this.id,
      content: content ?? this.content,
      isUser: isUser ?? this.isUser,
      timestamp: timestamp ?? this.timestamp,
      status: status ?? this.status,
      contentType: contentType ?? this.contentType,
      suggestions: suggestions ?? this.suggestions,
      recommendations: recommendations ?? this.recommendations,
      metadata: metadata ?? this.metadata,
      aiContext: aiContext ?? this.aiContext,
    );
  }
}

enum MessageStatus {
  sending,
  sent,
  delivered,
  error,
}
