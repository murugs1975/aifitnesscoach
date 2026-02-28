import 'package:firebase_auth/firebase_auth.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../models/auth_state.dart';
import '../models/user_profile.dart';
import 'repository_providers.dart';

String _friendlyFirebaseError(dynamic e) {
  if (e is FirebaseAuthException) {
    switch (e.code) {
      case 'email-already-in-use':
        return 'An account with this email already exists.';
      case 'weak-password':
        return 'Password is too weak. Use at least 6 characters.';
      case 'user-not-found':
      case 'wrong-password':
      case 'invalid-credential':
        return 'Invalid email or password.';
      case 'too-many-requests':
        return 'Too many attempts. Please try again later.';
      case 'user-disabled':
        return 'Your account has been disabled. Please contact support.';
      default:
        return e.message ?? 'Authentication failed. Please try again.';
    }
  }
  final msg = e.toString();
  if (msg.contains('email-already-in-use')) {
    return 'An account with this email already exists.';
  }
  if (msg.contains('wrong-password') || msg.contains('invalid-credential') || msg.contains('user-not-found')) {
    return 'Invalid email or password.';
  }
  if (msg.contains('user-disabled')) {
    return 'Your account has been disabled. Please contact support.';
  }
  return 'An error occurred. Please try again.';
}

final authStateProvider =
    StateNotifierProvider<AuthNotifier, AuthState>((ref) {
  return AuthNotifier(ref);
});

class AuthNotifier extends StateNotifier<AuthState> {
  final Ref _ref;

  AuthNotifier(this._ref) : super(const AuthState.initial()) {
    _checkCurrentUser();
  }

  Future<void> _checkCurrentUser() async {
    try {
      final repo = _ref.read(authRepositoryProvider);
      final user = await repo.getCurrentUser();
      if (user != null) {
        state = AuthState.authenticated(user);
      }
    } catch (_) {
      // Not logged in
    }
  }

  Future<void> signInWithEmail(String email, String password) async {
    state = const AuthState.loading();
    try {
      final repo = _ref.read(authRepositoryProvider);
      final user = await repo.signInWithEmail(email, password);
      if (user != null) {
        state = AuthState.authenticated(user);
      } else {
        state = AuthState.error('Invalid email or password.');
      }
    } catch (e) {
      state = AuthState.error(_friendlyFirebaseError(e));
    }
  }

  Future<bool> signUpWithEmail(
      String email, String password, String displayName,
      {String? deviceType, String? deviceId}) async {
    state = const AuthState.loading();
    try {
      final repo = _ref.read(authRepositoryProvider);
      final user = await repo.signUpWithEmail(
          email, password, displayName,
          deviceType: deviceType, deviceId: deviceId);
      if (user != null) {
        state = AuthState.authenticated(user);
      } else {
        // Registration succeeded but user was signed out (pending approval).
        // Return to initial state so the UI can show a success message.
        state = const AuthState.initial();
      }
      return true;
    } catch (e) {
      state = AuthState.error(_friendlyFirebaseError(e));
      return false;
    }
  }

  Future<void> signInWithGoogle() async {
    state = const AuthState.loading();
    try {
      final repo = _ref.read(authRepositoryProvider);
      final user = await repo.signInWithGoogle();
      if (user != null) {
        state = AuthState.authenticated(user);
      }
    } catch (e) {
      state = AuthState.error(e.toString());
    }
  }

  Future<void> signInWithApple() async {
    state = const AuthState.loading();
    try {
      final repo = _ref.read(authRepositoryProvider);
      final user = await repo.signInWithApple();
      if (user != null) {
        state = AuthState.authenticated(user);
      }
    } catch (e) {
      state = AuthState.error(e.toString());
    }
  }

  Future<void> signOut() async {
    try {
      final repo = _ref.read(authRepositoryProvider);
      await repo.signOut();
      state = const AuthState.initial();
    } catch (e) {
      state = AuthState.error(e.toString());
    }
  }

  Future<void> resetPassword(String email) async {
    try {
      final repo = _ref.read(authRepositoryProvider);
      await repo.resetPassword(email);
    } catch (e) {
      state = AuthState.error(e.toString());
    }
  }

  void updateUser(UserProfile user) {
    state = AuthState.authenticated(user);
  }
}
