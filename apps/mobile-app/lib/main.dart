import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:firebase_core/firebase_core.dart';
import 'package:firebase_auth/firebase_auth.dart';

import 'app.dart';
import 'core/config/environment.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();

  // Set preferred orientations
  await SystemChrome.setPreferredOrientations([
    DeviceOrientation.portraitUp,
    DeviceOrientation.portraitDown,
  ]);

  // Set system UI overlay style
  SystemChrome.setSystemUIOverlayStyle(
    const SystemUiOverlayStyle(
      statusBarColor: Colors.transparent,
      statusBarIconBrightness: Brightness.dark,
      statusBarBrightness: Brightness.light,
    ),
  );

  // Initialize Firebase with explicit options (no google-services.json needed)
  await Firebase.initializeApp(
    options: const FirebaseOptions(
      apiKey: 'AIzaSyDemo_local_dev_key_not_for_production',
      appId: '1:000000000000:android:0000000000000000',
      messagingSenderId: '000000000000',
      projectId: 'demo-fitness-coach',
    ),
  );

  // Initialize environment configuration
  await Environment.initialize();

  // Connect to Firebase Auth Emulator in development
  if (Environment.isDevelopment) {
    try {
      // Android emulator uses 10.0.2.2 to reach host localhost
      final host = defaultTargetPlatform == TargetPlatform.android
          ? '10.0.2.2'
          : 'localhost';
      await FirebaseAuth.instance.useAuthEmulator(host, 9099);
      debugPrint('Connected to Firebase Auth Emulator at $host:9099');
    } catch (e) {
      debugPrint('Failed to connect to Auth Emulator: $e');
    }
  }

  // Run the app with Riverpod provider scope
  runApp(
    const ProviderScope(
      child: AIFitnessCoachApp(),
    ),
  );
}
