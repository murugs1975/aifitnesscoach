import '../models/chat_message.dart';
import '../models/recommendation.dart';
import '../models/ai_context.dart';

abstract class ChatRepository {
  Future<ChatMessage> sendMessage(String content, {String contentType = 'text'});
  Future<List<ChatMessage>> getHistory({int limit = 50, String? before});
  Stream<ChatMessage> get messageStream;

  /// Fetch recommendations for the current conversation.
  Future<List<Recommendation>> getRecommendations();

  /// Update a recommendation's status (e.g. accepted, skipped).
  Future<Recommendation> updateRecommendationStatus(
      String recommendationId, RecommendationStatus status);

  /// Save a recommendation to the user's plan.
  Future<void> saveRecommendationToPlan(String recommendationId);

  /// Fetch the AI explanation for a specific message.
  Future<AIContextSummary> getMessageExplanation(String messageId);
}
