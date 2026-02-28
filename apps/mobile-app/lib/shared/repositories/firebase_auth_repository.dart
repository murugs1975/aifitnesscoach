import 'dart:async';
import 'package:firebase_auth/firebase_auth.dart';
import 'package:dio/dio.dart';

import '../../core/config/environment.dart';
import '../models/user_profile.dart';
import 'auth_repository.dart';

/// Firebase Auth implementation of [AuthRepository].
///
/// After registration, the user is signed out so they remain in "pending"
/// state until an admin approves their account.
class FirebaseAuthRepository implements AuthRepository {
  final FirebaseAuth _auth = FirebaseAuth.instance;
  final Dio _dio = Dio(BaseOptions(
    baseUrl: Environment.serviceUrl('user'),
    connectTimeout: const Duration(seconds: 10),
    receiveTimeout: const Duration(seconds: 10),
    headers: {
      'Content-Type': 'application/json',
      'Accept': 'application/json',
    },
  ));

  @override
  Future<UserProfile?> signInWithEmail(String email, String password) async {
    final credential = await _auth.signInWithEmailAndPassword(
      email: email,
      password: password,
    );
    return _buildProfile(credential.user);
  }

  @override
  Future<UserProfile?> signUpWithEmail(
    String email,
    String password,
    String displayName, {
    String? deviceType,
    String? deviceId,
  }) async {
    // 1. Create Firebase account
    final credential = await _auth.createUserWithEmailAndPassword(
      email: email,
      password: password,
    );

    // 2. Set display name
    await credential.user?.updateDisplayName(displayName);

    // 3. Create backend user profile (status=pending, role=user)
    try {
      final token = await credential.user?.getIdToken();
      final body = <String, dynamic>{'display_name': displayName};
      if (deviceType != null) {
        body['device_type'] = deviceType;
      }
      if (deviceId != null && deviceId.trim().isNotEmpty) {
        body['device_id'] = deviceId.trim();
      }
      await _dio.post(
        '/users',
        data: body,
        options: Options(headers: {'Authorization': 'Bearer $token'}),
      );
    } catch (e) {
      // Backend rejected — clean up Firebase account
      await credential.user?.delete();
      rethrow;
    }

    // 4. Sign out so they can't bypass the approval flow
    await _auth.signOut();

    // Return null to signal "registration submitted, not logged in"
    return null;
  }

  @override
  Future<UserProfile?> signInWithGoogle() async {
    // Google Sign-In requires google_sign_in package.
    // Placeholder — will be implemented when Google Sign-In is configured.
    throw UnimplementedError('Google Sign-In not yet configured');
  }

  @override
  Future<UserProfile?> signInWithApple() async {
    // Apple Sign-In requires sign_in_with_apple package.
    // Placeholder — will be implemented when Apple Sign-In is configured.
    throw UnimplementedError('Apple Sign-In not yet configured');
  }

  @override
  Future<void> signOut() async {
    await _auth.signOut();
  }

  @override
  Future<void> resetPassword(String email) async {
    await _auth.sendPasswordResetEmail(email: email);
  }

  @override
  Future<UserProfile?> getCurrentUser() async {
    return _buildProfile(_auth.currentUser);
  }

  @override
  Stream<UserProfile?> get authStateChanges {
    return _auth.authStateChanges().asyncMap((user) => _buildProfile(user));
  }

  /// Build a [UserProfile] from a Firebase user, fetching registration
  /// status from the backend API.
  Future<UserProfile?> _buildProfile(User? user) async {
    if (user == null) return null;

    final now = DateTime.now();
    String? registrationStatus;

    try {
      final token = await user.getIdToken();
      final response = await _dio.get(
        '/users/${user.uid}',
        options: Options(headers: {'Authorization': 'Bearer $token'}),
      );
      if (response.statusCode == 200 && response.data != null) {
        registrationStatus = response.data['registrationStatus'] as String?;
      }
    } catch (_) {
      // No backend profile yet (e.g. admin users created directly in Firebase)
    }

    return UserProfile(
      id: user.uid,
      email: user.email ?? '',
      displayName: user.displayName,
      photoUrl: user.photoURL,
      createdAt: user.metadata.creationTime ?? now,
      updatedAt: now,
      registrationStatus: registrationStatus,
    );
  }
}
