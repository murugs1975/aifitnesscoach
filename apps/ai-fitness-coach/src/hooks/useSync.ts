import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { syncService } from '@/services/sync-service';
import type { SyncConfig, LinkDeviceRequest, SyncRecordsResponse } from '@/services/sync-service';

export function useUserSyncDevices(userId: string | undefined) {
  return useQuery({
    queryKey: ['sync-devices', userId],
    queryFn: () => syncService.getUserDevices(userId!),
    enabled: !!userId,
    staleTime: 30 * 1000,
  });
}

export function useGetOAuthUrl() {
  return useMutation({
    mutationFn: ({ userId, provider }: { userId: string; provider: string }) =>
      syncService.getOAuthUrl(userId, provider),
  });
}

export function useConnectDevice() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ userId, data }: { userId: string; data: LinkDeviceRequest }) =>
      syncService.connectDevice(userId, data),
    onSuccess: (_, { userId }) => {
      queryClient.invalidateQueries({ queryKey: ['sync-devices', userId] });
    },
  });
}

export function useDisconnectDevice() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ userId, deviceId }: { userId: string; deviceId: string }) =>
      syncService.disconnectDevice(userId, deviceId),
    onSuccess: (_, { userId }) => {
      queryClient.invalidateQueries({ queryKey: ['sync-devices', userId] });
    },
  });
}

export function useUpdateSyncConfig() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({
      userId,
      deviceId,
      config,
    }: {
      userId: string;
      deviceId: string;
      config: SyncConfig;
    }) => syncService.updateSyncConfig(userId, deviceId, config),
    onSuccess: (_, { userId }) => {
      queryClient.invalidateQueries({ queryKey: ['sync-devices', userId] });
    },
  });
}

export function useTriggerSync() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ userId, deviceId }: { userId: string; deviceId: string }) =>
      syncService.triggerSyncNow(userId, deviceId),
    onSuccess: (_, { userId }) => {
      queryClient.invalidateQueries({ queryKey: ['sync-devices', userId] });
      queryClient.invalidateQueries({ queryKey: ['sync-history'] });
    },
  });
}

export function useSyncHistory(userId: string | undefined, deviceId: string | null) {
  return useQuery({
    queryKey: ['sync-history', userId, deviceId],
    queryFn: () => syncService.getSyncHistory(userId!, deviceId!, 20),
    enabled: !!userId && !!deviceId,
    staleTime: 15 * 1000,
  });
}

export function useSyncRecords(userId: string | undefined, syncId: string | null) {
  return useQuery<SyncRecordsResponse>({
    queryKey: ['sync-records', userId, syncId],
    queryFn: () => syncService.getSyncRecords(userId!, syncId!),
    enabled: !!userId && !!syncId,
    staleTime: 5 * 60 * 1000,
  });
}
