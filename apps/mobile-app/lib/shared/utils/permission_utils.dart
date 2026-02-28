import 'package:permission_handler/permission_handler.dart';

/// Requests microphone permission and returns true if granted.
Future<bool> requestMicrophonePermission() async {
  final status = await Permission.microphone.request();
  return status.isGranted;
}

/// Returns true if microphone permission is permanently denied.
Future<bool> isMicrophonePermissionPermanentlyDenied() async {
  return await Permission.microphone.isPermanentlyDenied;
}
