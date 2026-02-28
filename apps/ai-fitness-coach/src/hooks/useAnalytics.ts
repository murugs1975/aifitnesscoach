import { useQuery } from '@tanstack/react-query';
import { analyticsService } from '@/services/analytics-service';
import type { AnalyticsQueryParams } from '@/types/analytics';

export function useDashboardStats() {
  return useQuery({
    queryKey: ['dashboard-stats'],
    queryFn: () => analyticsService.getDashboardStats(),
    staleTime: 5 * 60 * 1000,
  });
}

export function useTimeSeries(params?: AnalyticsQueryParams) {
  return useQuery({
    queryKey: ['analytics-timeseries', params],
    queryFn: () => analyticsService.getTimeSeries(params),
    staleTime: 5 * 60 * 1000,
  });
}

export function useSystemHealth(enabled = true) {
  return useQuery({
    queryKey: ['system-health'],
    queryFn: () => analyticsService.getSystemHealth(),
    staleTime: 30 * 1000,
    refetchInterval: enabled ? 30 * 1000 : false,
  });
}
