/**
 * Test Utilities
 * Provides wrapper components and utilities for testing React components
 * with all necessary providers.
 */

import React, { ReactElement, ReactNode } from 'react';
import { render, RenderOptions, RenderResult } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { BrowserRouter, MemoryRouter, Routes, Route } from 'react-router-dom';
import { AuthProvider, AdminUser } from '../components/AuthProvider';
import { vi } from 'vitest';

// =============================================================================
// Types
// =============================================================================

interface WrapperProps {
  children: ReactNode;
}

interface CustomRenderOptions extends Omit<RenderOptions, 'wrapper'> {
  initialRoute?: string;
  routes?: Array<{ path: string; element: ReactElement }>;
  user?: AdminUser | null;
  queryClient?: QueryClient;
}

// =============================================================================
// Query Client Factory
// =============================================================================

export function createTestQueryClient(): QueryClient {
  return new QueryClient({
    defaultOptions: {
      queries: {
        retry: false,
        gcTime: 0,
        staleTime: 0,
        refetchOnWindowFocus: false,
      },
      mutations: {
        retry: false,
      },
    },
  });
}

// =============================================================================
// Mock Auth Context
// =============================================================================

interface MockAuthContextValue {
  user: AdminUser | null;
  firebaseUser: null;
  loading: boolean;
  error: Error | null;
  signOut: () => Promise<void>;
}

const MockAuthContext = React.createContext<MockAuthContextValue | undefined>(undefined);

interface MockAuthProviderProps {
  children: ReactNode;
  user?: AdminUser | null;
}

export function MockAuthProvider({ children, user = null }: MockAuthProviderProps) {
  const value: MockAuthContextValue = {
    user,
    firebaseUser: null,
    loading: false,
    error: null,
    signOut: vi.fn().mockResolvedValue(undefined),
  };

  return <MockAuthContext.Provider value={value}>{children}</MockAuthContext.Provider>;
}

// =============================================================================
// Test Wrapper Components
// =============================================================================

function createWrapper({
  initialRoute = '/',
  routes,
  user,
  queryClient,
}: CustomRenderOptions = {}): React.FC<WrapperProps> {
  const testQueryClient = queryClient || createTestQueryClient();

  return function Wrapper({ children }: WrapperProps) {
    if (routes) {
      return (
        <QueryClientProvider client={testQueryClient}>
          <MemoryRouter initialEntries={[initialRoute]}>
            <MockAuthProvider user={user}>
              <Routes>
                {routes.map(({ path, element }) => (
                  <Route key={path} path={path} element={element} />
                ))}
              </Routes>
            </MockAuthProvider>
          </MemoryRouter>
        </QueryClientProvider>
      );
    }

    return (
      <QueryClientProvider client={testQueryClient}>
        <BrowserRouter>
          <MockAuthProvider user={user}>{children}</MockAuthProvider>
        </BrowserRouter>
      </QueryClientProvider>
    );
  };
}

// =============================================================================
// Custom Render Function
// =============================================================================

export function renderWithProviders(
  ui: ReactElement,
  options: CustomRenderOptions = {}
): RenderResult & { queryClient: QueryClient } {
  const queryClient = options.queryClient || createTestQueryClient();
  const Wrapper = createWrapper({ ...options, queryClient });

  return {
    ...render(ui, { wrapper: Wrapper, ...options }),
    queryClient,
  };
}

// =============================================================================
// Utility Functions
// =============================================================================

/**
 * Creates a mock admin user with the specified role
 */
export function createMockUser(overrides: Partial<AdminUser> = {}): AdminUser {
  return {
    uid: 'test-uid',
    email: 'admin@test.com',
    displayName: 'Test Admin',
    role: 'super_admin',
    photoURL: null,
    ...overrides,
  };
}

/**
 * Creates a mock regular admin user (not super admin)
 */
export function createMockRegularAdmin(): AdminUser {
  return createMockUser({
    uid: 'regular-admin-uid',
    email: 'regular@test.com',
    displayName: 'Regular Admin',
    role: 'admin',
  });
}

/**
 * Waits for a specified amount of time
 */
export function wait(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

/**
 * Creates a promise that resolves after the next tick
 */
export function nextTick(): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, 0));
}

/**
 * Mock for window.confirm
 */
export function mockConfirm(returnValue: boolean): () => void {
  const originalConfirm = window.confirm;
  window.confirm = vi.fn(() => returnValue);
  return () => {
    window.confirm = originalConfirm;
  };
}

/**
 * Mock for window.alert
 */
export function mockAlert(): () => void {
  const originalAlert = window.alert;
  window.alert = vi.fn();
  return () => {
    window.alert = originalAlert;
  };
}

// =============================================================================
// Re-exports
// =============================================================================

export * from '@testing-library/react';
export { default as userEvent } from '@testing-library/user-event';
