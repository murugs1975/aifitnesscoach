import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:speech_to_text/speech_to_text.dart';

class VoiceInputState {
  final bool isListening;
  final String? transcription;
  final String? error;

  const VoiceInputState({
    this.isListening = false,
    this.transcription,
    this.error,
  });

  VoiceInputState copyWith({
    bool? isListening,
    String? transcription,
    String? error,
  }) {
    return VoiceInputState(
      isListening: isListening ?? this.isListening,
      transcription: transcription,
      error: error,
    );
  }
}

final voiceInputControllerProvider =
    StateNotifierProvider<VoiceInputController, VoiceInputState>((ref) {
  return VoiceInputController();
});

class VoiceInputController extends StateNotifier<VoiceInputState> {
  final SpeechToText _speech = SpeechToText();
  bool _initialized = false;

  VoiceInputController() : super(const VoiceInputState());

  Future<void> startListening() async {
    if (!_initialized) {
      _initialized = await _speech.initialize(
        onError: (error) {
          state = state.copyWith(
            isListening: false,
            error: 'Speech recognition error: ${error.errorMsg}',
          );
        },
      );
    }

    if (!_initialized) {
      state = state.copyWith(
        error: 'Speech recognition is not available on this device',
      );
      return;
    }

    state = state.copyWith(
      isListening: true,
      transcription: null,
      error: null,
    );

    await _speech.listen(
      onResult: (result) {
        if (result.finalResult) {
          state = state.copyWith(
            isListening: false,
            transcription: result.recognizedWords,
          );
        }
      },
      listenFor: const Duration(seconds: 30),
      pauseFor: const Duration(seconds: 3),
      localeId: 'en_US',
    );
  }

  void stopListening() {
    _speech.stop();
    state = state.copyWith(isListening: false);
  }

  @override
  void dispose() {
    _speech.stop();
    super.dispose();
  }
}
