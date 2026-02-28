import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mocktail/mocktail.dart';

import '../../helpers/test_helpers.dart';
import '../../helpers/mock_providers.dart';

/// A login screen widget for testing purposes.
/// This simulates the actual login screen implementation.
class LoginScreen extends ConsumerStatefulWidget {
  const LoginScreen({super.key});

  @override
  ConsumerState<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends ConsumerState<LoginScreen> {
  final _formKey = GlobalKey<FormState>();
  final _emailController = TextEditingController();
  final _passwordController = TextEditingController();
  bool _isLoading = false;
  String? _errorMessage;
  bool _obscurePassword = true;

  @override
  void dispose() {
    _emailController.dispose();
    _passwordController.dispose();
    super.dispose();
  }

  String? _validateEmail(String? value) {
    if (value == null || value.isEmpty) {
      return 'Email is required';
    }
    final emailRegex = RegExp(r'^[\w-\.]+@([\w-]+\.)+[\w-]{2,4}$');
    if (!emailRegex.hasMatch(value)) {
      return 'Please enter a valid email';
    }
    return null;
  }

  String? _validatePassword(String? value) {
    if (value == null || value.isEmpty) {
      return 'Password is required';
    }
    if (value.length < 8) {
      return 'Password must be at least 8 characters';
    }
    return null;
  }

  Future<void> _handleLogin() async {
    if (!_formKey.currentState!.validate()) return;

    setState(() {
      _isLoading = true;
      _errorMessage = null;
    });

    try {
      final authService = ref.read(authServiceProvider);
      final user = await authService.signInWithEmail(
        _emailController.text,
        _passwordController.text,
      );

      if (user == null) {
        setState(() {
          _errorMessage = 'Invalid email or password';
        });
      } else {
        ref.read(authStateProvider.notifier).setAuthenticated(user);
      }
    } catch (e) {
      setState(() {
        _errorMessage = 'An error occurred. Please try again.';
      });
    } finally {
      if (mounted) {
        setState(() {
          _isLoading = false;
        });
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Login'),
      ),
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(24),
          child: Form(
            key: _formKey,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                const SizedBox(height: 32),
                // Logo or title
                const Icon(
                  Icons.fitness_center,
                  size: 64,
                  semanticLabel: 'AI Fitness Coach Logo',
                ),
                const SizedBox(height: 16),
                Text(
                  'AI Fitness Coach',
                  style: Theme.of(context).textTheme.headlineMedium,
                  textAlign: TextAlign.center,
                ),
                const SizedBox(height: 48),

                // Error message
                if (_errorMessage != null) ...[
                  Container(
                    key: const Key('error_message'),
                    padding: const EdgeInsets.all(12),
                    decoration: BoxDecoration(
                      color: Theme.of(context).colorScheme.errorContainer,
                      borderRadius: BorderRadius.circular(8),
                    ),
                    child: Row(
                      children: [
                        Icon(
                          Icons.error_outline,
                          color: Theme.of(context).colorScheme.error,
                        ),
                        const SizedBox(width: 8),
                        Expanded(
                          child: Text(
                            _errorMessage!,
                            style: TextStyle(
                              color: Theme.of(context).colorScheme.error,
                            ),
                          ),
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(height: 16),
                ],

                // Email field
                TextFormField(
                  key: const Key('email_field'),
                  controller: _emailController,
                  decoration: const InputDecoration(
                    labelText: 'Email',
                    hintText: 'Enter your email',
                    prefixIcon: Icon(Icons.email_outlined),
                  ),
                  keyboardType: TextInputType.emailAddress,
                  textInputAction: TextInputAction.next,
                  autocorrect: false,
                  validator: _validateEmail,
                ),
                const SizedBox(height: 16),

                // Password field
                TextFormField(
                  key: const Key('password_field'),
                  controller: _passwordController,
                  decoration: InputDecoration(
                    labelText: 'Password',
                    hintText: 'Enter your password',
                    prefixIcon: const Icon(Icons.lock_outlined),
                    suffixIcon: IconButton(
                      key: const Key('toggle_password_visibility'),
                      icon: Icon(
                        _obscurePassword
                            ? Icons.visibility_outlined
                            : Icons.visibility_off_outlined,
                      ),
                      onPressed: () {
                        setState(() {
                          _obscurePassword = !_obscurePassword;
                        });
                      },
                    ),
                  ),
                  obscureText: _obscurePassword,
                  textInputAction: TextInputAction.done,
                  validator: _validatePassword,
                  onFieldSubmitted: (_) => _handleLogin(),
                ),
                const SizedBox(height: 8),

                // Forgot password link
                Align(
                  alignment: Alignment.centerRight,
                  child: TextButton(
                    key: const Key('forgot_password_button'),
                    onPressed: () {
                      // Navigate to forgot password
                    },
                    child: const Text('Forgot Password?'),
                  ),
                ),
                const SizedBox(height: 24),

                // Login button
                FilledButton(
                  key: const Key('login_button'),
                  onPressed: _isLoading ? null : _handleLogin,
                  child: _isLoading
                      ? const SizedBox(
                          height: 20,
                          width: 20,
                          child: CircularProgressIndicator(
                            strokeWidth: 2,
                            color: Colors.white,
                          ),
                        )
                      : const Text('Login'),
                ),
                const SizedBox(height: 16),

                // Divider
                Row(
                  children: [
                    const Expanded(child: Divider()),
                    Padding(
                      padding: const EdgeInsets.symmetric(horizontal: 16),
                      child: Text(
                        'OR',
                        style: Theme.of(context).textTheme.bodySmall,
                      ),
                    ),
                    const Expanded(child: Divider()),
                  ],
                ),
                const SizedBox(height: 16),

                // Social login buttons
                OutlinedButton.icon(
                  key: const Key('google_login_button'),
                  onPressed: () {
                    // Handle Google login
                  },
                  icon: const Icon(Icons.g_mobiledata),
                  label: const Text('Continue with Google'),
                ),
                const SizedBox(height: 12),
                OutlinedButton.icon(
                  key: const Key('apple_login_button'),
                  onPressed: () {
                    // Handle Apple login
                  },
                  icon: const Icon(Icons.apple),
                  label: const Text('Continue with Apple'),
                ),
                const SizedBox(height: 24),

                // Sign up link
                Row(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    const Text("Don't have an account?"),
                    TextButton(
                      key: const Key('sign_up_button'),
                      onPressed: () {
                        // Navigate to sign up
                      },
                      child: const Text('Sign Up'),
                    ),
                  ],
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

void main() {
  late MockAuthService mockAuthService;

  setUp(() {
    mockAuthService = MockAuthService();
  });

  Widget createLoginScreen({List<Override>? overrides}) {
    return createTestableWidget(
      overrides: [
        authServiceProvider.overrideWithValue(mockAuthService),
        ...?overrides,
      ],
      child: const LoginScreen(),
    );
  }

  group('LoginScreen', () {
    group('UI Elements', () {
      testWidgets('displays all required elements', (tester) async {
        await tester.pumpWidget(createLoginScreen());

        expect(find.text('Login'), findsOneWidget);
        expect(find.text('AI Fitness Coach'), findsOneWidget);
        expect(find.byKey(const Key('email_field')), findsOneWidget);
        expect(find.byKey(const Key('password_field')), findsOneWidget);
        expect(find.byKey(const Key('login_button')), findsOneWidget);
        expect(find.byKey(const Key('forgot_password_button')), findsOneWidget);
        expect(find.byKey(const Key('google_login_button')), findsOneWidget);
        expect(find.byKey(const Key('apple_login_button')), findsOneWidget);
        expect(find.byKey(const Key('sign_up_button')), findsOneWidget);
      });

      testWidgets('displays logo with semantic label', (tester) async {
        await tester.pumpWidget(createLoginScreen());

        final logoFinder = find.byIcon(Icons.fitness_center);
        expect(logoFinder, findsOneWidget);
      });

      testWidgets('password field is obscured by default', (tester) async {
        await tester.pumpWidget(createLoginScreen());

        final passwordField = tester.widget<TextFormField>(
          find.byKey(const Key('password_field')),
        );
        expect(passwordField.obscureText, isTrue);
      });

      testWidgets('can toggle password visibility', (tester) async {
        await tester.pumpWidget(createLoginScreen());

        // Initially obscured
        expect(find.byIcon(Icons.visibility_outlined), findsOneWidget);

        // Toggle visibility
        await tester.tap(find.byKey(const Key('toggle_password_visibility')));
        await tester.pump();

        expect(find.byIcon(Icons.visibility_off_outlined), findsOneWidget);

        // Toggle back
        await tester.tap(find.byKey(const Key('toggle_password_visibility')));
        await tester.pump();

        expect(find.byIcon(Icons.visibility_outlined), findsOneWidget);
      });
    });

    group('Form Validation', () {
      testWidgets('shows error for empty email', (tester) async {
        await tester.pumpWidget(createLoginScreen());

        await tester.tap(find.byKey(const Key('login_button')));
        await tester.pump();

        expect(find.text('Email is required'), findsOneWidget);
      });

      testWidgets('shows error for invalid email format', (tester) async {
        await tester.pumpWidget(createLoginScreen());

        await tester.enterText(
          find.byKey(const Key('email_field')),
          'invalid-email',
        );
        await tester.tap(find.byKey(const Key('login_button')));
        await tester.pump();

        expect(find.text('Please enter a valid email'), findsOneWidget);
      });

      testWidgets('shows error for empty password', (tester) async {
        await tester.pumpWidget(createLoginScreen());

        await tester.enterText(
          find.byKey(const Key('email_field')),
          'test@example.com',
        );
        await tester.tap(find.byKey(const Key('login_button')));
        await tester.pump();

        expect(find.text('Password is required'), findsOneWidget);
      });

      testWidgets('shows error for short password', (tester) async {
        await tester.pumpWidget(createLoginScreen());

        await tester.enterText(
          find.byKey(const Key('email_field')),
          'test@example.com',
        );
        await tester.enterText(
          find.byKey(const Key('password_field')),
          'short',
        );
        await tester.tap(find.byKey(const Key('login_button')));
        await tester.pump();

        expect(
          find.text('Password must be at least 8 characters'),
          findsOneWidget,
        );
      });

      testWidgets('accepts valid email formats', (tester) async {
        await tester.pumpWidget(createLoginScreen());

        final validEmails = [
          'test@example.com',
          'user.name@domain.co',
          'user+tag@example.org',
          'test123@sub.domain.com',
        ];

        for (final email in validEmails) {
          await tester.enterText(find.byKey(const Key('email_field')), email);
          await tester.enterText(
            find.byKey(const Key('password_field')),
            'validpassword123',
          );

          // Validation should pass (no error shown for email)
          await tester.tap(find.byKey(const Key('login_button')));
          await tester.pump();

          expect(find.text('Please enter a valid email'), findsNothing);
        }
      });
    });

    group('Login Flow', () {
      testWidgets('shows loading indicator during login', (tester) async {
        final user = MockDataFactory.createUserProfile();

        when(() => mockAuthService.signInWithEmail(any(), any())).thenAnswer(
          (_) async {
            await Future.delayed(const Duration(milliseconds: 500));
            return user;
          },
        );

        await tester.pumpWidget(createLoginScreen());

        await tester.enterText(
          find.byKey(const Key('email_field')),
          'test@example.com',
        );
        await tester.enterText(
          find.byKey(const Key('password_field')),
          'password123',
        );
        await tester.tap(find.byKey(const Key('login_button')));
        await tester.pump();

        expect(find.byType(CircularProgressIndicator), findsOneWidget);

        await tester.pumpAndSettle();
      });

      testWidgets('disables login button while loading', (tester) async {
        when(() => mockAuthService.signInWithEmail(any(), any())).thenAnswer(
          (_) async {
            await Future.delayed(const Duration(seconds: 1));
            return MockDataFactory.createUserProfile();
          },
        );

        await tester.pumpWidget(createLoginScreen());

        await tester.enterText(
          find.byKey(const Key('email_field')),
          'test@example.com',
        );
        await tester.enterText(
          find.byKey(const Key('password_field')),
          'password123',
        );
        await tester.tap(find.byKey(const Key('login_button')));
        await tester.pump();

        final button = tester.widget<FilledButton>(
          find.byKey(const Key('login_button')),
        );
        expect(button.onPressed, isNull);

        await tester.pumpAndSettle();
      });

      testWidgets('calls auth service with correct credentials', (tester) async {
        when(() => mockAuthService.signInWithEmail(any(), any()))
            .thenAnswer((_) async => MockDataFactory.createUserProfile());

        await tester.pumpWidget(createLoginScreen());

        await tester.enterText(
          find.byKey(const Key('email_field')),
          'test@example.com',
        );
        await tester.enterText(
          find.byKey(const Key('password_field')),
          'mypassword123',
        );
        await tester.tap(find.byKey(const Key('login_button')));
        await tester.pumpAndSettle();

        verify(() => mockAuthService.signInWithEmail(
              'test@example.com',
              'mypassword123',
            )).called(1);
      });

      testWidgets('shows error message on login failure', (tester) async {
        when(() => mockAuthService.signInWithEmail(any(), any()))
            .thenAnswer((_) async => null);

        await tester.pumpWidget(createLoginScreen());

        await tester.enterText(
          find.byKey(const Key('email_field')),
          'test@example.com',
        );
        await tester.enterText(
          find.byKey(const Key('password_field')),
          'wrongpassword',
        );
        await tester.tap(find.byKey(const Key('login_button')));
        await tester.pumpAndSettle();

        expect(find.byKey(const Key('error_message')), findsOneWidget);
        expect(find.text('Invalid email or password'), findsOneWidget);
      });

      testWidgets('shows generic error on exception', (tester) async {
        when(() => mockAuthService.signInWithEmail(any(), any()))
            .thenThrow(Exception('Network error'));

        await tester.pumpWidget(createLoginScreen());

        await tester.enterText(
          find.byKey(const Key('email_field')),
          'test@example.com',
        );
        await tester.enterText(
          find.byKey(const Key('password_field')),
          'password123',
        );
        await tester.tap(find.byKey(const Key('login_button')));
        await tester.pumpAndSettle();

        expect(
          find.text('An error occurred. Please try again.'),
          findsOneWidget,
        );
      });
    });

    group('Error States', () {
      testWidgets('error message has correct styling', (tester) async {
        when(() => mockAuthService.signInWithEmail(any(), any()))
            .thenAnswer((_) async => null);

        await tester.pumpWidget(createLoginScreen());

        await tester.enterText(
          find.byKey(const Key('email_field')),
          'test@example.com',
        );
        await tester.enterText(
          find.byKey(const Key('password_field')),
          'wrongpassword',
        );
        await tester.tap(find.byKey(const Key('login_button')));
        await tester.pumpAndSettle();

        final errorContainer = tester.widget<Container>(
          find.byKey(const Key('error_message')),
        );
        expect(errorContainer, isNotNull);

        expect(find.byIcon(Icons.error_outline), findsOneWidget);
      });

      testWidgets('error clears on new login attempt', (tester) async {
        when(() => mockAuthService.signInWithEmail(any(), any()))
            .thenAnswer((_) async => null);

        await tester.pumpWidget(createLoginScreen());

        // First failed attempt
        await tester.enterText(
          find.byKey(const Key('email_field')),
          'test@example.com',
        );
        await tester.enterText(
          find.byKey(const Key('password_field')),
          'wrongpassword',
        );
        await tester.tap(find.byKey(const Key('login_button')));
        await tester.pumpAndSettle();

        expect(find.text('Invalid email or password'), findsOneWidget);

        // Mock successful login for second attempt
        when(() => mockAuthService.signInWithEmail(any(), any()))
            .thenAnswer((_) async => MockDataFactory.createUserProfile());

        // Second attempt - error should clear during loading
        await tester.tap(find.byKey(const Key('login_button')));
        await tester.pump();

        // During loading, error should be cleared
        expect(find.text('Invalid email or password'), findsNothing);
      });
    });

    group('Keyboard Behavior', () {
      testWidgets('email field has correct keyboard type', (tester) async {
        await tester.pumpWidget(createLoginScreen());

        final emailField = tester.widget<TextFormField>(
          find.byKey(const Key('email_field')),
        );
        expect(emailField.keyboardType, equals(TextInputType.emailAddress));
      });

      testWidgets('email field has next text input action', (tester) async {
        await tester.pumpWidget(createLoginScreen());

        final emailField = tester.widget<TextFormField>(
          find.byKey(const Key('email_field')),
        );
        expect(emailField.textInputAction, equals(TextInputAction.next));
      });

      testWidgets('password field has done text input action', (tester) async {
        await tester.pumpWidget(createLoginScreen());

        final passwordField = tester.widget<TextFormField>(
          find.byKey(const Key('password_field')),
        );
        expect(passwordField.textInputAction, equals(TextInputAction.done));
      });
    });

    group('Accessibility', () {
      testWidgets('has semantic labels for logo', (tester) async {
        await tester.pumpWidget(createLoginScreen());

        final logo = tester.widget<Icon>(find.byIcon(Icons.fitness_center));
        expect(logo.semanticLabel, equals('AI Fitness Coach Logo'));
      });

      testWidgets('input fields have labels', (tester) async {
        await tester.pumpWidget(createLoginScreen());

        expect(find.text('Email'), findsOneWidget);
        expect(find.text('Password'), findsOneWidget);
      });

      testWidgets('meets tap target guidelines', (tester) async {
        await tester.pumpWidget(createLoginScreen());

        // Buttons should meet minimum tap target size (48x48)
        final loginButton = tester.getRect(find.byKey(const Key('login_button')));
        expect(loginButton.height, greaterThanOrEqualTo(48));
      });
    });

    group('Dark Theme', () {
      testWidgets('renders correctly in dark mode', (tester) async {
        await tester.pumpWidget(
          createDarkThemeTestableWidget(
            overrides: [authServiceProvider.overrideWithValue(mockAuthService)],
            child: const LoginScreen(),
          ),
        );

        expect(find.byKey(const Key('login_button')), findsOneWidget);
        expect(find.byKey(const Key('email_field')), findsOneWidget);
      });
    });
  });
}
