/**
 * Test Setup File
 * Configures test environment with mocks for Firebase Auth, React Query,
 * React Router, and API utilities.
 */

import { expect, afterEach, vi, beforeAll, afterAll } from 'vitest';
import { cleanup } from '@testing-library/react';
import * as matchers from '@testing-library/jest-dom/matchers';
import { setupServer } from 'msw/node';
import { http, HttpResponse } from 'msw';

// Extend Vitest's expect with jest-dom matchers
expect.extend(matchers);

// Cleanup after each test
afterEach(() => {
  cleanup();
  vi.clearAllMocks();
});

// =============================================================================
// MSW Server Setup
// =============================================================================

export const handlers = [
  // Users API
  http.get('/api/users', () => {
    return HttpResponse.json({
      users: [
        {
          id: '1',
          name: 'John Smith',
          email: 'john.smith@example.com',
          status: 'active',
          tier: 'premium',
          joinedAt: '2024-01-15',
          lastActive: '2024-01-20',
        },
        {
          id: '2',
          name: 'Sarah Johnson',
          email: 'sarah.j@example.com',
          status: 'active',
          tier: 'free',
          joinedAt: '2024-01-10',
          lastActive: '2024-01-19',
        },
      ],
      total: 2,
      page: 1,
      pageSize: 10,
    });
  }),

  http.get('/api/users/:userId', ({ params }) => {
    const { userId } = params;
    return HttpResponse.json({
      id: userId,
      name: 'John Smith',
      email: 'john.smith@example.com',
      status: 'active',
      tier: 'premium',
      joinedAt: '2024-01-15',
      lastActive: '2024-01-20',
    });
  }),

  http.put('/api/users/:userId', async ({ request }) => {
    const body = await request.json();
    return HttpResponse.json({ ...body, updated: true });
  }),

  http.delete('/api/users/:userId', () => {
    return HttpResponse.json({ success: true });
  }),

  // Analytics API
  http.get('/api/analytics', ({ request }) => {
    const url = new URL(request.url);
    const range = url.searchParams.get('range') || '30d';

    return HttpResponse.json({
      range,
      stats: {
        totalUsers: 12345,
        activeUsers: 8765,
        aiConversations: 45678,
        avgSessionDuration: 510, // seconds
        conversionRate: 3.2,
      },
      userGrowth: [
        { date: '2024-01-01', users: 11000 },
        { date: '2024-01-07', users: 11500 },
        { date: '2024-01-14', users: 12000 },
        { date: '2024-01-21', users: 12345 },
      ],
      engagement: {
        daily: [
          { date: '2024-01-18', activeUsers: 5000 },
          { date: '2024-01-19', activeUsers: 5200 },
          { date: '2024-01-20', activeUsers: 4800 },
        ],
      },
    });
  }),

  // AI Prompts API
  http.get('/api/prompts', () => {
    return HttpResponse.json({
      prompts: [
        {
          id: '1',
          name: 'Main System Prompt',
          category: 'system',
          status: 'active',
          version: '2.3',
          content: 'You are an AI fitness coach...',
          lastUpdated: '2024-01-18',
        },
        {
          id: '2',
          name: 'Workout Recommendation',
          category: 'fitness',
          status: 'active',
          version: '1.5',
          content: 'Based on user goals...',
          lastUpdated: '2024-01-15',
        },
      ],
    });
  }),

  http.post('/api/prompts', async ({ request }) => {
    const body = await request.json();
    return HttpResponse.json({ id: 'new-id', ...body }, { status: 201 });
  }),

  http.put('/api/prompts/:promptId', async ({ request, params }) => {
    const body = await request.json();
    return HttpResponse.json({ id: params.promptId, ...body });
  }),

  // Settings API
  http.get('/api/settings', () => {
    return HttpResponse.json({
      siteName: 'AI Fitness Coach',
      supportEmail: 'support@ai-fitness-coach.com',
      sessionTimeout: 30,
      requireMFA: true,
      emailNotifications: true,
      slackNotifications: false,
      maintenanceMode: false,
    });
  }),

  http.put('/api/settings', async ({ request }) => {
    const body = await request.json();
    return HttpResponse.json({ ...body, updated: true });
  }),

  // Auth API
  http.post('/api/auth/login', async ({ request }) => {
    const body = await request.json() as { email: string; password: string };

    if (body.email === 'admin@test.com' && body.password === 'password123') {
      return HttpResponse.json({
        user: {
          uid: 'test-uid',
          email: 'admin@test.com',
          displayName: 'Test Admin',
          role: 'super_admin',
        },
        token: 'mock-jwt-token',
      });
    }

    return HttpResponse.json(
      { error: 'Invalid credentials' },
      { status: 401 }
    );
  }),

  http.post('/api/auth/logout', () => {
    return HttpResponse.json({ success: true });
  }),
];

export const server = setupServer(...handlers);

// Start server before all tests
beforeAll(() => server.listen({ onUnhandledRequest: 'warn' }));

// Reset handlers after each test
afterEach(() => server.resetHandlers());

// Close server after all tests
afterAll(() => server.close());

// =============================================================================
// Firebase Auth Mock
// =============================================================================

export const mockFirebaseUser = {
  uid: 'test-uid',
  email: 'admin@test.com',
  displayName: 'Test Admin',
  photoURL: null,
  emailVerified: true,
  getIdToken: vi.fn().mockResolvedValue('mock-token'),
  getIdTokenResult: vi.fn().mockResolvedValue({
    token: 'mock-token',
    claims: { role: 'super_admin' },
  }),
};

export const mockAuth = {
  currentUser: mockFirebaseUser,
  onAuthStateChanged: vi.fn((callback: (user: typeof mockFirebaseUser | null) => void) => {
    callback(mockFirebaseUser);
    return vi.fn(); // unsubscribe function
  }),
  signInWithEmailAndPassword: vi.fn().mockResolvedValue({
    user: mockFirebaseUser,
  }),
  signOut: vi.fn().mockResolvedValue(undefined),
};

vi.mock('firebase/auth', () => ({
  getAuth: vi.fn(() => mockAuth),
  onAuthStateChanged: mockAuth.onAuthStateChanged,
  signInWithEmailAndPassword: mockAuth.signInWithEmailAndPassword,
  signOut: mockAuth.signOut,
}));

vi.mock('firebase/app', () => ({
  initializeApp: vi.fn(),
  getApp: vi.fn(),
}));

// =============================================================================
// Axios Mock
// =============================================================================

vi.mock('axios', () => {
  const mockAxios = {
    create: vi.fn(() => mockAxios),
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    patch: vi.fn(),
    delete: vi.fn(),
    interceptors: {
      request: { use: vi.fn(), eject: vi.fn() },
      response: { use: vi.fn(), eject: vi.fn() },
    },
    defaults: {
      headers: {
        common: {},
      },
    },
  };
  return { default: mockAxios };
});

// =============================================================================
// Window/DOM Mocks
// =============================================================================

// Mock window.matchMedia for responsive components
Object.defineProperty(window, 'matchMedia', {
  writable: true,
  value: vi.fn().mockImplementation((query: string) => ({
    matches: false,
    media: query,
    onchange: null,
    addListener: vi.fn(),
    removeListener: vi.fn(),
    addEventListener: vi.fn(),
    removeEventListener: vi.fn(),
    dispatchEvent: vi.fn(),
  })),
});

// Mock ResizeObserver for chart components
global.ResizeObserver = vi.fn().mockImplementation(() => ({
  observe: vi.fn(),
  unobserve: vi.fn(),
  disconnect: vi.fn(),
}));

// Mock IntersectionObserver for lazy loading
global.IntersectionObserver = vi.fn().mockImplementation(() => ({
  observe: vi.fn(),
  unobserve: vi.fn(),
  disconnect: vi.fn(),
  root: null,
  rootMargin: '',
  thresholds: [],
}));

// Mock scrollTo
window.scrollTo = vi.fn();

// Mock console methods for cleaner test output
const consoleMock = {
  log: vi.fn(),
  warn: vi.fn(),
  error: vi.fn(),
};

vi.spyOn(console, 'log').mockImplementation(consoleMock.log);
vi.spyOn(console, 'warn').mockImplementation(consoleMock.warn);
vi.spyOn(console, 'error').mockImplementation(consoleMock.error);

// =============================================================================
// Local Storage Mock
// =============================================================================

const localStorageMock = {
  getItem: vi.fn(),
  setItem: vi.fn(),
  removeItem: vi.fn(),
  clear: vi.fn(),
  length: 0,
  key: vi.fn(),
};

Object.defineProperty(window, 'localStorage', {
  value: localStorageMock,
});

export { localStorageMock };
