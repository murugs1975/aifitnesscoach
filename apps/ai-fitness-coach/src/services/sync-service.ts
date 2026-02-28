import { apiClient } from './api-client';

// ── Types ──────────────────────────────────────────────────

export interface DeviceWithSync {
  id: string;
  userId: string;
  provider: string;
  providerUserId: string;
  scopes: string[];
  isActive: boolean;
  lastSyncAt: string | null;
  createdAt: string;
  updatedAt: string;
  // Sync config
  syncEnabled: boolean;
  syncFrequency: string;
  customCron: string | null;
  connectionStatus: 'disconnected' | 'connected' | 'error';
  lastSyncStatus: string | null;
  lastSyncError: string | null;
  nextSyncAt: string | null;
  hasApiCredentials: boolean;
}

export interface SyncConfig {
  syncEnabled?: boolean;
  syncFrequency?: '1h' | '6h' | '12h' | '24h' | 'custom';
  customCron?: string;
}

export interface ManualCredentials {
  apiBaseUrl?: string;
  clientId?: string;
  clientSecret?: string;
  apiKey?: string;
}

export interface LinkDeviceRequest {
  provider: 'fitbit' | 'apple_health' | 'google_fit';
  authorizationCode: string;
  redirectUri?: string;
}

export interface SyncHistoryEntry {
  syncId: string;
  platform: string;
  status: string;
  metricsSynced: number;
  startedAt: string | null;
  completedAt: string | null;
  error: string | null;
}

// ── Service ────────────────────────────────────────────────

export const syncService = {
  async getUserDevices(userId: string): Promise<DeviceWithSync[]> {
    return apiClient.get(`/users/${userId}/devices`);
  },

  async connectDevice(userId: string, data: LinkDeviceRequest): Promise<DeviceWithSync> {
    return apiClient.post(`/users/${userId}/devices`, data);
  },

  async disconnectDevice(userId: string, deviceId: string): Promise<void> {
    return apiClient.delete(`/users/${userId}/devices/${deviceId}`);
  },

  async updateSyncConfig(userId: string, deviceId: string, config: SyncConfig): Promise<DeviceWithSync> {
    return apiClient.put(`/users/${userId}/devices/${deviceId}/sync-config`, config);
  },

  async setManualCredentials(userId: string, deviceId: string, creds: ManualCredentials): Promise<DeviceWithSync> {
    return apiClient.post(`/users/${userId}/devices/${deviceId}/credentials`, creds);
  },

  async triggerSyncNow(userId: string, deviceId: string): Promise<SyncHistoryEntry> {
    return apiClient.post(`/users/${userId}/devices/${deviceId}/sync-now`);
  },

  async getSyncHistory(userId: string, deviceId: string, limit = 10): Promise<SyncHistoryEntry[]> {
    return apiClient.get(`/users/${userId}/devices/${deviceId}/sync-history`, {
      params: { limit },
    });
  },
};
