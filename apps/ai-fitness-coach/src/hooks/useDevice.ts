import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { deviceService } from '@/services/device-service';
import type {
  CreateIngestionSourceDto,
  UpdateIngestionSourceDto,
  CreateDeviceTypeDto,
  UpdateDeviceTypeDto,
  CreateUserDeviceDto,
} from '@/types/device';

// ── Ingestion Sources ──────────────────────────────────

export function useIngestionSources(isActive?: boolean) {
  return useQuery({
    queryKey: ['device-sources', isActive],
    queryFn: () => deviceService.getSources(isActive),
    staleTime: 2 * 60 * 1000,
  });
}

export function useCreateIngestionSource() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: CreateIngestionSourceDto) => deviceService.createSource(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['device-sources'] });
    },
  });
}

export function useUpdateIngestionSource() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: number; data: UpdateIngestionSourceDto }) =>
      deviceService.updateSource(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['device-sources'] });
    },
  });
}

export function useDeleteIngestionSource() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: number) => deviceService.deleteSource(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['device-sources'] });
    },
  });
}

// ── Device Types ───────────────────────────────────────

export function useDeviceTypes() {
  return useQuery({
    queryKey: ['device-types'],
    queryFn: () => deviceService.getDeviceTypes(),
    staleTime: 2 * 60 * 1000,
  });
}

export function useCreateDeviceType() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: CreateDeviceTypeDto) => deviceService.createDeviceType(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['device-types'] });
    },
  });
}

export function useUpdateDeviceType() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: number; data: UpdateDeviceTypeDto }) =>
      deviceService.updateDeviceType(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['device-types'] });
    },
  });
}

export function useDeleteDeviceType() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id: number) => deviceService.deleteDeviceType(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['device-types'] });
    },
  });
}

// ── User Devices ───────────────────────────────────────

export function useUserDevices(userId: string) {
  return useQuery({
    queryKey: ['device-user-devices', userId],
    queryFn: () => deviceService.getUserDevices(userId),
    enabled: !!userId,
    staleTime: 2 * 60 * 1000,
  });
}

export function useCreateUserDevice() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ userId, data }: { userId: string; data: CreateUserDeviceDto }) =>
      deviceService.createUserDevice(userId, data),
    onSuccess: (_, { userId }) => {
      queryClient.invalidateQueries({ queryKey: ['device-user-devices', userId] });
    },
  });
}

// ── Data Overview ──────────────────────────────────────

export function useDataOverview() {
  return useQuery({
    queryKey: ['device-overview'],
    queryFn: () => deviceService.getDataOverview(),
    staleTime: 30 * 1000,
  });
}

export function useUserDataSummary(userId: string) {
  return useQuery({
    queryKey: ['device-user-summary', userId],
    queryFn: () => deviceService.getUserDataSummary(userId),
    enabled: !!userId,
    staleTime: 30 * 1000,
  });
}

// ── Sync / Ingestion ──────────────────────────────────────

export function useSyncSource() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: { sourceId: number; userId?: string }) =>
      deviceService.syncSource(data),
    onMutate: () => {
      // Immediately invalidate so the Sync History tab picks up the new running job
      queryClient.invalidateQueries({ queryKey: ['ingestion-jobs'] });
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['ingestion-jobs'] });
    },
    onError: () => {
      // Even on error, refresh jobs list so any created job is visible
      queryClient.invalidateQueries({ queryKey: ['ingestion-jobs'] });
    },
  });
}

// ── Ingestion Jobs ──────────────────────────────────────

export function useIngestionJobs(params?: {
  source_id?: number;
  status?: string;
  page?: number;
  limit?: number;
}) {
  return useQuery({
    queryKey: ['ingestion-jobs', params],
    queryFn: () => deviceService.getJobs(params),
    staleTime: 5 * 1000,
    // Auto-poll every 3 seconds when there are running jobs in the results
    refetchInterval: (query) => {
      const data = query.state.data;
      const hasRunning = data?.items?.some((j) => j.status === 'running');
      return hasRunning ? 3000 : false;
    },
  });
}

export function useIngestionJob(jobId: number | null) {
  return useQuery({
    queryKey: ['ingestion-job', jobId],
    queryFn: () => deviceService.getJob(jobId!),
    enabled: jobId !== null,
    staleTime: 5 * 1000,
    // Auto-poll every 3 seconds for a running job detail
    refetchInterval: (query) => {
      const data = query.state.data;
      return data && data.status === 'running' ? 3000 : false;
    },
  });
}

export function useCleanupStaleJobs() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (staleThresholdMinutes: number) =>
      deviceService.cleanupStaleJobs(staleThresholdMinutes),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['ingestion-jobs'] });
    },
  });
}

// ── Staging Data ──────────────────────────────────────────

export function useStagingStats() {
  return useQuery({
    queryKey: ['staging-stats'],
    queryFn: () => deviceService.getStagingStats(),
    staleTime: 30 * 1000,
  });
}

export function useCleanupStaging() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (daysOlderThan: number) => deviceService.cleanupStaging(daysOlderThan),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['staging-stats'] });
    },
  });
}

export function useStagingRows(jobId: number | null, params?: { page?: number; limit?: number }) {
  return useQuery({
    queryKey: ['staging-rows', jobId, params],
    queryFn: () => deviceService.getStagingRows(jobId!, params),
    enabled: jobId !== null,
    staleTime: 30 * 1000,
  });
}
