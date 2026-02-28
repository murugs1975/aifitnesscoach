import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:permission_handler/permission_handler.dart';
import 'package:ai_fitness_coach/shared/utils/permission_utils.dart';
import '../controllers/voice_input_controller.dart';

class VoiceInputButton extends ConsumerWidget {
  final Function(String) onResult;

  const VoiceInputButton({
    super.key,
    required this.onResult,
  });

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final voiceState = ref.watch(voiceInputControllerProvider);
    final controller = ref.read(voiceInputControllerProvider.notifier);

    // Listen for transcription results
    ref.listen<VoiceInputState>(
      voiceInputControllerProvider,
      (previous, next) {
        if (next.transcription != null && next.transcription!.isNotEmpty) {
          onResult(next.transcription!);
        }
        if (next.error != null) {
          ScaffoldMessenger.of(context).showSnackBar(
            SnackBar(content: Text(next.error!)),
          );
        }
      },
    );

    return AnimatedContainer(
      duration: const Duration(milliseconds: 300),
      child: IconButton(
        icon: Icon(
          voiceState.isListening ? Icons.mic_off : Icons.mic,
        ),
        color: voiceState.isListening ? Colors.red : null,
        onPressed: () async {
          if (voiceState.isListening) {
            controller.stopListening();
          } else {
            final granted = await requestMicrophonePermission();
            if (!granted) {
              if (!context.mounted) return;
              final permanentlyDenied =
                  await isMicrophonePermissionPermanentlyDenied();
              if (permanentlyDenied) {
                if (!context.mounted) return;
                showDialog(
                  context: context,
                  builder: (ctx) => AlertDialog(
                    title: const Text('Microphone Permission'),
                    content: const Text(
                      'Microphone access is required for voice input. '
                      'Please enable it in your device settings.',
                    ),
                    actions: [
                      TextButton(
                        onPressed: () => Navigator.pop(ctx),
                        child: const Text('Cancel'),
                      ),
                      TextButton(
                        onPressed: () {
                          Navigator.pop(ctx);
                          openAppSettings();
                        },
                        child: const Text('Open Settings'),
                      ),
                    ],
                  ),
                );
              }
              return;
            }
            controller.startListening();
          }
        },
      ),
    );
  }
}
