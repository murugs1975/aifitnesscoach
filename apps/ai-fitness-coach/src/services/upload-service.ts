import { apiClient } from './api-client';

export interface SignedUrlRequest {
  deviceType: 'Fitbit' | 'AppleWatch' | 'Garmin';
  fileName: string;
}

export interface SignedUrlResponse {
  uploadUrl: string;
  gcsPath: string;
  expiresInSeconds: number;
}

export interface TriggerIngestionResponse {
  jobId: number;
  status: string;
}

export interface UploadHistoryItem {
  jobId: number;
  sourceId: number;
  status: string;
  deviceType?: string;
  totalInserted: number;
  totalUpdated: number;
  totalErrors: number;
  startedAt: string;
  completedAt?: string;
}

export interface UploadHistoryResponse {
  items: UploadHistoryItem[];
  total: number;
  page: number;
  limit: number;
}

export interface IngestionSource {
  sourceId: number;
  sourceName: string;
  storageType: string;
  basePath?: string;
  isActive: boolean;
}

// ── Batch upload types ──────────────────────────────────────

export interface BatchSignedUrlFileEntry {
  deviceType: 'Fitbit' | 'AppleWatch' | 'Garmin';
  fileName: string;
}

export interface BatchSignedUrlRequest {
  files: BatchSignedUrlFileEntry[];
}

export interface BatchSignedUrlEntry {
  fileName: string;
  deviceType: string;
  uploadUrl: string;
  gcsPath: string;
}

export interface BatchSignedUrlResponse {
  urls: BatchSignedUrlEntry[];
  expiresInSeconds: number;
}

export const uploadService = {
  async getSignedUrl(data: SignedUrlRequest): Promise<SignedUrlResponse> {
    return apiClient.post('/device/upload/signed-url', data);
  },

  async getBatchSignedUrls(data: BatchSignedUrlRequest): Promise<BatchSignedUrlResponse> {
    return apiClient.post('/device/upload/batch-signed-urls', data);
  },

  async uploadToGcs(signedUrl: string, file: File): Promise<void> {
    await fetch(signedUrl, {
      method: 'PUT',
      body: file,
      headers: { 'Content-Type': 'text/csv' },
    });
  },

  async triggerIngestion(sourceId: number): Promise<TriggerIngestionResponse> {
    return apiClient.post('/device/upload/trigger-ingestion', { sourceId });
  },

  async getUploadHistory(page = 1, limit = 20): Promise<UploadHistoryResponse> {
    return apiClient.get('/device/upload/history', { params: { page, limit } });
  },

  async getActiveSources(): Promise<IngestionSource[]> {
    return apiClient.get('/device/upload/sources');
  },

  async getJobStatus(jobId: number): Promise<UploadJobDetail> {
    return apiClient.get(`/device/upload/job/${jobId}`);
  },
};

// ── Job detail types (matches backend UploadJobDetailResponse) ─

export interface UploadJobLogEntry {
  id: number;
  tableName: string;
  rowsInserted: number;
  rowsUpdated: number;
  rowsSkipped: number;
  rowsErrored: number;
}

export interface UploadJobDetail {
  jobId: number;
  status: string;
  deviceType?: string;
  usersProcessed: number;
  totalInserted: number;
  totalUpdated: number;
  totalSkipped: number;
  totalErrors: number;
  errorMessages: string[];
  syncMetadata?: {
    steps?: { label: string; detail?: string; status?: string }[];
    [key: string]: any;
  };
  startedAt: string;
  completedAt?: string;
  logs: UploadJobLogEntry[];
}
