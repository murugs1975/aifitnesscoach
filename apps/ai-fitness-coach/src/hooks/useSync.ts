import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { syncService } from '@/services/sync-service';
import type { SyncConfig, ManualCredentials, LinkDeviceRequest } from '@/services/sync-service';

export function useUserSyncDevices(userId: string | undefined) {
  return useQuery({
    queryKey: ['sync-devices', userId],
    queryFn: () => syncService.getUserDevices(userId!),
    enabled: !!userId,
    staleTime: 30 * 1000,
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

export function useSetManualCredentials() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({
      userId,
      deviceId,
      creds,
    }: {
      userId: string;
      deviceId: string;
      creds: ManualCredentials;
    }) => syncService.setManualCredentials(userId, deviceId, creds),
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
