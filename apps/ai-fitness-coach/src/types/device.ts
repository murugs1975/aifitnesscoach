// Device data ingestion types

export interface IngestionSource {
  sourceId: number;
  sourceName: string;
  storageType: 'local' | 'gcs' | 's3' | 'azure_blob';
  basePath: string;
  userFolderPattern: string;
  isActive: boolean;
  description: string | null;
  createdAt: string;
  updatedAt: string;
}

export interface CreateIngestionSourceDto {
  sourceName: string;
  storageType: 'local' | 'gcs' | 's3' | 'azure_blob';
  basePath: string;
  userFolderPattern?: string;
  isActive?: boolean;
  description?: string;
}

export interface UpdateIngestionSourceDto {
  sourceName?: string;
  storageType?: 'local' | 'gcs' | 's3' | 'azure_blob';
  basePath?: string;
  userFolderPattern?: string;
  isActive?: boolean;
  description?: string;
}

export interface DeviceType {
  deviceTypeId: number;
  manufacturer: string;
  model: string;
  hasHrSensor: boolean;
  hasGps: boolean;
  hasSleepTracking: boolean;
  hasWeightSync: boolean;
  releaseYear: number | null;
  createdAt: string;
}

export interface CreateDeviceTypeDto {
  manufacturer: string;
  model: string;
  hasHrSensor?: boolean;
  hasGps?: boolean;
  hasSleepTracking?: boolean;
  hasWeightSync?: boolean;
  releaseYear?: number;
}

export interface UpdateDeviceTypeDto {
  manufacturer?: string;
  model?: string;
  hasHrSensor?: boolean;
  hasGps?: boolean;
  hasSleepTracking?: boolean;
  hasWeightSync?: boolean;
  releaseYear?: number;
}

export interface UserDeviceLink {
  id: number;
  userId: string;
  deviceTypeId: number;
  deviceSerial: string | null;
  registeredAt: string;
  deactivatedAt: string | null;
  isActive: boolean;
  createdAt: string;
}

export interface CreateUserDeviceDto {
  deviceTypeId: number;
  deviceSerial?: string;
  registeredAt?: string;
}

export interface UpdateUserDeviceDto {
  deactivatedAt?: string;
  isActive?: boolean;
}

export interface TableStats {
  tableName: string;
  rowCount: number;
  earliestDate: string | null;
  latestDate: string | null;
}

export interface DataOverview {
  totalUsers: number;
  tables: TableStats[];
}

export interface UserDataSummary {
  userId: string;
  dailyActivityCount: number;
  hourlyActivityCount: number;
  minuteActivityCount: number;
  sleepDailyCount: number;
  sleepMinuteCount: number;
  heartrateCount: number;
  weightLogCount: number;
}

export interface PaginatedDeviceResponse<T> {
  items: T[];
  total: number;
  page: number;
  limit: number;
  pages: number;
}

// ── Sync / Ingestion ──────────────────────────────────────

export interface TableSyncResult {
  inserted: number;
  updated: number;
  skipped: number;
  errors: number;
}

export interface SyncResult {
  sourceId: number;
  usersProcessed: number;
  tables: Record<string, TableSyncResult>;
  errors: string[];
  startedAt: string;
  completedAt: string;
}

export interface SyncStartedResult {
  jobId: number;
  status: string;
}

// ── Sync Metadata ────────────────────────────────────────

export interface SyncStep {
  label: string;
  status: 'success' | 'error' | 'warning';
  detail?: string;
  timestamp: string;
}

export interface PerAdapterDetail {
  deviceType: string;
  folderPath: string;
  csvFiles: Record<string, string[]>;
  rowsStaged?: Record<string, number>;
  rowsTransformed?: Record<string, number>;
  rowsIngested?: Record<string, number>;
}

export interface CurrentFileInfo {
  deviceType: string;
  tableTarget: string;
  files?: string[];
  phase?: string;
}

export interface SyncMetadata {
  basePath: string;
  storageType: string;
  currentPhase?: 'loading_source' | 'scanning_folders' | 'phase1_loading' | 'phase2_transforming' | 'ingesting' | 'completed' | 'failed';
  currentFile?: CurrentFileInfo | null;
  detectedFolders: string[];
  unrecognizedFolders: string[];
  adapters: PerAdapterDetail[];
  steps: SyncStep[];
}

// ── Ingestion Job History ────────────────────────────────

export interface IngestionJob {
  id: number;
  sourceId: number;
  userId: string | null;
  triggeredBy: string;
  status: 'running' | 'completed' | 'failed';
  deviceType: string | null;
  usersProcessed: number;
  totalInserted: number;
  totalUpdated: number;
  totalSkipped: number;
  totalErrors: number;
  errorMessages: string[];
  syncMetadata: SyncMetadata | null;
  startedAt: string;
  completedAt: string | null;
  createdAt: string;
  updatedAt: string;
}

export interface IngestionJobLog {
  id: number;
  jobId: number;
  tableName: string;
  rowsInserted: number;
  rowsUpdated: number;
  rowsSkipped: number;
  rowsErrored: number;
  createdAt: string;
}

export interface IngestionJobDetail extends IngestionJob {
  logs: IngestionJobLog[];
}

export interface PaginatedIngestionJobs {
  items: IngestionJob[];
  total: number;
  page: number;
  limit: number;
  pages: number;
}

// ── Staging Data ─────────────────────────────────────────

export interface StagingStatsEntry {
  status: string;
  deviceType: string;
  tableTarget: string;
  rowCount: number;
}

export interface StagingStats {
  stats: StagingStatsEntry[];
  totalRows: number;
}

export interface StagingCleanupResult {
  rowsDeleted: number;
}

export interface StaleJobCleanupResult {
  jobsMarkedFailed: number;
  jobIds: number[];
}

export interface RawStagingRow {
  id: number;
  jobId: number;
  sourceId: number;
  deviceType: string;
  tableTarget: string;
  userId: string | null;
  rawData: Record<string, unknown>;
  status: string;
  errorMessage: string | null;
  createdAt: string;
}

export interface PaginatedStagingRows {
  items: RawStagingRow[];
  total: number;
  page: number;
  limit: number;
  pages: number;
}
