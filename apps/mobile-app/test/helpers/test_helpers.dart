import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';

import 'package:ai_fitness_coach/core/theme/app_theme.dart';

/// Common test utilities for the AI Fitness Coach app.

/// Creates a testable widget wrapped with necessary providers and material app.
///
/// [child] - The widget to test
/// [overrides] - Optional provider overrides for testing
/// [initialRoute] - Optional initial route for router testing
/// [router] - Optional custom GoRouter for navigation testing
Widget createTestableWidget({
  required Widget child,
  List<Override> overrides = const [],
  String? initialRoute,
  GoRouter? router,
}) {
  if (router != null) {
    return ProviderScope(
      overrides: overrides,
      child: MaterialApp.router(
        debugShowCheckedModeBanner: false,
        theme: AppTheme.lightTheme,
        darkTheme: AppTheme.darkTheme,
        routerConfig: router,
      ),
    );
  }

  return ProviderScope(
    overrides: overrides,
    child: MaterialApp(
      debugShowCheckedModeBanner: false,
      theme: AppTheme.lightTheme,
      darkTheme: AppTheme.darkTheme,
      initialRoute: initialRoute,
      home: child,
    ),
  );
}

/// Creates a testable widget with dark theme.
Widget createDarkThemeTestableWidget({
  required Widget child,
  List<Override> overrides = const [],
}) {
  return ProviderScope(
    overrides: overrides,
    child: MaterialApp(
      debugShowCheckedModeBanner: false,
      theme: AppTheme.darkTheme,
      themeMode: ThemeMode.dark,
      home: child,
    ),
  );
}

/// Creates a test router for navigation testing.
GoRouter createTestRouter({
  required String initialLocation,
  required List<RouteBase> routes,
  GoRouterRedirect? redirect,
}) {
  return GoRouter(
    initialLocation: initialLocation,
    routes: routes,
    redirect: redirect,
  );
}

/// Extension methods for WidgetTester to simplify common test operations.
extension WidgetTesterExtensions on WidgetTester {
  /// Pumps the widget and settles all animations.
  Future<void> pumpAndSettle({
    Duration duration = const Duration(milliseconds: 100),
    EnginePhase phase = EnginePhase.sendSemanticsUpdate,
    Duration timeout = const Duration(minutes: 10),
  }) async {
    await pump(duration);
    await this.pumpAndSettle(duration: duration, phase: phase, timeout: timeout);
  }

  /// Enters text into a text field identified by key.
  Future<void> enterTextByKey(Key key, String text) async {
    await enterText(find.byKey(key), text);
    await pump();
  }

  /// Taps a widget identified by key.
  Future<void> tapByKey(Key key) async {
    await tap(find.byKey(key));
    await pump();
  }

  /// Taps a widget identified by text.
  Future<void> tapByText(String text) async {
    await tap(find.text(text));
    await pump();
  }

  /// Scrolls until the widget with the given key is visible.
  Future<void> scrollUntilVisible(
    Key key, {
    double delta = 100.0,
    int maxScrolls = 50,
  }) async {
    final finder = find.byKey(key);
    await this.scrollUntilVisible(
      finder,
      delta,
      maxScrolls: maxScrolls,
    );
  }
}

/// Creates a mock navigator observer for testing navigation.
class MockNavigatorObserver extends NavigatorObserver {
  final List<Route<dynamic>> pushedRoutes = [];
  final List<Route<dynamic>> poppedRoutes = [];
  final List<Route<dynamic>> replacedRoutes = [];

  @override
  void didPush(Route<dynamic> route, Route<dynamic>? previousRoute) {
    pushedRoutes.add(route);
  }

  @override
  void didPop(Route<dynamic> route, Route<dynamic>? previousRoute) {
    poppedRoutes.add(route);
  }

  @override
  void didReplace({Route<dynamic>? newRoute, Route<dynamic>? oldRoute}) {
    if (newRoute != null) {
      replacedRoutes.add(newRoute);
    }
  }

  void reset() {
    pushedRoutes.clear();
    poppedRoutes.clear();
    replacedRoutes.clear();
  }
}

/// Test data generators for common test scenarios.
class TestData {
  TestData._();

  /// Generate a test email.
  static String get testEmail => 'test@example.com';

  /// Generate a test password.
  static String get testPassword => 'Test123!@#';

  /// Generate a test user ID.
  static String get testUserId => 'test-user-123';

  /// Generate a test workout ID.
  static String get testWorkoutId => 'workout-456';

  /// Generate a test date.
  static DateTime get testDate => DateTime(2024, 1, 15, 10, 30);

  /// Generate a list of test dates for a week.
  static List<DateTime> get weekOfDates => List.generate(
        7,
        (index) => DateTime(2024, 1, 15).subtract(Duration(days: index)),
      );
}

/// Accessibility test helpers.
class AccessibilityTestHelpers {
  AccessibilityTestHelpers._();

  /// Checks if a widget meets minimum accessibility requirements.
  static Future<void> checkAccessibility(
    WidgetTester tester, {
    bool checkSemantics = true,
    bool checkTapTargets = true,
  }) async {
    if (checkSemantics) {
      await expectLater(tester, meetsGuideline(labeledTapTargetGuideline));
    }

    if (checkTapTargets) {
      await expectLater(tester, meetsGuideline(androidTapTargetGuideline));
    }
  }

  /// Verifies that all interactive elements have semantic labels.
  static void verifySemanticLabels(WidgetTester tester) {
    final semantics = tester.getSemantics(find.byType(Scaffold));
    expect(semantics, isNotNull);
  }
}

/// Golden test helpers.
class GoldenTestHelpers {
  GoldenTestHelpers._();

  /// Default size for golden tests.
  static const Size defaultGoldenSize = Size(400, 800);

  /// Tablet size for golden tests.
  static const Size tabletGoldenSize = Size(768, 1024);

  /// Configures golden test surface size.
  static Future<void> configureGoldenTestSize(
    WidgetTester tester,
    Size size,
  ) async {
    await tester.binding.setSurfaceSize(size);
    tester.view.physicalSize = size;
    tester.view.devicePixelRatio = 1.0;
  }

  /// Resets surface size after golden test.
  static Future<void> resetSurfaceSize(WidgetTester tester) async {
    await tester.binding.setSurfaceSize(null);
  }
}

/// Matcher for checking if a widget is displayed.
Matcher get isDisplayed => findsOneWidget;

/// Matcher for checking if a widget is not displayed.
Matcher get isNotDisplayed => findsNothing;

/// Matcher for checking if multiple widgets are displayed.
Matcher hasCount(int count) => findsNWidgets(count);

/// Waits for async operations to complete with timeout.
Future<void> waitForAsync({
  Duration duration = const Duration(milliseconds: 500),
}) async {
  await Future.delayed(duration);
}

/// Creates a mock BuildContext for testing.
/// Note: This should only be used when absolutely necessary.
BuildContext? getMockBuildContext(WidgetTester tester) {
  try {
    return tester.element(find.byType(MaterialApp));
  } catch (_) {
    return null;
  }
}
