import type {
  IngestionSource,
  CreateIngestionSourceDto,
  UpdateIngestionSourceDto,
  DeviceType,
  CreateDeviceTypeDto,
  UpdateDeviceTypeDto,
  UserDeviceLink,
  CreateUserDeviceDto,
  DataOverview,
  UserDataSummary,
  SyncStartedResult,
  PaginatedIngestionJobs,
  IngestionJobDetail,
  StagingStats,
  StagingCleanupResult,
  StaleJobCleanupResult,
  PaginatedStagingRows,
  SyncMetadata,
  PerAdapterDetail,
  SyncStep,
  CurrentFileInfo,
} from '@/types/device';
import { apiClient } from './api-client';

/**
 * Normalize sync_metadata JSONB content from backend snake_case to frontend camelCase.
 * Also handles empty objects and missing fields gracefully.
 */
function normalizeSyncMetadata(raw: any): SyncMetadata | null {
  if (!raw || typeof raw !== 'object' || Object.keys(raw).length === 0) {
    return null;
  }

  const steps: SyncStep[] = (raw.steps ?? []).map((s: any) => ({
    label: s.label ?? '',
    status: s.status ?? 'success',
    detail: s.detail,
    timestamp: s.timestamp ?? '',
  }));

  const adapters: PerAdapterDetail[] = (raw.adapters ?? []).map((a: any) => ({
    deviceType: a.device_type ?? a.deviceType ?? '',
    folderPath: a.folder_path ?? a.folderPath ?? '',
    csvFiles: a.csv_files ?? a.csvFiles ?? {},
    rowsStaged: a.rows_staged ?? a.rowsStaged,
    rowsTransformed: a.rows_transformed ?? a.rowsTransformed,
    rowsIngested: a.rows_ingested ?? a.rowsIngested,
  }));

  const currentFile: any = raw.current_file ?? raw.currentFile;
  const normalizedCurrentFile: CurrentFileInfo | null = currentFile
    ? {
        deviceType: currentFile.device_type ?? currentFile.deviceType ?? '',
        tableTarget: currentFile.table_target ?? currentFile.tableTarget ?? '',
        files: currentFile.files,
        phase: currentFile.phase,
      }
    : null;

  return {
    basePath: raw.base_path ?? raw.basePath ?? '',
    storageType: raw.storage_type ?? raw.storageType ?? '',
    currentPhase: raw.current_phase ?? raw.currentPhase,
    currentFile: normalizedCurrentFile,
    detectedFolders: raw.detected_folders ?? raw.detectedFolders ?? [],
    unrecognizedFolders: raw.unrecognized_folders ?? raw.unrecognizedFolders ?? [],
    adapters,
    steps,
  };
}

/** Apply syncMetadata normalization to a single job object. */
function normalizeJob<T extends { syncMetadata?: any }>(job: T): T {
  return {
    ...job,
    syncMetadata: normalizeSyncMetadata(job.syncMetadata),
  };
}

export const deviceService = {
  // ── Ingestion Sources ──────────────────────────────────

  async getSources(isActive?: boolean): Promise<IngestionSource[]> {
    const params = isActive !== undefined ? { is_active: isActive } : undefined;
    return apiClient.get('/device/sources', { params });
  },

  async getSource(sourceId: number): Promise<IngestionSource> {
    return apiClient.get(`/device/sources/${sourceId}`);
  },

  async createSource(data: CreateIngestionSourceDto): Promise<IngestionSource> {
    return apiClient.post('/device/sources', data);
  },

  async updateSource(sourceId: number, data: UpdateIngestionSourceDto): Promise<IngestionSource> {
    return apiClient.put(`/device/sources/${sourceId}`, data);
  },

  async deleteSource(sourceId: number): Promise<void> {
    return apiClient.delete(`/device/sources/${sourceId}`);
  },

  // ── Device Types ───────────────────────────────────────

  async getDeviceTypes(): Promise<DeviceType[]> {
    return apiClient.get('/device/types');
  },

  async getDeviceType(deviceTypeId: number): Promise<DeviceType> {
    return apiClient.get(`/device/types/${deviceTypeId}`);
  },

  async createDeviceType(data: CreateDeviceTypeDto): Promise<DeviceType> {
    return apiClient.post('/device/types', data);
  },

  async updateDeviceType(deviceTypeId: number, data: UpdateDeviceTypeDto): Promise<DeviceType> {
    return apiClient.put(`/device/types/${deviceTypeId}`, data);
  },

  async deleteDeviceType(deviceTypeId: number): Promise<void> {
    return apiClient.delete(`/device/types/${deviceTypeId}`);
  },

  // ── User Devices ───────────────────────────────────────

  async getUserDevices(userId: string): Promise<UserDeviceLink[]> {
    return apiClient.get(`/device/users/${userId}/devices`);
  },

  async createUserDevice(userId: string, data: CreateUserDeviceDto): Promise<UserDeviceLink> {
    return apiClient.post(`/device/users/${userId}/devices`, data);
  },

  // ── Data Overview ──────────────────────────────────────

  async getDataOverview(): Promise<DataOverview> {
    return apiClient.get('/device/overview');
  },

  async getUserDataSummary(userId: string): Promise<UserDataSummary> {
    return apiClient.get(`/device/overview/users/${userId}`);
  },

  // ── Sync / Ingestion ────────────────────────────────────

  async syncSource(data: { sourceId: number; userId?: string }): Promise<SyncStartedResult> {
    return apiClient.post('/device/sync', data);
  },

  // ── Ingestion Jobs ──────────────────────────────────────

  async getJobs(params?: {
    source_id?: number;
    status?: string;
    page?: number;
    limit?: number;
  }): Promise<PaginatedIngestionJobs> {
    const raw: any = await apiClient.get('/device/jobs', { params });
    return {
      ...raw,
      items: (raw.items ?? []).map(normalizeJob),
    };
  },

  async getJob(jobId: number): Promise<IngestionJobDetail> {
    const raw: any = await apiClient.get(`/device/jobs/${jobId}`);
    return normalizeJob(raw);
  },

  async cleanupStaleJobs(staleThresholdMinutes: number): Promise<StaleJobCleanupResult> {
    return apiClient.post('/device/jobs/cleanup-stale', {
      staleThresholdMinutes,
    });
  },

  // ── Staging Data ──────────────────────────────────────────

  async getStagingStats(): Promise<StagingStats> {
    return apiClient.get('/device/staging/stats');
  },

  async cleanupStaging(daysOlderThan: number = 30): Promise<StagingCleanupResult> {
    return apiClient.post('/device/staging/cleanup', { daysOlderThan });
  },

  async getStagingRows(jobId: number, params?: {
    page?: number;
    limit?: number;
  }): Promise<PaginatedStagingRows> {
    return apiClient.get(`/device/staging/${jobId}`, { params });
  },
};
