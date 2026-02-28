import 'user_profile.dart';

class AuthState {
  final UserProfile? user;
  final bool isLoading;
  final String? error;
  final bool isAuthenticated;

  const AuthState({
    this.user,
    this.isLoading = false,
    this.error,
    this.isAuthenticated = false,
  });

  const AuthState.initial()
      : user = null,
        isLoading = false,
        error = null,
        isAuthenticated = false;

  const AuthState.loading()
      : user = null,
        isLoading = true,
        error = null,
        isAuthenticated = false;

  AuthState.authenticated(this.user)
      : isLoading = false,
        error = null,
        isAuthenticated = true;

  AuthState.error(this.error)
      : user = null,
        isLoading = false,
        isAuthenticated = false;

  AuthState copyWith({
    UserProfile? user,
    bool? isLoading,
    String? error,
    bool? isAuthenticated,
  }) {
    return AuthState(
      user: user ?? this.user,
      isLoading: isLoading ?? this.isLoading,
      error: error ?? this.error,
      isAuthenticated: isAuthenticated ?? this.isAuthenticated,
    );
  }
}
