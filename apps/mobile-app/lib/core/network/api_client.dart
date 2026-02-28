import 'package:dio/dio.dart';
import 'package:firebase_auth/firebase_auth.dart';
import '../config/environment.dart';
import 'api_status.dart';

/// Dio interceptor that automatically tracks per-service API failures.
///
/// On success: removes the endpoint from the failure list.
/// On error: records the endpoint as failed with status code.
class ApiStatusInterceptor extends Interceptor {
  final ApiStatusNotifier status;
  final String service;

  ApiStatusInterceptor(this.status, this.service);

  @override
  void onResponse(Response response, ResponseInterceptorHandler handler) {
    status.removeFailure(
      response.requestOptions.method,
      response.requestOptions.path,
    );
    handler.next(response);
  }

  @override
  void onError(DioException err, ErrorInterceptorHandler handler) {
    final code = err.response?.statusCode;
    // Only treat connection errors and 5xx server errors as service failures.
    // 4xx responses (404 not found, 422 validation, etc.) mean the service
    // IS reachable — just no data or bad request — not a connectivity issue.
    final isServiceDown = code == null || code >= 500;
    if (isServiceDown) {
      status.addFailure(
        service,
        err.requestOptions.method,
        err.requestOptions.path,
        statusCode: code,
      );
    } else {
      status.removeFailure(
        err.requestOptions.method,
        err.requestOptions.path,
      );
    }
    handler.next(err);
  }
}

/// Returns `true` when the error indicates the service is unreachable
/// (connection failure, timeout, or 5xx server error).
/// Returns `false` for 4xx errors — the service IS reachable.
bool isServiceDown(DioException e) {
  final code = e.response?.statusCode;
  return code == null || code >= 500;
}

/// Interceptor that attaches the Firebase Auth token to every request.
class AuthInterceptor extends Interceptor {
  @override
  void onRequest(
      RequestOptions options, RequestInterceptorHandler handler) async {
    try {
      final user = FirebaseAuth.instance.currentUser;
      if (user != null) {
        final token = await user.getIdToken();
        if (token != null) {
          options.headers['Authorization'] = 'Bearer $token';
        }
      }
    } catch (_) {
      // Proceed without auth header if token retrieval fails
    }
    handler.next(options);
  }
}

/// Creates a configured Dio instance for the given service.
///
/// Each service gets its own Dio instance with the correct base URL,
/// timeout, and logging interceptor (in development mode).
/// When [status] is provided, an [ApiStatusInterceptor] is added to
/// automatically track per-endpoint API failures.
Dio createDioForService(String serviceName, {ApiStatusNotifier? status}) {
  final baseUrl = Environment.serviceUrl(serviceName);

  final dio = Dio(BaseOptions(
    baseUrl: baseUrl,
    connectTimeout: Environment.requestTimeout,
    receiveTimeout: Environment.requestTimeout,
    headers: {
      'Content-Type': 'application/json',
      'Accept': 'application/json',
    },
  ));

  // Auth interceptor: attaches Firebase Bearer token to every request
  dio.interceptors.add(AuthInterceptor());

  if (status != null) {
    dio.interceptors.add(ApiStatusInterceptor(status, serviceName));
  }

  if (Environment.enableDebugLogging) {
    dio.interceptors.add(LogInterceptor(
      requestBody: true,
      responseBody: true,
      logPrint: (obj) => print('[DIO][$serviceName] $obj'),
    ));
  }

  return dio;
}
