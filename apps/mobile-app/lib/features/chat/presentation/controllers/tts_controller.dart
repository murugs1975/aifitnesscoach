import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_tts/flutter_tts.dart';

class TtsState {
  final bool isSpeaking;

  const TtsState({this.isSpeaking = false});

  TtsState copyWith({bool? isSpeaking}) {
    return TtsState(isSpeaking: isSpeaking ?? this.isSpeaking);
  }
}

final ttsControllerProvider =
    StateNotifierProvider<TtsController, TtsState>((ref) {
  return TtsController();
});

class TtsController extends StateNotifier<TtsState> {
  final FlutterTts _tts = FlutterTts();

  TtsController() : super(const TtsState()) {
    _tts.setCompletionHandler(() {
      state = state.copyWith(isSpeaking: false);
    });
    _tts.setCancelHandler(() {
      state = state.copyWith(isSpeaking: false);
    });
  }

  Future<void> speak(String text) async {
    // Truncate very long responses for TTS
    final ttsText =
        text.length > 4500 ? '${text.substring(0, 4500)}...' : text;
    state = state.copyWith(isSpeaking: true);
    await _tts.speak(ttsText);
  }

  Future<void> stop() async {
    await _tts.stop();
    state = state.copyWith(isSpeaking: false);
  }

  @override
  void dispose() {
    _tts.stop();
    super.dispose();
  }
}
