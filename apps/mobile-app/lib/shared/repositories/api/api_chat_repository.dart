import 'dart:async';

import 'package:dio/dio.dart';
import 'package:ai_fitness_coach/core/network/api_status.dart';
import 'package:ai_fitness_coach/core/network/api_client.dart';
import '../../models/chat_message.dart';
import '../../models/recommendation.dart';
import '../../models/ai_context.dart';
import '../chat_repository.dart';

class ApiChatRepository implements ChatRepository {
  final Dio _dio;
  final String _userId;
  final _messageStreamController = StreamController<ChatMessage>.broadcast();

  /// Tracks the current conversation ID so messages are sent to the same thread.
  String? _conversationId;

  ApiChatRepository(ApiStatusNotifier status, {required String userId})
      : _dio = createDioForService('chat', status: status),
        _userId = userId;

  @override
  Future<ChatMessage> sendMessage(String content,
      {String contentType = 'text'}) async {
    final data = <String, dynamic>{
      'message': content,
      'content_type': contentType,
    };
    if (_conversationId != null) {
      data['conversation_id'] = _conversationId;
    }

    final response = await _dio.post(
      '/chat/$_userId/message',
      data: data,
    );

    final responseData = response.data as Map<String, dynamic>;

    // Track conversation ID for subsequent messages
    _conversationId =
        responseData['conversation_id'] as String? ?? _conversationId;

    // The API returns ChatResponse with a 'message' field containing the
    // assistant's reply.
    final messageData = responseData['message'] as Map<String, dynamic>;

    // Extract suggestions from the response
    final suggestionsRaw = responseData['suggestions'] as List<dynamic>?;
    final suggestions = suggestionsRaw
        ?.map((s) => (s as Map<String, dynamic>)['text'] as String)
        .toList();

    final msg = ChatMessage.fromJson({
      ...messageData,
      if (suggestions != null && suggestions.isNotEmpty)
        'suggestions': suggestions,
    });
    _messageStreamController.add(msg);
    return msg;
  }

  @override
  Future<List<ChatMessage>> getHistory({
    int limit = 50,
    String? before,
  }) async {
    try {
      // Step 1: Get the user's conversations
      final convResponse = await _dio.get(
        '/chat/$_userId/history',
        queryParameters: {'limit': 1},
      );

      final convData = convResponse.data as Map<String, dynamic>;
      final conversations = convData['conversations'] as List<dynamic>?;
      if (conversations == null || conversations.isEmpty) return [];

      // Use the most recent conversation
      final latestConv = conversations.first as Map<String, dynamic>;
      final conversationId = latestConv['id'] as String;
      _conversationId = conversationId;

      // Step 2: Get messages for that conversation
      final msgResponse = await _dio.get(
        '/chat/$_userId/conversations/$conversationId/messages',
        queryParameters: {'limit': limit},
      );

      final msgData = msgResponse.data as Map<String, dynamic>;
      final messages = msgData['messages'] as List<dynamic>;
      return messages
          .map((e) => ChatMessage.fromJson(e as Map<String, dynamic>))
          .toList();
    } on DioException {
      return [];
    }
  }

  @override
  Stream<ChatMessage> get messageStream => _messageStreamController.stream;

  @override
  Future<List<Recommendation>> getRecommendations() async {
    try {
      final response = await _dio.get('/chat/$_userId/recommendations');
      final data = response.data;
      final List<dynamic> list;
      if (data is Map<String, dynamic> && data.containsKey('recommendations')) {
        list = data['recommendations'] as List<dynamic>;
      } else if (data is List<dynamic>) {
        list = data;
      } else {
        return [];
      }
      return list
          .map((e) => Recommendation.fromJson(e as Map<String, dynamic>))
          .toList();
    } on DioException {
      return [];
    }
  }

  @override
  Future<Recommendation> updateRecommendationStatus(
      String recommendationId, RecommendationStatus status) async {
    final statusStr = switch (status) {
      RecommendationStatus.suggested => 'suggested',
      RecommendationStatus.accepted => 'accepted',
      RecommendationStatus.inProgress => 'in_progress',
      RecommendationStatus.completed => 'completed',
      RecommendationStatus.skipped => 'skipped',
    };

    final response = await _dio.put(
      '/chat/$_userId/recommendations/$recommendationId',
      data: {'status': statusStr},
    );
    return Recommendation.fromJson(response.data as Map<String, dynamic>);
  }

  @override
  Future<void> saveRecommendationToPlan(String recommendationId) async {
    await _dio.post(
      '/chat/$_userId/recommendations/$recommendationId/save-to-plan',
    );
  }

  @override
  Future<AIContextSummary> getMessageExplanation(String messageId) async {
    final response = await _dio.get(
      '/chat/$_userId/messages/$messageId/explanation',
    );
    return AIContextSummary.fromJson(response.data as Map<String, dynamic>);
  }
}
