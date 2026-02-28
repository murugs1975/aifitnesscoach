import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:uuid/uuid.dart';
import 'package:ai_fitness_coach/shared/providers/repository_providers.dart';
import 'package:ai_fitness_coach/shared/models/chat_message.dart';
import '../../data/models/chat_state.dart';

final chatControllerProvider =
    StateNotifierProvider<ChatController, ChatPageState>((ref) {
  return ChatController(ref);
});

class ChatController extends StateNotifier<ChatPageState> {
  final Ref _ref;
  final _uuid = const Uuid();

  ChatController(this._ref) : super(const ChatPageState()) {
    loadHistory();
    _subscribeToMessages();
  }

  void _subscribeToMessages() {
    final repo = _ref.read(chatRepositoryProvider);
    repo.messageStream.listen((message) {
      state = state.copyWith(
        messages: [...state.messages, message],
      );
    });
  }

  Future<void> loadHistory() async {
    state = state.copyWith(isLoading: true, error: null);
    try {
      final repo = _ref.read(chatRepositoryProvider);
      final messages = await repo.getHistory();
      state = state.copyWith(
        messages: messages,
        isLoading: false,
      );
    } catch (e) {
      state = state.copyWith(
        isLoading: false,
        error: e.toString(),
      );
    }
  }

  Future<void> sendMessage(String content, {String contentType = 'text'}) async {
    if (content.trim().isEmpty) return;

    // Create user message
    final userMessage = ChatMessage(
      id: _uuid.v4(),
      content: content.trim(),
      isUser: true,
      timestamp: DateTime.now(),
      status: MessageStatus.sending,
      contentType: contentType,
    );

    // Add user message to list
    state = state.copyWith(
      messages: [...state.messages, userMessage],
      isAiTyping: true,
      error: null,
    );

    try {
      final repo = _ref.read(chatRepositoryProvider);
      final aiResponse =
          await repo.sendMessage(content.trim(), contentType: contentType);

      // Update user message status to sent
      final updatedMessages = state.messages.map((msg) {
        if (msg.id == userMessage.id) {
          return msg.copyWith(status: MessageStatus.sent);
        }
        return msg;
      }).toList();

      // Add AI response
      state = state.copyWith(
        messages: [...updatedMessages, aiResponse],
        isAiTyping: false,
      );
    } catch (e) {
      state = state.copyWith(
        isAiTyping: false,
        error: e.toString(),
      );

      // Update user message status to error
      final updatedMessages = state.messages.map((msg) {
        if (msg.id == userMessage.id) {
          return msg.copyWith(status: MessageStatus.error);
        }
        return msg;
      }).toList();

      state = state.copyWith(messages: updatedMessages);
    }
  }
}
