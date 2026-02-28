import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:intl/intl.dart';
import 'package:ai_fitness_coach/shared/models/chat_message.dart';
import '../controllers/tts_controller.dart';
import 'explanation_bottom_sheet.dart';
import 'recommendation_card.dart';

class ChatMessageBubble extends ConsumerWidget {
  final ChatMessage message;
  final Function(String recommendationId)? onSaveRecommendation;
  final Function(String recommendationId)? onSkipRecommendation;

  const ChatMessageBubble(
    this.message, {
    super.key,
    this.onSaveRecommendation,
    this.onSkipRecommendation,
  });

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final theme = Theme.of(context);
    final isUser = message.isUser;
    final primaryColor = const Color(0xFF4F46E5);
    final ttsState = ref.watch(ttsControllerProvider);

    return Align(
      alignment: isUser ? Alignment.centerRight : Alignment.centerLeft,
      child: Container(
        margin: const EdgeInsets.only(bottom: 8),
        constraints: BoxConstraints(
          maxWidth: MediaQuery.of(context).size.width * 0.8,
        ),
        child: Column(
          crossAxisAlignment:
              isUser ? CrossAxisAlignment.end : CrossAxisAlignment.start,
          children: [
            Container(
              decoration: BoxDecoration(
                color: isUser
                    ? primaryColor
                    : theme.colorScheme.surfaceContainerHighest,
                borderRadius: BorderRadius.only(
                  topLeft: const Radius.circular(16),
                  topRight: const Radius.circular(16),
                  bottomLeft: isUser
                      ? const Radius.circular(16)
                      : const Radius.circular(4),
                  bottomRight: isUser
                      ? const Radius.circular(4)
                      : const Radius.circular(16),
                ),
              ),
              padding:
                  const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Flexible(
                        child: Text(
                          message.content,
                          style: theme.textTheme.bodyMedium?.copyWith(
                            color: isUser ? Colors.white : null,
                          ),
                        ),
                      ),
                      if (message.status == MessageStatus.sending) ...[
                        const SizedBox(width: 8),
                        SizedBox(
                          width: 12,
                          height: 12,
                          child: CircularProgressIndicator(
                            strokeWidth: 2,
                            color: isUser ? Colors.white70 : primaryColor,
                          ),
                        ),
                      ],
                    ],
                  ),
                  const SizedBox(height: 4),
                  Row(
                    mainAxisSize: MainAxisSize.min,
                    children: [
                      Text(
                        DateFormat('h:mm a').format(message.timestamp),
                        style: theme.textTheme.bodySmall?.copyWith(
                          color: isUser
                              ? Colors.white70
                              : theme.colorScheme.onSurfaceVariant,
                          fontSize: 11,
                        ),
                      ),
                      // TTS button for AI messages
                      if (!isUser) ...[
                        const SizedBox(width: 8),
                        InkWell(
                          onTap: () {
                            final tts =
                                ref.read(ttsControllerProvider.notifier);
                            if (ttsState.isSpeaking) {
                              tts.stop();
                            } else {
                              tts.speak(message.content);
                            }
                          },
                          child: Icon(
                            ttsState.isSpeaking
                                ? Icons.stop_circle_outlined
                                : Icons.volume_up_outlined,
                            size: 16,
                            color: theme.colorScheme.onSurfaceVariant,
                          ),
                        ),
                      ],
                      // Explainability icon for AI messages with context
                      if (!isUser && message.aiContext != null) ...[
                        const SizedBox(width: 8),
                        InkWell(
                          onTap: () => showExplanationBottomSheet(
                              context, message.aiContext!),
                          child: Icon(
                            Icons.info_outline,
                            size: 16,
                            color: theme.colorScheme.primary,
                          ),
                        ),
                      ],
                    ],
                  ),
                ],
              ),
            ),
            // Recommendation cards below AI messages
            if (!isUser &&
                message.recommendations != null &&
                message.recommendations!.isNotEmpty)
              ...message.recommendations!.map(
                (rec) => RecommendationCard(
                  recommendation: rec,
                  onSaveToPlan: onSaveRecommendation != null
                      ? () => onSaveRecommendation!(rec.id)
                      : null,
                  onSkip: onSkipRecommendation != null
                      ? () => onSkipRecommendation!(rec.id)
                      : null,
                ),
              ),
          ],
        ),
      ),
    );
  }
}
