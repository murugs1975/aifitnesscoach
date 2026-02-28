import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:intl/intl.dart';
import 'package:ai_fitness_coach/shared/widgets/empty_state.dart';
import 'package:ai_fitness_coach/shared/models/chat_message.dart';
import '../controllers/chat_controller.dart';

class ChatHistoryPage extends ConsumerWidget {
  const ChatHistoryPage({super.key});

  Map<String, List<ChatMessage>> _groupMessagesByDate(
      List<ChatMessage> messages) {
    final Map<String, List<ChatMessage>> grouped = {};
    final now = DateTime.now();
    final today = DateTime(now.year, now.month, now.day);
    final yesterday = today.subtract(const Duration(days: 1));

    for (final message in messages) {
      final messageDate = DateTime(
        message.timestamp.year,
        message.timestamp.month,
        message.timestamp.day,
      );

      String dateKey;
      if (messageDate == today) {
        dateKey = 'Today';
      } else if (messageDate == yesterday) {
        dateKey = 'Yesterday';
      } else {
        dateKey = DateFormat('MMM d, yyyy').format(messageDate);
      }

      if (!grouped.containsKey(dateKey)) {
        grouped[dateKey] = [];
      }
      grouped[dateKey]!.add(message);
    }

    return grouped;
  }

  void _showClearConfirmDialog(BuildContext context, WidgetRef ref) {
    showDialog(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Clear Chat History'),
        content: const Text(
          'Are you sure you want to clear all chat history? This action cannot be undone.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).pop(),
            child: const Text('Cancel'),
          ),
          TextButton(
            onPressed: () {
              // TODO: Implement clear history
              Navigator.of(context).pop();
              ScaffoldMessenger.of(context).showSnackBar(
                const SnackBar(
                  content: Text('Chat history cleared'),
                ),
              );
            },
            child: const Text(
              'Clear',
              style: TextStyle(color: Colors.red),
            ),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final state = ref.watch(chatControllerProvider);
    final theme = Theme.of(context);

    if (state.messages.isEmpty) {
      return Scaffold(
        appBar: AppBar(
          title: const Text('Chat History'),
        ),
        body: const Center(
          child: EmptyState(
            icon: Icons.history,
            title: 'No Chat History',
            message: 'Your conversation history will appear here',
          ),
        ),
      );
    }

    final groupedMessages = _groupMessagesByDate(state.messages);
    final sortedDates = groupedMessages.keys.toList();

    return Scaffold(
      appBar: AppBar(
        title: const Text('Chat History'),
        actions: [
          IconButton(
            icon: const Icon(Icons.delete_outline),
            onPressed: () => _showClearConfirmDialog(context, ref),
          ),
        ],
      ),
      body: ListView.builder(
        itemCount: sortedDates.length,
        itemBuilder: (context, index) {
          final dateKey = sortedDates[index];
          final messages = groupedMessages[dateKey]!;

          return Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Padding(
                padding: const EdgeInsets.fromLTRB(16, 16, 16, 8),
                child: Text(
                  dateKey,
                  style: theme.textTheme.titleSmall?.copyWith(
                    color: theme.colorScheme.primary,
                    fontWeight: FontWeight.bold,
                  ),
                ),
              ),
              ...messages.map((message) {
                final firstLine = message.content.split('\n').first;
                final preview = firstLine.length > 60
                    ? '${firstLine.substring(0, 60)}...'
                    : firstLine;

                return ListTile(
                  leading: CircleAvatar(
                    backgroundColor: message.isUser
                        ? const Color(0xFF4F46E5)
                        : const Color(0xFF10B981),
                    child: Icon(
                      message.isUser ? Icons.person : Icons.psychology,
                      color: Colors.white,
                      size: 20,
                    ),
                  ),
                  title: Text(
                    preview,
                    maxLines: 1,
                    overflow: TextOverflow.ellipsis,
                  ),
                  subtitle: Text(
                    DateFormat('h:mm a').format(message.timestamp),
                    style: theme.textTheme.bodySmall,
                  ),
                  trailing: Icon(
                    message.isUser ? Icons.arrow_forward : Icons.reply,
                    size: 16,
                    color: theme.colorScheme.onSurfaceVariant,
                  ),
                  onTap: () {
                    // Navigate back to chat page
                    Navigator.of(context).pop();
                    // TODO: Scroll to specific message
                  },
                );
              }).toList(),
              const Divider(height: 1),
            ],
          );
        },
      ),
    );
  }
}
