/**
 * MSW Request Handlers
 * Centralized API mock handlers for testing
 */

import { http, HttpResponse } from 'msw';

// =============================================================================
// Mock Data
// =============================================================================

export const mockUsers = [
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
  {
    id: '3',
    name: 'Mike Brown',
    email: 'mike.brown@example.com',
    status: 'suspended',
    tier: 'premium',
    joinedAt: '2023-12-01',
    lastActive: '2024-01-05',
  },
];

export const mockPrompts = [
  {
    id: '1',
    name: 'Main System Prompt',
    category: 'system',
    status: 'active',
    version: '2.3',
    content: 'You are an AI fitness coach designed to help users achieve their health goals.',
    description: 'Core system prompt that defines AI behavior and personality',
    lastUpdated: '2024-01-18',
  },
  {
    id: '2',
    name: 'Workout Recommendation',
    category: 'fitness',
    status: 'active',
    version: '1.5',
    content: 'Based on the user goals and fitness level, recommend appropriate workouts.',
    description: 'Generates personalized workout recommendations',
    lastUpdated: '2024-01-15',
  },
  {
    id: '3',
    name: 'Nutrition Plan Builder',
    category: 'nutrition',
    status: 'draft',
    version: '0.9',
    content: 'Create customized nutrition plans based on user dietary preferences.',
    description: 'Creates customized nutrition plans based on user goals',
    lastUpdated: '2024-01-20',
  },
];

export const mockAnalytics = {
  stats: {
    totalUsers: 12345,
    activeUsers: 8765,
    aiConversations: 45678,
    avgSessionDuration: 510,
    conversionRate: 3.2,
    previousPeriod: {
      totalUsers: 10980,
      activeUsers: 7890,
      aiConversations: 37123,
      avgSessionDuration: 485,
      conversionRate: 3.6,
    },
  },
  userGrowth: [
    { date: '2024-01-01', users: 11000 },
    { date: '2024-01-07', users: 11500 },
    { date: '2024-01-14', users: 12000 },
    { date: '2024-01-21', users: 12345 },
  ],
  engagement: {
    daily: [
      { date: '2024-01-18', activeUsers: 5000, sessions: 7500 },
      { date: '2024-01-19', activeUsers: 5200, sessions: 7800 },
      { date: '2024-01-20', activeUsers: 4800, sessions: 7200 },
    ],
  },
  demographics: {
    ageGroups: [
      { range: '18-24', percentage: 15 },
      { range: '25-34', percentage: 35 },
      { range: '35-44', percentage: 28 },
      { range: '45-54', percentage: 15 },
      { range: '55+', percentage: 7 },
    ],
  },
};

export const mockSettings = {
  siteName: 'AI Fitness Coach',
  supportEmail: 'support@ai-fitness-coach.com',
  sessionTimeout: 30,
  requireMFA: true,
  emailNotifications: true,
  slackNotifications: false,
  maintenanceMode: false,
};

export const mockAdminUser = {
  uid: 'admin-uid',
  email: 'admin@test.com',
  displayName: 'Test Admin',
  role: 'super_admin' as const,
  photoURL: null,
};

// =============================================================================
// Request Handlers
// =============================================================================

export const userHandlers = [
  // Get all users with pagination and filtering
  http.get('/api/users', ({ request }) => {
    const url = new URL(request.url);
    const page = parseInt(url.searchParams.get('page') || '1');
    const pageSize = parseInt(url.searchParams.get('pageSize') || '10');
    const search = url.searchParams.get('search') || '';
    const status = url.searchParams.get('status') || 'all';

    let filteredUsers = [...mockUsers];

    if (search) {
      filteredUsers = filteredUsers.filter(
        (u) =>
          u.name.toLowerCase().includes(search.toLowerCase()) ||
          u.email.toLowerCase().includes(search.toLowerCase())
      );
    }

    if (status !== 'all') {
      filteredUsers = filteredUsers.filter((u) => u.status === status);
    }

    const startIndex = (page - 1) * pageSize;
    const paginatedUsers = filteredUsers.slice(startIndex, startIndex + pageSize);

    return HttpResponse.json({
      users: paginatedUsers,
      total: filteredUsers.length,
      page,
      pageSize,
      totalPages: Math.ceil(filteredUsers.length / pageSize),
    });
  }),

  // Get single user
  http.get('/api/users/:userId', ({ params }) => {
    const user = mockUsers.find((u) => u.id === params.userId);
    if (!user) {
      return HttpResponse.json({ error: 'User not found' }, { status: 404 });
    }
    return HttpResponse.json(user);
  }),

  // Update user
  http.put('/api/users/:userId', async ({ params, request }) => {
    const body = await request.json();
    const userIndex = mockUsers.findIndex((u) => u.id === params.userId);
    if (userIndex === -1) {
      return HttpResponse.json({ error: 'User not found' }, { status: 404 });
    }
    return HttpResponse.json({ ...mockUsers[userIndex], ...body, updated: true });
  }),

  // Delete user
  http.delete('/api/users/:userId', ({ params }) => {
    const user = mockUsers.find((u) => u.id === params.userId);
    if (!user) {
      return HttpResponse.json({ error: 'User not found' }, { status: 404 });
    }
    return HttpResponse.json({ success: true, deletedId: params.userId });
  }),
];

export const promptHandlers = [
  // Get all prompts
  http.get('/api/prompts', ({ request }) => {
    const url = new URL(request.url);
    const category = url.searchParams.get('category') || 'all';
    const search = url.searchParams.get('search') || '';

    let filteredPrompts = [...mockPrompts];

    if (category !== 'all') {
      filteredPrompts = filteredPrompts.filter((p) => p.category === category);
    }

    if (search) {
      filteredPrompts = filteredPrompts.filter(
        (p) =>
          p.name.toLowerCase().includes(search.toLowerCase()) ||
          p.description.toLowerCase().includes(search.toLowerCase())
      );
    }

    return HttpResponse.json({ prompts: filteredPrompts });
  }),

  // Get single prompt
  http.get('/api/prompts/:promptId', ({ params }) => {
    const prompt = mockPrompts.find((p) => p.id === params.promptId);
    if (!prompt) {
      return HttpResponse.json({ error: 'Prompt not found' }, { status: 404 });
    }
    return HttpResponse.json(prompt);
  }),

  // Create prompt
  http.post('/api/prompts', async ({ request }) => {
    const body = await request.json();
    const newPrompt = {
      id: `prompt-${Date.now()}`,
      ...body,
      version: '1.0',
      lastUpdated: new Date().toISOString().split('T')[0],
    };
    return HttpResponse.json(newPrompt, { status: 201 });
  }),

  // Update prompt
  http.put('/api/prompts/:promptId', async ({ params, request }) => {
    const body = await request.json();
    const prompt = mockPrompts.find((p) => p.id === params.promptId);
    if (!prompt) {
      return HttpResponse.json({ error: 'Prompt not found' }, { status: 404 });
    }
    return HttpResponse.json({
      ...prompt,
      ...body,
      lastUpdated: new Date().toISOString().split('T')[0],
    });
  }),

  // Delete prompt
  http.delete('/api/prompts/:promptId', ({ params }) => {
    const prompt = mockPrompts.find((p) => p.id === params.promptId);
    if (!prompt) {
      return HttpResponse.json({ error: 'Prompt not found' }, { status: 404 });
    }
    return HttpResponse.json({ success: true });
  }),
];

export const analyticsHandlers = [
  http.get('/api/analytics', ({ request }) => {
    const url = new URL(request.url);
    const range = url.searchParams.get('range') || '30d';

    return HttpResponse.json({
      range,
      ...mockAnalytics,
    });
  }),

  http.get('/api/analytics/users', () => {
    return HttpResponse.json({
      growth: mockAnalytics.userGrowth,
      demographics: mockAnalytics.demographics,
    });
  }),

  http.get('/api/analytics/engagement', () => {
    return HttpResponse.json(mockAnalytics.engagement);
  }),
];

export const settingsHandlers = [
  http.get('/api/settings', () => {
    return HttpResponse.json(mockSettings);
  }),

  http.put('/api/settings', async ({ request }) => {
    const body = await request.json();
    return HttpResponse.json({ ...mockSettings, ...body, updated: true });
  }),
];

export const authHandlers = [
  http.post('/api/auth/login', async ({ request }) => {
    const body = (await request.json()) as { email: string; password: string };

    if (body.email === 'admin@test.com' && body.password === 'password123') {
      return HttpResponse.json({
        user: mockAdminUser,
        token: 'mock-jwt-token',
      });
    }

    if (body.email === 'user@test.com' && body.password === 'password123') {
      return HttpResponse.json({
        user: { ...mockAdminUser, role: 'admin', email: 'user@test.com' },
        token: 'mock-jwt-token-user',
      });
    }

    return HttpResponse.json({ error: 'Invalid credentials' }, { status: 401 });
  }),

  http.post('/api/auth/logout', () => {
    return HttpResponse.json({ success: true });
  }),

  http.get('/api/auth/me', () => {
    return HttpResponse.json(mockAdminUser);
  }),
];

// Combine all handlers
export const handlers = [
  ...userHandlers,
  ...promptHandlers,
  ...analyticsHandlers,
  ...settingsHandlers,
  ...authHandlers,
];
