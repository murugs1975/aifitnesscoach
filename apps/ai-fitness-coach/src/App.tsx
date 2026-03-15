import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { Suspense, lazy } from 'react';

// Lazy-loaded pages
const LoginPage = lazy(() => import('./pages/LoginPage'));
const DashboardPage = lazy(() => import('./pages/DashboardPage'));
const UserDashboardPage = lazy(() => import('./pages/UserDashboardPage'));
const MyDevicesPage = lazy(() => import('./pages/MyDevicesPage'));
const UsersPage = lazy(() => import('./pages/UsersPage'));
const UserDetailPage = lazy(() => import('./pages/UserDetailPage'));
const PendingRegistrationsPage = lazy(() => import('./pages/PendingRegistrationsPage'));
const AIPromptsPage = lazy(() => import('./pages/AIPromptsPage'));
const RulesEnginePage = lazy(() => import('./pages/RulesEnginePage'));
const RuleBuilderPage = lazy(() => import('./pages/RuleBuilderPage'));
const RuleTestPage = lazy(() => import('./pages/RuleTestPage'));
const RuleHistoryPage = lazy(() => import('./pages/RuleHistoryPage'));
const KnowledgeBasePage = lazy(() => import('./pages/KnowledgeBasePage'));

const AuditLogsPage = lazy(() => import('./pages/AuditLogsPage'));
const SystemHealthPage = lazy(() => import('./pages/SystemHealthPage'));
const ApiEndpointsPage = lazy(() => import('./pages/ApiEndpointsPage'));
const SettingsPage = lazy(() => import('./pages/SettingsPage'));
const DataIngestionPage = lazy(() => import('./pages/DataIngestionPage'));
const HealthDataPage = lazy(() => import('./pages/HealthDataPage'));
const CoachingChatPage = lazy(() => import('./pages/CoachingChatPage'));
const MyPlansPage = lazy(() => import('./pages/MyPlansPage'));
const NotFoundPage = lazy(() => import('./pages/NotFoundPage'));
const TermsPage = lazy(() => import('./pages/TermsPage'));
const PrivacyPage = lazy(() => import('./pages/PrivacyPage'));

// Components
import { AuthProvider, useAuth } from './components/AuthProvider';
import { ProtectedRoute } from './components/ProtectedRoute';
import { Layout } from './components/Layout';
import { LoadingSpinner } from './components/LoadingSpinner';

// Cold-start aware retry: skip retries for 4xx (client errors), retry for 5xx/network
function shouldRetry(failureCount: number, error: any): boolean {
  if (failureCount >= 2) return false;
  const status = error?.status ?? error?.response?.status;
  if (status && status >= 400 && status < 500) return false; // Don't retry client errors
  return true; // Retry 5xx, network errors (cold starts)
}

function queryRetryDelay(attempt: number): number {
  return Math.min(3000 * Math.pow(2, attempt), 12000); // 3s, 6s, 12s cap
}

// Create a client
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 5 * 60 * 1000, // 5 minutes
      retry: shouldRetry,
      retryDelay: queryRetryDelay,
      refetchOnWindowFocus: false,
    },
    mutations: {
      // Only retry mutations for cold-start codes (502/503/504 = request wasn't processed)
      retry: (failureCount, error: any) => {
        if (failureCount >= 1) return false;
        const status = error?.status ?? error?.response?.status;
        return status === 502 || status === 503 || status === 504;
      },
      retryDelay: 3000,
    },
  },
});

function DefaultRedirect() {
  const { user } = useAuth();
  const target =
    user?.role === 'admin' || user?.role === 'super_admin'
      ? '/dashboard'
      : '/my-dashboard';
  return <Navigate to={target} replace />;
}

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <AuthProvider>
          <Suspense fallback={<LoadingSpinner fullScreen />}>
            <Routes>
              {/* Public routes */}
              <Route path="/login" element={<LoginPage />} />
              <Route path="/terms" element={<TermsPage />} />
              <Route path="/privacy" element={<PrivacyPage />} />

              {/* Protected routes */}
              <Route
                path="/"
                element={
                  <ProtectedRoute>
                    <Layout />
                  </ProtectedRoute>
                }
              >
                <Route index element={<DefaultRedirect />} />

                {/* ── User pages (any authenticated user) ── */}
                <Route path="my-dashboard" element={<UserDashboardPage />} />
                <Route path="my-devices" element={<MyDevicesPage />} />
                <Route path="coaching-chat" element={<CoachingChatPage />} />
                <Route path="my-plans" element={<MyPlansPage />} />
                <Route path="health-data" element={<HealthDataPage />} />

                {/* ── Admin pages (admin + super_admin) ── */}
                <Route
                  path="dashboard"
                  element={
                    <ProtectedRoute requiredRole="admin">
                      <DashboardPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="users"
                  element={
                    <ProtectedRoute requiredRole="admin">
                      <UsersPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="users/pending"
                  element={
                    <ProtectedRoute requiredRole="admin">
                      <PendingRegistrationsPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="users/:userId"
                  element={
                    <ProtectedRoute requiredRole="admin">
                      <UserDetailPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="knowledge-base"
                  element={
                    <ProtectedRoute requiredRole="admin">
                      <KnowledgeBasePage />
                    </ProtectedRoute>
                  }
                />


                <Route
                  path="system-health"
                  element={
                    <ProtectedRoute requiredRole="admin">
                      <SystemHealthPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="api-endpoints"
                  element={
                    <ProtectedRoute requiredRole="admin">
                      <ApiEndpointsPage />
                    </ProtectedRoute>
                  }
                />

                {/* ── Super Admin only pages ── */}
                <Route
                  path="ai-prompts"
                  element={
                    <ProtectedRoute requiredRole="super_admin">
                      <AIPromptsPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="rules-engine"
                  element={
                    <ProtectedRoute requiredRole="super_admin">
                      <RulesEnginePage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="rules-engine/create"
                  element={
                    <ProtectedRoute requiredRole="super_admin">
                      <RuleBuilderPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="rules-engine/:ruleId/edit"
                  element={
                    <ProtectedRoute requiredRole="super_admin">
                      <RuleBuilderPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="rules-engine/:ruleId/test"
                  element={
                    <ProtectedRoute requiredRole="super_admin">
                      <RuleTestPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="rules-engine/:ruleId/history"
                  element={
                    <ProtectedRoute requiredRole="super_admin">
                      <RuleHistoryPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="data-ingestion"
                  element={
                    <ProtectedRoute requiredRole="super_admin">
                      <DataIngestionPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="audit-logs"
                  element={
                    <ProtectedRoute requiredRole="super_admin">
                      <AuditLogsPage />
                    </ProtectedRoute>
                  }
                />
                <Route
                  path="settings"
                  element={
                    <ProtectedRoute requiredRole="super_admin">
                      <SettingsPage />
                    </ProtectedRoute>
                  }
                />
              </Route>

              {/* 404 */}
              <Route path="*" element={<NotFoundPage />} />
            </Routes>
          </Suspense>
        </AuthProvider>
      </BrowserRouter>
    </QueryClientProvider>
  );
}

export default App;
