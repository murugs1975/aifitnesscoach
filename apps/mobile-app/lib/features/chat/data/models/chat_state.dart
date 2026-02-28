import 'package:ai_fitness_coach/shared/models/chat_message.dart';

class ChatPageState {
  final List<ChatMessage> messages;
  final bool isLoading;
  final bool isAiTyping;
  final String? error;

  const ChatPageState({
    this.messages = const [],
    this.isLoading = false,
    this.isAiTyping = false,
    this.error,
  });

  ChatPageState copyWith({
    List<ChatMessage>? messages,
    bool? isLoading,
    bool? isAiTyping,
    String? error,
  }) {
    return ChatPageState(
      messages: messages ?? this.messages,
      isLoading: isLoading ?? this.isLoading,
      isAiTyping: isAiTyping ?? this.isAiTyping,
      error: error ?? this.error,
    );
  }
}
