import { apiClient } from './api-client';
import type {
  DashboardStats,
  TimeSeriesResponse,
  AnalyticsQueryParams,
  SystemHealthResponse,
} from '@/types/analytics';

export const analyticsService = {
  async getDashboardStats(): Promise<DashboardStats> {
    return apiClient.get('/admin/analytics/overview');
  },

  async getTimeSeries(params?: AnalyticsQueryParams): Promise<TimeSeriesResponse> {
    const period = params?.dateRange ?? '30d';
    return apiClient.get('/admin/analytics/data', { params: { period } });
  },

  async getSystemHealth(): Promise<SystemHealthResponse> {
    return apiClient.get('/admin/system/health/detailed');
  },
};
