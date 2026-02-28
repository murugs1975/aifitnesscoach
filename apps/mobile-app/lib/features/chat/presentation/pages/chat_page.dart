import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:ai_fitness_coach/shared/widgets/empty_state.dart';
import 'package:ai_fitness_coach/shared/providers/repository_providers.dart';
import 'package:ai_fitness_coach/shared/models/recommendation.dart';
import '../../data/models/suggestion.dart';
import '../controllers/chat_controller.dart';
import '../../data/models/chat_state.dart';
import '../widgets/chat_message_bubble.dart';
import '../widgets/chat_input_bar.dart';
import '../widgets/quick_suggestion_chip.dart';
import '../widgets/typing_indicator.dart';

class ChatPage extends ConsumerStatefulWidget {
  const ChatPage({super.key});

  @override
  ConsumerState<ChatPage> createState() => _ChatPageState();
}

class _ChatPageState extends ConsumerState<ChatPage> {
  final ScrollController _scrollController = ScrollController();
  final List<Suggestion> _suggestions = Suggestion.defaults();

  @override
  void dispose() {
    _scrollController.dispose();
    super.dispose();
  }

  void _scrollToBottom() {
    if (_scrollController.hasClients) {
      Future.delayed(const Duration(milliseconds: 100), () {
        _scrollController.animateTo(
          0,
          duration: const Duration(milliseconds: 300),
          curve: Curves.easeOut,
        );
      });
    }
  }

  void _sendMessage(String content, {String contentType = 'text'}) {
    ref.read(chatControllerProvider.notifier).sendMessage(content, contentType: contentType);
    _scrollToBottom();
  }

  Future<void> _saveRecommendation(String recommendationId) async {
    try {
      final repo = ref.read(chatRepositoryProvider);
      await repo.saveRecommendationToPlan(recommendationId);
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Saved to plan')),
        );
      }
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Failed to save: $e')),
        );
      }
    }
  }

  Future<void> _skipRecommendation(String recommendationId) async {
    try {
      final repo = ref.read(chatRepositoryProvider);
      await repo.updateRecommendationStatus(
        recommendationId,
        RecommendationStatus.skipped,
      );
    } catch (_) {}
  }

  @override
  Widget build(BuildContext context) {
    final state = ref.watch(chatControllerProvider);
    final theme = Theme.of(context);

    // Scroll to bottom when new messages arrive
    ref.listen<ChatPageState>(
      chatControllerProvider,
      (previous, next) {
        if (previous?.messages.length != next.messages.length) {
          _scrollToBottom();
        }
      },
    );

    return Scaffold(
      appBar: AppBar(
        title: const Text('AI Coach'),
        leading: Padding(
          padding: const EdgeInsets.all(8.0),
          child: CircleAvatar(
            backgroundColor: const Color(0xFF4F46E5),
            child: Icon(
              Icons.psychology,
              color: Colors.white,
              size: 20,
            ),
          ),
        ),
        actions: [
          IconButton(
            icon: const Icon(Icons.history),
            onPressed: () {
              context.pushNamed('chat-history');
            },
          ),
        ],
      ),
      body: Column(
        children: [
          Expanded(
            child: state.messages.isEmpty
                ? Center(
                    child: EmptyState(
                      icon: Icons.chat,
                      title: 'Start a Conversation',
                      message:
                          'Ask your AI coach anything about fitness, nutrition, or wellness',
                    ),
                  )
                : ListView.builder(
                    controller: _scrollController,
                    reverse: true,
                    padding: const EdgeInsets.symmetric(
                      horizontal: 16,
                      vertical: 8,
                    ),
                    itemCount: state.messages.length,
                    itemBuilder: (context, index) {
                      final reversedIndex =
                          state.messages.length - 1 - index;
                      final message = state.messages[reversedIndex];
                      return ChatMessageBubble(
                        message,
                        onSaveRecommendation: _saveRecommendation,
                        onSkipRecommendation: _skipRecommendation,
                      );
                    },
                  ),
          ),
          if (state.isAiTyping)
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 16),
              child: const TypingIndicator(),
            ),
          if (state.messages.isEmpty)
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
              child: SingleChildScrollView(
                scrollDirection: Axis.horizontal,
                child: Row(
                  children: _suggestions.map((suggestion) {
                    return Padding(
                      padding: const EdgeInsets.only(right: 8),
                      child: QuickSuggestionChip(
                        text: suggestion.text,
                        onTap: () => _sendMessage(suggestion.text),
                      ),
                    );
                  }).toList(),
                ),
              ),
            ),
          ChatInputBar(
            onSend: _sendMessage,
            isLoading: state.isAiTyping,
          ),
        ],
      ),
    );
  }
}
