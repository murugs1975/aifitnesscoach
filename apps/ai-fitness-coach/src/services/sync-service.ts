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

export interface SyncTableRecords {
  tableName: string;
  displayName: string;
  insertedCount: number;
  updatedCount: number;
  insertedRows: Record<string, any>[];
  updatedRows: Record<string, any>[];
  insertedTruncated: boolean;
  updatedTruncated: boolean;
  allCount: number;
  allRows: Record<string, any>[];
  allTruncated: boolean;
}

export interface SyncTimingOp {
  activity?: number;   // ms
  sleep?: number;      // ms
  heartrate?: number;  // ms
  weight?: number;     // ms
}

export interface SyncTimingDate {
  date: string;
  ops: SyncTimingOp;
  api_rows?: Record<string, number>;
  total_ms: number;
}

export interface SyncTiming {
  total_s: number;
  sleep_batch_ms?: number;
  dates: SyncTimingDate[];
}

export interface SyncRecordsResponse {
  syncId: string;
  userId: string;
  platform: string;
  startedAt: string | null;
  completedAt: string | null;
  tables: SyncTableRecords[];
  timing: SyncTiming | null;
}

// ── Snake → camelCase mappers ───────────────────────────────
// The user-service returns snake_case JSON; we normalise here
// so the rest of the app can use camelCase properties.

function mapDevice(raw: any): DeviceWithSync {
  return {
    id: raw.id,
    userId: raw.user_id,
    provider: raw.provider,
    providerUserId: raw.provider_user_id,
    scopes: raw.scopes ?? [],
    isActive: raw.is_active,
    lastSyncAt: raw.last_sync_at ?? null,
    createdAt: raw.created_at,
    updatedAt: raw.updated_at,
    syncEnabled: raw.sync_enabled ?? false,
    syncFrequency: raw.sync_frequency ?? '24h',
    customCron: raw.custom_cron ?? null,
    connectionStatus: raw.connection_status ?? 'disconnected',
    lastSyncStatus: raw.last_sync_status ?? null,
    lastSyncError: raw.last_sync_error ?? null,
    nextSyncAt: raw.next_sync_at ?? null,
    hasApiCredentials: raw.has_api_credentials ?? false,
  };
}

function mapHistoryEntry(raw: any): SyncHistoryEntry {
  return {
    syncId: raw.sync_id ?? raw.syncId,
    platform: raw.platform,
    status: raw.status,
    metricsSynced: raw.metrics_synced ?? raw.metricsSynced ?? 0,
    startedAt: raw.started_at ?? raw.startedAt ?? null,
    completedAt: raw.completed_at ?? raw.completedAt ?? null,
    error: raw.error ?? null,
  };
}

// ── Service ────────────────────────────────────────────────

export const syncService = {
  async getUserDevices(userId: string): Promise<DeviceWithSync[]> {
    const raw: any[] = await apiClient.get(`/users/${userId}/devices`);
    return raw.map(mapDevice);
  },

  async getOAuthUrl(userId: string, provider: string): Promise<{ authorizationUrl: string }> {
    return apiClient.get(`/health/${userId}/oauth/${provider}/authorize`);
  },

  async connectDevice(userId: string, data: LinkDeviceRequest): Promise<DeviceWithSync> {
    const raw = await apiClient.post(`/users/${userId}/devices`, data);
    return mapDevice(raw);
  },

  async disconnectDevice(userId: string, deviceId: string): Promise<void> {
    return apiClient.delete(`/users/${userId}/devices/${deviceId}`);
  },

  async updateSyncConfig(userId: string, deviceId: string, config: SyncConfig): Promise<DeviceWithSync> {
    // Convert camelCase to snake_case — backend Pydantic model expects snake_case keys
    const payload: Record<string, any> = {};
    if (config.syncEnabled !== undefined) payload.sync_enabled = config.syncEnabled;
    if (config.syncFrequency !== undefined) payload.sync_frequency = config.syncFrequency;
    if (config.customCron !== undefined) payload.custom_cron = config.customCron;
    const raw = await apiClient.put(`/users/${userId}/devices/${deviceId}/sync-config`, payload);
    return mapDevice(raw);
  },

  async triggerSyncNow(userId: string, deviceId: string): Promise<SyncHistoryEntry> {
    const raw = await apiClient.post(`/users/${userId}/devices/${deviceId}/sync-now`);
    return mapHistoryEntry(raw);
  },

  async getSyncHistory(userId: string, deviceId: string, limit = 10): Promise<SyncHistoryEntry[]> {
    const raw: any[] = await apiClient.get(`/users/${userId}/devices/${deviceId}/sync-history`, {
      params: { limit },
    });
    return raw.map(mapHistoryEntry);
  },

  async getSyncRecords(userId: string, syncId: string): Promise<SyncRecordsResponse> {
    const raw: any = await apiClient.get(`/health/${userId}/sync/${syncId}/records`);
    return {
      syncId: raw.sync_id ?? raw.syncId,
      userId: raw.user_id ?? raw.userId,
      platform: raw.platform,
      startedAt: raw.started_at ?? raw.startedAt ?? null,
      completedAt: raw.completed_at ?? raw.completedAt ?? null,
      tables: (raw.tables ?? []).map((t: any) => ({
        tableName: t.table_name ?? t.tableName,
        displayName: t.display_name ?? t.displayName,
        insertedCount: t.inserted_count ?? t.insertedCount ?? 0,
        updatedCount: t.updated_count ?? t.updatedCount ?? 0,
        insertedRows: t.inserted_rows ?? t.insertedRows ?? [],
        updatedRows: t.updated_rows ?? t.updatedRows ?? [],
        insertedTruncated: t.inserted_truncated ?? t.insertedTruncated ?? false,
        updatedTruncated: t.updated_truncated ?? t.updatedTruncated ?? false,
        allCount: t.all_count ?? t.allCount ?? 0,
        allRows: t.all_rows ?? t.allRows ?? [],
        allTruncated: t.all_truncated ?? t.allTruncated ?? false,
      })),
      timing: raw.timing ?? null,
    };
  },
};
