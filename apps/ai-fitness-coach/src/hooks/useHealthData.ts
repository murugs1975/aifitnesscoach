import { useQuery } from '@tanstack/react-query';
import { healthDataService } from '@/services/health-data-service';
import type { HealthDataPeriod, HealthMetricType, PaginationParams } from '@/types/health-data';

export function useHealthSummary(userId: string | null, period?: string, date?: string) {
  return useQuery({
    queryKey: ['health-summary', userId, period, date],
    queryFn: () => healthDataService.getUserSummary(userId!, period, date),
    enabled: !!userId,
    staleTime: 60 * 1000,
  });
}

/** User-accessible hook — calls health-service directly (no admin role needed). */
export function useMyHealthSummary(userId: string | null, period?: string, date?: string) {
  return useQuery({
    queryKey: ['my-health-summary', userId, period, date],
    queryFn: () => healthDataService.getMyHealthSummary(userId!, period, date),
    enabled: !!userId,
    staleTime: 60 * 1000,
  });
}

export function useHealthTrends(
  userId: string | null,
  metricType: HealthMetricType,
  period?: HealthDataPeriod,
  aggregation?: string,
) {
  return useQuery({
    queryKey: ['health-trends', userId, metricType, period, aggregation],
    queryFn: () => healthDataService.getUserTrends(userId!, metricType, period, aggregation),
    enabled: !!userId,
    staleTime: 2 * 60 * 1000,
  });
}

export function useDataOverview() {
  return useQuery({
    queryKey: ['health-data-overview'],
    queryFn: () => healthDataService.getDataOverview(),
    staleTime: 5 * 60 * 1000,
  });
}

export function useUserDataSummary(userId: string | null) {
  return useQuery({
    queryKey: ['user-data-summary', userId],
    queryFn: () => healthDataService.getUserDataSummary(userId!),
    enabled: !!userId,
    staleTime: 30 * 1000,
  });
}

export function useDailyActivity(userId: string | null, params?: PaginationParams) {
  return useQuery({
    queryKey: ['daily-activity', userId, params],
    queryFn: () => healthDataService.getDailyActivity(userId!, params),
    enabled: !!userId,
    staleTime: 2 * 60 * 1000,
  });
}

export function useSleepDaily(userId: string | null, params?: PaginationParams) {
  return useQuery({
    queryKey: ['sleep-daily', userId, params],
    queryFn: () => healthDataService.getSleepDaily(userId!, params),
    enabled: !!userId,
    staleTime: 2 * 60 * 1000,
  });
}

export function useHeartrateDailyAvg(userId: string | null) {
  return useQuery({
    queryKey: ['heartrate-daily-avg', userId],
    queryFn: () => healthDataService.getHeartrateDailyAvg(userId!),
    enabled: !!userId,
    staleTime: 2 * 60 * 1000,
  });
}

export function useHeartrate(userId: string | null, params?: PaginationParams) {
  return useQuery({
    queryKey: ['heartrate', userId, params],
    queryFn: () => healthDataService.getHeartrate(userId!, params),
    enabled: !!userId,
    staleTime: 2 * 60 * 1000,
  });
}

export function useWeightLog(userId: string | null, params?: PaginationParams) {
  return useQuery({
    queryKey: ['weight-log', userId, params],
    queryFn: () => healthDataService.getWeight(userId!, params),
    enabled: !!userId,
    staleTime: 2 * 60 * 1000,
  });
}
