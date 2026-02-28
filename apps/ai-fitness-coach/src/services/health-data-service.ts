import { apiClient } from './api-client';
import type {
  HealthSummary,
  TrendResponse,
  DataOverview,
  UserDataSummary,
  DailyActivity,
  SleepDaily,
  HeartrateRecord,
  WeightLogRecord,
  HeartrateDailyAvg,
  PaginatedResponse,
  HealthDataPeriod,
  HealthMetricType,
  PaginationParams,
} from '@/types/health-data';

export const healthDataService = {
  async getUserSummary(
    userId: string,
    period?: string,
    date?: string,
  ): Promise<HealthSummary> {
    const params: Record<string, string> = {};
    if (period) params.period = period;
    if (date) params.date = date;
    return apiClient.get(`/admin/health-data/${userId}/summary`, { params });
  },

  /** User-accessible endpoint (no admin role required). */
  async getMyHealthSummary(
    userId: string,
    period?: string,
    date?: string,
  ): Promise<HealthSummary> {
    const params: Record<string, string> = {};
    if (period) params.period = period;
    if (date) params.date = date;
    return apiClient.get(`/health/${userId}/summary`, { params });
  },

  async getUserTrends(
    userId: string,
    metricType: HealthMetricType,
    period?: HealthDataPeriod,
    aggregation?: string,
  ): Promise<TrendResponse> {
    const params: Record<string, string> = { metric_type: metricType };
    if (period) params.period = period;
    if (aggregation) params.aggregation = aggregation;
    return apiClient.get(`/admin/health-data/${userId}/trends`, { params });
  },

  async getDataOverview(): Promise<DataOverview> {
    return apiClient.get('/admin/health-data/overview');
  },

  async getUserDataSummary(userId: string): Promise<UserDataSummary> {
    return apiClient.get(`/admin/health-data/${userId}/data-summary`);
  },

  async getDailyActivity(
    userId: string,
    params?: PaginationParams,
  ): Promise<PaginatedResponse<DailyActivity>> {
    return apiClient.get(`/admin/health-data/${userId}/daily-activity`, {
      params: { page: params?.page ?? 1, limit: params?.limit ?? 20, start_date: params?.startDate, end_date: params?.endDate },
    });
  },

  async getSleepDaily(
    userId: string,
    params?: PaginationParams,
  ): Promise<PaginatedResponse<SleepDaily>> {
    return apiClient.get(`/admin/health-data/${userId}/sleep`, {
      params: { page: params?.page ?? 1, limit: params?.limit ?? 20, start_date: params?.startDate, end_date: params?.endDate },
    });
  },

  async getHeartrate(
    userId: string,
    params?: PaginationParams,
  ): Promise<PaginatedResponse<HeartrateRecord>> {
    return apiClient.get(`/admin/health-data/${userId}/heartrate`, {
      params: { page: params?.page ?? 1, limit: params?.limit ?? 20, start_date: params?.startDate, end_date: params?.endDate },
    });
  },

  async getHeartrateDailyAvg(
    userId: string,
    startDate?: string,
    endDate?: string,
  ): Promise<HeartrateDailyAvg[]> {
    const params: Record<string, string> = {};
    if (startDate) params.start_date = startDate;
    if (endDate) params.end_date = endDate;
    return apiClient.get(`/admin/health-data/${userId}/heartrate-daily`, { params });
  },

  async getWeight(
    userId: string,
    params?: PaginationParams,
  ): Promise<PaginatedResponse<WeightLogRecord>> {
    return apiClient.get(`/admin/health-data/${userId}/weight`, {
      params: { page: params?.page ?? 1, limit: params?.limit ?? 20, start_date: params?.startDate, end_date: params?.endDate },
    });
  },
};
