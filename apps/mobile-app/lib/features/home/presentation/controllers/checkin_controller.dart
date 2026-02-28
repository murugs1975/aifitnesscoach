import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../../data/models/mood_log.dart';

class CheckinState {
  final MoodType? todaysMood;
  final bool hasCheckedIn;

  CheckinState({
    this.todaysMood,
    this.hasCheckedIn = false,
  });

  CheckinState copyWith({
    MoodType? todaysMood,
    bool? hasCheckedIn,
  }) {
    return CheckinState(
      todaysMood: todaysMood ?? this.todaysMood,
      hasCheckedIn: hasCheckedIn ?? this.hasCheckedIn,
    );
  }
}

class CheckinController extends StateNotifier<CheckinState> {
  CheckinController() : super(CheckinState());

  void logMood(MoodType mood) {
    state = state.copyWith(
      todaysMood: mood,
      hasCheckedIn: true,
    );
  }
}

final checkinControllerProvider =
    StateNotifierProvider<CheckinController, CheckinState>((ref) {
  return CheckinController();
});
