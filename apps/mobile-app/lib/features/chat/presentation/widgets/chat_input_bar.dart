import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../controllers/voice_input_controller.dart';
import 'voice_input_button.dart';

class ChatInputBar extends ConsumerStatefulWidget {
  final Function(String, {String contentType}) onSend;
  final bool isLoading;

  const ChatInputBar({
    super.key,
    required this.onSend,
    this.isLoading = false,
  });

  @override
  ConsumerState<ChatInputBar> createState() => _ChatInputBarState();
}

class _ChatInputBarState extends ConsumerState<ChatInputBar> {
  final _controller = TextEditingController();
  bool _hasText = false;

  @override
  void initState() {
    super.initState();
    _controller.addListener(_onTextChanged);
  }

  @override
  void dispose() {
    _controller.removeListener(_onTextChanged);
    _controller.dispose();
    super.dispose();
  }

  void _onTextChanged() {
    final hasText = _controller.text.trim().isNotEmpty;
    if (hasText != _hasText) {
      setState(() {
        _hasText = hasText;
      });
    }
  }

  void _handleSend({String contentType = 'text'}) {
    if (_hasText && !widget.isLoading) {
      widget.onSend(_controller.text, contentType: contentType);
      _controller.clear();
    }
  }

  void _handleVoiceResult(String transcription) {
    _controller.text = transcription;
    // Auto-send voice transcription
    widget.onSend(transcription, contentType: 'voice');
    _controller.clear();
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final primaryColor = const Color(0xFF4F46E5);
    final voiceState = ref.watch(voiceInputControllerProvider);

    return Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        // Voice recording indicator
        if (voiceState.isListening)
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
            color: Colors.red.withAlpha(25),
            child: Row(
              children: [
                const Icon(Icons.mic, color: Colors.red, size: 20),
                const SizedBox(width: 8),
                Text(
                  'Listening...',
                  style: theme.textTheme.bodySmall?.copyWith(color: Colors.red),
                ),
                const Spacer(),
                TextButton(
                  onPressed: () {
                    ref
                        .read(voiceInputControllerProvider.notifier)
                        .stopListening();
                  },
                  child: const Text('Cancel'),
                ),
              ],
            ),
          ),
        Container(
          decoration: BoxDecoration(
            color: theme.colorScheme.surface,
            border: Border(
              top: BorderSide(
                color: theme.dividerColor,
                width: 1,
              ),
            ),
          ),
          padding: const EdgeInsets.all(8),
          child: Row(
            children: [
              VoiceInputButton(onResult: _handleVoiceResult),
              Expanded(
                child: TextField(
                  controller: _controller,
                  decoration: InputDecoration(
                    hintText: 'Ask your AI coach...',
                    border: OutlineInputBorder(
                      borderRadius: BorderRadius.circular(24),
                      borderSide: BorderSide.none,
                    ),
                    filled: true,
                    fillColor: theme.colorScheme.surfaceContainerHighest,
                    contentPadding: const EdgeInsets.symmetric(
                      horizontal: 16,
                      vertical: 12,
                    ),
                  ),
                  maxLines: null,
                  textInputAction: TextInputAction.send,
                  onSubmitted: (_) => _handleSend(),
                ),
              ),
              IconButton(
                icon: const Icon(Icons.send),
                color: (_hasText && !widget.isLoading) ? primaryColor : null,
                onPressed:
                    (_hasText && !widget.isLoading) ? _handleSend : null,
              ),
            ],
          ),
        ),
      ],
    );
  }
}
