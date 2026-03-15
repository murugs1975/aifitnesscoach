import { useState, useCallback, useRef, useEffect } from 'react';
import { useAuth } from '@/components/AuthProvider';
import { useUploadFiles, useUploadHistory, useActiveSources, useJobStatus, type UploadFilesResult } from '@/hooks/useUpload';
import type { UploadJobDetail } from '@/services/upload-service';
import {
  useUserSyncDevices,
  useDisconnectDevice,
  useUpdateSyncConfig,
  useTriggerSync,
  useSyncHistory,
  useGetOAuthUrl,
  useSyncRecords,
} from '@/hooks/useSync';
import type { DeviceWithSync } from '@/services/sync-service';
import {
  Smartphone,
  Upload,
  CheckCircle2,
  XCircle,
  Loader2,
  Clock,
  FileUp,
  AlertTriangle,
  AlertCircle,
  RefreshCw,
  Trash2,
  Wifi,
  WifiOff,
  Play,
  Settings,
  X,
  Info,
  ChevronRight,
  ChevronDown,
  ChevronUp,
} from 'lucide-react';
import clsx from 'clsx';

// ── Constants ──────────────────────────────────────────────

const DEVICE_OPTIONS = [
  { value: 'Fitbit' as const, label: 'Fitbit' },
  { value: 'AppleWatch' as const, label: 'Apple Watch' },
  { value: 'Garmin' as const, label: 'Garmin' },
];

type DeviceType = (typeof DEVICE_OPTIONS)[number]['value'];

const SYNC_PROVIDERS = [
  { id: 'fitbit', name: 'Fitbit', description: 'Sync activity, heart rate, sleep, and weight data', comingSoon: false },
  { id: 'google_fit', name: 'Google Fit', description: 'Health Connect / Google Fit data sync', comingSoon: true },
  { id: 'apple_health', name: 'Apple HealthKit', description: 'Sync data from Apple Health', comingSoon: true },
] as const;

const FREQUENCY_OPTIONS = [
  { value: '1h', label: 'Every 1 hour' },
  { value: '6h', label: 'Every 6 hours' },
  { value: '12h', label: 'Every 12 hours' },
  { value: '24h', label: 'Every 24 hours' },
  { value: 'custom', label: 'Custom (cron)' },
];

type FileStatus = 'pending' | 'uploading' | 'done' | 'error';

// ── Main Page ──────────────────────────────────────────────

export default function MyDevicesPage() {
  const [activeTab, setActiveTab] = useState<'upload' | 'sync'>('sync');
  const { user } = useAuth();

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">My Devices</h1>
        <p className="text-sm text-gray-500 mt-1">
          Upload health data and configure automatic synchronization
        </p>
      </div>

      {/* Tab bar */}
      <div className="flex gap-1 bg-gray-100 rounded-lg p-1 w-fit">
        <button
          onClick={() => setActiveTab('sync')}
          className={clsx(
            'flex items-center gap-2 px-4 py-2 rounded-md text-sm font-medium transition-colors',
            activeTab === 'sync'
              ? 'bg-white text-primary-700 shadow-sm'
              : 'text-gray-600 hover:text-gray-900'
          )}
        >
          <RefreshCw className="w-4 h-4" />
          Auto Sync
        </button>
        <button
          onClick={() => setActiveTab('upload')}
          className={clsx(
            'flex items-center gap-2 px-4 py-2 rounded-md text-sm font-medium transition-colors',
            activeTab === 'upload'
              ? 'bg-white text-primary-700 shadow-sm'
              : 'text-gray-600 hover:text-gray-900'
          )}
        >
          <FileUp className="w-4 h-4" />
          Upload Data
        </button>
      </div>

      {activeTab === 'upload' ? <UploadDataTab /> : <AutoSyncTab userId={user?.uid} />}
    </div>
  );
}

// ── Upload Data Tab ────────────────────────────────────────

function UploadDataTab() {
  const [deviceType, setDeviceType] = useState<DeviceType>('Fitbit');
  const [files, setFiles] = useState<File[]>([]);
  const [fileStatuses, setFileStatuses] = useState<Map<string, FileStatus>>(new Map());
  const [dragOver, setDragOver] = useState(false);
  const [activeJobId, setActiveJobId] = useState<number | null>(null);
  const [uploadResult, setUploadResult] = useState<UploadFilesResult | null>(null);
  const [historyPage, setHistoryPage] = useState(1);
  const [expandedJobId, setExpandedJobId] = useState<number | null>(null);
  const [skippedFiles, setSkippedFiles] = useState<string[]>([]);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const folderInputRef = useRef<HTMLInputElement>(null);

  const { data: sources } = useActiveSources();
  const uploadMutation = useUploadFiles();
  const { data: history } = useUploadHistory(historyPage);
  const { data: jobStatus } = useJobStatus(activeJobId);

  // Auto-expand the active upload job in history when it appears
  useEffect(() => {
    if (activeJobId && !expandedJobId) {
      setExpandedJobId(activeJobId);
    }
  }, [activeJobId]);

  const gcsSource = sources?.find((s) => s.storageType === 'gcs' && s.isActive);

  const addFiles = useCallback((newFiles: FileList | File[]) => {
    const allFiles = Array.from(newFiles);
    const csvFiles = allFiles.filter((f) => f.name.toLowerCase().endsWith('.csv'));
    const nonCsvFiles = allFiles.filter((f) => !f.name.toLowerCase().endsWith('.csv'));

    if (nonCsvFiles.length > 0) {
      setSkippedFiles(nonCsvFiles.map((f) => f.name));
    }

    if (csvFiles.length === 0) return;
    setFiles((prev) => {
      const existingNames = new Set(prev.map((f) => f.name));
      const unique = csvFiles.filter((f) => !existingNames.has(f.name));
      return [...prev, ...unique];
    });
  }, []);

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setDragOver(false);
      addFiles(e.dataTransfer.files);
    },
    [addFiles]
  );

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) addFiles(e.target.files);
    e.target.value = '';
  };

  const removeFile = (fileName: string) => {
    setFiles((prev) => prev.filter((f) => f.name !== fileName));
    setFileStatuses((prev) => {
      const next = new Map(prev);
      next.delete(fileName);
      return next;
    });
  };

  const clearAllFiles = () => {
    setFiles([]);
    setFileStatuses(new Map());
    setUploadResult(null);
    setSkippedFiles([]);
  };

  const handleUpload = () => {
    if (!files.length || !gcsSource) return;
    const statuses = new Map<string, FileStatus>();
    files.forEach((f) => statuses.set(f.name, 'pending'));
    setFileStatuses(statuses);
    setUploadResult(null);

    // Fire-and-forget — returns immediately, UI stays responsive.
    // Progress is tracked via onFileProgress callbacks + mutation state.
    uploadMutation.mutate(
      {
        deviceType,
        files,
        sourceId: gcsSource.sourceId,
        onFileProgress: (fileName, status) => {
          setFileStatuses((prev) => new Map(prev).set(fileName, status));
        },
      },
      {
        onSuccess: (result) => {
          setUploadResult(result);
          setActiveJobId(result.jobId);
        },
      },
    );
  };

  const uploadedCount = Array.from(fileStatuses.values()).filter((s) => s === 'done').length;
  const failedUploadCount = Array.from(fileStatuses.values()).filter((s) => s === 'error').length;
  const isUploading = uploadMutation.isPending;
  const isProcessing = activeJobId !== null && jobStatus?.status === 'running';
  const isComplete = activeJobId !== null && jobStatus?.status === 'completed';
  const isFailed = activeJobId !== null && jobStatus?.status === 'failed';

  return (
    <>
      {!gcsSource && (
        <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4 flex items-start gap-3">
          <AlertTriangle className="w-5 h-5 text-yellow-600 mt-0.5 shrink-0" />
          <div>
            <p className="text-sm font-medium text-yellow-800">Data sync not configured</p>
            <p className="text-sm text-yellow-700 mt-1">
              Contact your administrator to configure the data ingestion source.
            </p>
          </div>
        </div>
      )}

      <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-6">
        <h2 className="text-lg font-semibold text-gray-900 mb-4 flex items-center gap-2">
          <FileUp className="w-5 h-5 text-primary-600" />
          Upload Data Files
        </h2>

        {/* Device selector */}
        <div className="mb-4">
          <label className="block text-sm font-medium text-gray-700 mb-2">Device Type</label>
          <div className="flex gap-3">
            {DEVICE_OPTIONS.map((opt) => (
              <button
                key={opt.value}
                onClick={() => setDeviceType(opt.value)}
                className={clsx(
                  'flex items-center gap-2 px-4 py-2 rounded-lg border text-sm font-medium transition-colors',
                  deviceType === opt.value
                    ? 'border-primary-500 bg-primary-50 text-primary-700'
                    : 'border-gray-300 text-gray-600 hover:bg-gray-50'
                )}
              >
                <Smartphone className="w-4 h-4" />
                {opt.label}
              </button>
            ))}
          </div>
        </div>

        {/* Drop zone */}
        <div
          onDragOver={(e) => {
            e.preventDefault();
            setDragOver(true);
          }}
          onDragLeave={() => setDragOver(false)}
          onDrop={handleDrop}
          className={clsx(
            'border-2 border-dashed rounded-xl p-8 text-center transition-colors',
            dragOver ? 'border-primary-500 bg-primary-50' : 'border-gray-300 hover:border-gray-400'
          )}
        >
          <Upload className="w-10 h-10 text-gray-400 mx-auto mb-3" />
          <p className="text-sm text-gray-600 mb-1">
            Drag and drop CSV files here, or{' '}
            <label className="text-primary-600 hover:text-primary-700 cursor-pointer font-medium">
              browse files
              <input
                ref={fileInputRef}
                type="file"
                accept=".csv"
                multiple
                onChange={handleFileSelect}
                className="sr-only"
              />
            </label>
            {' '}or{' '}
            <label className="text-primary-600 hover:text-primary-700 cursor-pointer font-medium">
              select a folder
              <input
                ref={folderInputRef}
                type="file"
                // @ts-expect-error webkitdirectory is non-standard but widely supported
                webkitdirectory=""
                directory=""
                onChange={handleFileSelect}
                className="sr-only"
              />
            </label>
          </p>
          <p className="text-xs text-gray-400">CSV files only, max 50 MB each</p>
        </div>

        {/* Skipped non-CSV files notice */}
        {skippedFiles.length > 0 && (
          <div className="mt-3 bg-yellow-50 border border-yellow-200 rounded-lg p-3 flex items-start gap-3">
            <AlertTriangle className="w-4 h-4 text-yellow-600 flex-shrink-0 mt-0.5" />
            <div className="min-w-0 flex-1">
              <p className="text-sm font-medium text-yellow-800">
                {skippedFiles.length} non-CSV file{skippedFiles.length !== 1 ? 's' : ''} skipped
              </p>
              <p className="text-xs text-yellow-700 mt-0.5">
                Only .csv files are supported. Skipped:{' '}
                {skippedFiles.slice(0, 5).join(', ')}
                {skippedFiles.length > 5 && ` and ${skippedFiles.length - 5} more`}
              </p>
            </div>
            <button
              onClick={() => setSkippedFiles([])}
              className="text-yellow-600 hover:text-yellow-800"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        )}

        {/* File list */}
        {files.length > 0 && (
          <div className="mt-4">
            <div className="flex items-center justify-between mb-2">
              <span className="text-sm font-medium text-gray-700">
                {files.length} file{files.length !== 1 ? 's' : ''} selected
              </span>
              <button
                onClick={clearAllFiles}
                disabled={isUploading}
                className="text-xs text-red-600 hover:text-red-700 disabled:opacity-50"
              >
                Clear All
              </button>
            </div>
            <div className="max-h-48 overflow-y-auto border border-gray-200 rounded-lg divide-y divide-gray-100">
              {files.map((f) => {
                const status = fileStatuses.get(f.name);
                return (
                  <div key={f.name} className="flex items-center gap-3 px-3 py-2 text-sm">
                    <FileStatusIcon status={status} />
                    <span className="flex-1 truncate text-gray-700">{f.name}</span>
                    <span className="text-xs text-gray-400 shrink-0">
                      {(f.size / 1024 / 1024).toFixed(2)} MB
                    </span>
                    {!isUploading && (
                      <button
                        onClick={() => removeFile(f.name)}
                        className="text-gray-400 hover:text-red-500"
                      >
                        <X className="w-4 h-4" />
                      </button>
                    )}
                  </div>
                );
              })}
            </div>
          </div>
        )}

        {/* Upload button */}
        <div className="mt-4 flex items-center gap-4">
          <button
            onClick={handleUpload}
            disabled={!files.length || !gcsSource || isUploading}
            className="inline-flex items-center gap-2 px-5 py-2.5 bg-primary-600 text-white text-sm font-medium rounded-lg hover:bg-primary-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
          >
            {isUploading ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <Upload className="w-4 h-4" />
            )}
            {isUploading
              ? `Uploading (${uploadedCount}/${files.length})...`
              : `Upload & Process${files.length > 1 ? ` (${files.length} files)` : ''}`}
          </button>
        </div>

        {/* Error banner — detailed message */}
        {uploadMutation.isError && (
          <div className="mt-4 bg-red-50 border border-red-200 rounded-lg p-4 flex items-start gap-3">
            <AlertCircle className="w-5 h-5 text-red-500 flex-shrink-0 mt-0.5" />
            <div className="min-w-0">
              <p className="text-sm font-medium text-red-800">Upload failed</p>
              <p className="text-sm text-red-700 mt-1">
                {getUploadErrorMessage(uploadMutation.error)}
              </p>
              {failedUploadCount > 0 && (
                <p className="text-xs text-red-600 mt-1">
                  {failedUploadCount} of {files.length} file(s) failed to upload to storage.
                </p>
              )}
            </div>
          </div>
        )}

        {/* Upload summary — shown when files were uploaded (even partially) */}
        {uploadResult && !isUploading && (
          <div className={clsx(
            'mt-4 rounded-lg border p-4 flex items-start gap-3',
            uploadResult.failedCount > 0
              ? 'bg-yellow-50 border-yellow-200'
              : 'bg-green-50 border-green-200',
          )}>
            {uploadResult.failedCount > 0 ? (
              <AlertTriangle className="w-5 h-5 text-yellow-600 flex-shrink-0 mt-0.5" />
            ) : (
              <CheckCircle2 className="w-5 h-5 text-green-600 flex-shrink-0 mt-0.5" />
            )}
            <div className="min-w-0">
              <p className={clsx(
                'text-sm font-medium',
                uploadResult.failedCount > 0 ? 'text-yellow-800' : 'text-green-800',
              )}>
                {uploadResult.uploadedCount} of {uploadResult.totalFiles} file(s) uploaded successfully
              </p>
              {uploadResult.failedCount > 0 && (
                <div className="mt-2">
                  <p className="text-xs font-medium text-yellow-700 mb-1">
                    Failed files ({uploadResult.failedCount}):
                  </p>
                  <ul className="text-xs text-yellow-700 space-y-0.5 max-h-24 overflow-y-auto">
                    {uploadResult.failedFiles.map((f) => (
                      <li key={f} className="flex items-center gap-1">
                        <XCircle className="w-3 h-3 text-red-500 shrink-0" />
                        <span className="truncate">{f}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          </div>
        )}

        {/* Progress indicator */}
        {(isUploading || isProcessing || isComplete || isFailed) && (
          <div className="mt-6 border-t border-gray-100 pt-4">
            <div className="flex items-center gap-6">
              <ProgressStep
                label={isUploading ? `Uploading (${uploadedCount}/${files.length})` : `Uploaded (${uploadedCount})`}
                status={
                  isUploading ? 'active' : isProcessing || isComplete || isFailed ? 'done' : 'pending'
                }
              />
              <div className="w-8 h-px bg-gray-300" />
              <ProgressStep
                label="Processing"
                status={isProcessing ? 'active' : isComplete || isFailed ? 'done' : 'pending'}
              />
              <div className="w-8 h-px bg-gray-300" />
              <ProgressStep
                label={isFailed ? 'Failed' : 'Complete'}
                status={isComplete ? 'done' : isFailed ? 'error' : 'pending'}
              />
            </div>

            {/* Ingestion job results — reuse the shared detail panel */}
            {(isComplete || isFailed) && jobStatus && (
              <div className="mt-4">
                <JobDetailPanel detail={jobStatus} />
              </div>
            )}

            {(isComplete || isFailed) && (
              <button
                onClick={() => {
                  clearAllFiles();
                  setActiveJobId(null);
                  setUploadResult(null);
                  uploadMutation.reset();
                }}
                className="mt-3 text-sm text-primary-600 hover:text-primary-700 font-medium"
              >
                Upload more files
              </button>
            )}
          </div>
        )}
      </div>

      {/* Upload history */}
      <div className="bg-white rounded-xl border border-gray-200 shadow-sm">
        <div className="px-6 py-4 border-b border-gray-200">
          <h2 className="text-lg font-semibold text-gray-900">Upload History</h2>
        </div>
        {!history?.items?.length ? (
          <div className="p-8 text-center text-sm text-gray-500">
            No uploads yet. Upload your first CSV file above.
          </div>
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="bg-gray-50">
                    <th className="w-8 px-3 py-3"></th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Date</th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Device</th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Status</th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Records</th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Errors</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-100">
                  {history.items.map((item) => {
                    const isExpanded = expandedJobId === item.jobId;
                    return (
                      <HistoryRow
                        key={item.jobId}
                        item={item}
                        isExpanded={isExpanded}
                        onToggle={() => setExpandedJobId(isExpanded ? null : item.jobId)}
                      />
                    );
                  })}
                </tbody>
              </table>
            </div>
            {history.total > history.limit && (
              <div className="px-6 py-3 border-t border-gray-200 flex items-center justify-between">
                <span className="text-xs text-gray-500">
                  Page {history.page} of {Math.ceil(history.total / history.limit)}
                </span>
                <div className="flex gap-2">
                  <button
                    onClick={() => setHistoryPage((p) => Math.max(1, p - 1))}
                    disabled={historyPage <= 1}
                    className="px-3 py-1 text-xs border rounded hover:bg-gray-50 disabled:opacity-50"
                  >
                    Previous
                  </button>
                  <button
                    onClick={() => setHistoryPage((p) => p + 1)}
                    disabled={historyPage >= Math.ceil(history.total / history.limit)}
                    className="px-3 py-1 text-xs border rounded hover:bg-gray-50 disabled:opacity-50"
                  >
                    Next
                  </button>
                </div>
              </div>
            )}
          </>
        )}
      </div>
    </>
  );
}

// ── Auto Sync Tab ──────────────────────────────────────────

function AutoSyncTab({ userId }: { userId: string | undefined }) {
  const { data: devices = [], isLoading, refetch } = useUserSyncDevices(userId);
  const [oauthMessage, setOauthMessage] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  // Detect OAuth callback redirect params (e.g., ?provider=fitbit&status=connected)
  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const provider = params.get('provider');
    const status = params.get('status');
    if (provider && status) {
      if (status === 'connected') {
        setOauthMessage({ type: 'success', text: `${provider.charAt(0).toUpperCase() + provider.slice(1)} connected successfully!` });
        refetch();
      } else if (status === 'error') {
        const msg = params.get('message') || 'Connection failed';
        setOauthMessage({ type: 'error', text: `${provider.charAt(0).toUpperCase() + provider.slice(1)} connection failed: ${msg}` });
      }
      // Clean URL params without reload
      window.history.replaceState({}, '', window.location.pathname);
    }
  }, [refetch]);

  if (isLoading) {
    return (
      <div className="flex justify-center py-12">
        <Loader2 className="w-6 h-6 animate-spin text-gray-400" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {oauthMessage && (
        <div
          className={clsx(
            'px-4 py-3 rounded-lg text-sm flex items-center justify-between',
            oauthMessage.type === 'success'
              ? 'bg-green-50 text-green-800 border border-green-200'
              : 'bg-red-50 text-red-800 border border-red-200'
          )}
        >
          <span className="flex items-center gap-2">
            {oauthMessage.type === 'success' ? (
              <CheckCircle2 className="w-4 h-4" />
            ) : (
              <AlertCircle className="w-4 h-4" />
            )}
            {oauthMessage.text}
          </span>
          <button onClick={() => setOauthMessage(null)} className="text-gray-500 hover:text-gray-700">
            <XCircle className="w-4 h-4" />
          </button>
        </div>
      )}

      <div>
        <h2 className="text-lg font-semibold text-gray-900 mb-4 flex items-center gap-2">
          <Settings className="w-5 h-5 text-primary-600" />
          Connected Devices
        </h2>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {SYNC_PROVIDERS.map((provider) => {
            const device = devices.find((d) => d.provider === provider.id);
            return (
              <DeviceConnectionCard
                key={provider.id}
                provider={provider}
                device={device}
                userId={userId!}
                comingSoon={provider.comingSoon}
              />
            );
          })}
        </div>
      </div>

    </div>
  );
}

// ── Device Connection Card ─────────────────────────────────

// Fact tables that each platform syncs — shown in the Sync Activity panel
// for completed jobs so the user can see exactly what data was updated.
const PLATFORM_TABLES: Record<string, string[]> = {
  fitbit: ['Daily Activity', 'Sleep (Daily)', 'Sleep (Minute)', 'Heart Rate', 'Weight'],
};

function DeviceConnectionCard({
  provider,
  device,
  userId,
  comingSoon,
}: {
  provider: (typeof SYNC_PROVIDERS)[number];
  device: DeviceWithSync | undefined;
  userId: string;
  comingSoon: boolean;
}) {
  const [connectError, setConnectError] = useState<string | null>(null);
  const [showHistory, setShowHistory] = useState(false);
  const [confirmDisconnect, setConfirmDisconnect] = useState(false);
  const [recordsSyncId, setRecordsSyncId] = useState<string | null>(null);
  const [recordsSyncDate, setRecordsSyncDate] = useState('');
  const disconnectMutation = useDisconnectDevice();
  const updateSyncMutation = useUpdateSyncConfig();
  const triggerSyncMutation = useTriggerSync();
  const oauthUrlMutation = useGetOAuthUrl();
  const { data: history = [], isLoading: historyLoading } = useSyncHistory(
    showHistory ? userId : undefined,
    showHistory && device ? device.id : null,
  );
  const { data: syncRecords, isLoading: recordsLoading } = useSyncRecords(
    recordsSyncId ? userId : undefined,
    recordsSyncId,
  );

  const isConnected = device?.connectionStatus === 'connected';

  const handleConnectAndSync = async () => {
    setConnectError(null);
    try {
      if (isConnected && device) {
        // Already connected — just sync
        await triggerSyncMutation.mutateAsync({ userId, deviceId: device.id });
      } else if (provider.id === 'fitbit') {
        // OAuth flow: redirect to Fitbit consent page
        const { authorizationUrl } = await oauthUrlMutation.mutateAsync({
          userId,
          provider: provider.id,
        });
        window.location.href = authorizationUrl;
      }
    } catch (err: any) {
      const raw = err?.detail || err?.message || '';
      // Don't show raw Pydantic / server traces — keep message short and readable
      const msg = typeof raw === 'string' && raw.length < 150 ? raw : 'Action failed. Please try again.';
      setConnectError(msg);
    }
  };

  const handleDisconnect = async () => {
    if (!device) return;
    await disconnectMutation.mutateAsync({ userId, deviceId: device.id });
  };

  const handleToggleSync = async () => {
    if (!device) return;
    await updateSyncMutation.mutateAsync({
      userId,
      deviceId: device.id,
      config: { syncEnabled: !device.syncEnabled },
    });
  };

  const handleFrequencyChange = async (frequency: string) => {
    if (!device) return;
    await updateSyncMutation.mutateAsync({
      userId,
      deviceId: device.id,
      config: { syncFrequency: frequency as any },
    });
  };

  return (
    <div
      className="bg-white rounded-xl border border-gray-200 shadow-sm p-5"
    >
      {/* Header */}
      <div className="flex items-start justify-between mb-3">
        <div>
          <h3 className="font-semibold text-gray-900">{provider.name}</h3>
          <p className="text-xs text-gray-500 mt-0.5">{provider.description}</p>
        </div>
        {comingSoon ? (
          <span className="inline-flex items-center gap-1 px-2 py-0.5 text-xs font-medium rounded-full bg-amber-100 text-amber-700">
            Coming Soon
          </span>
        ) : isConnected ? (
          <span className="inline-flex items-center gap-1 px-2 py-0.5 text-xs font-medium rounded-full bg-green-100 text-green-700">
            <Wifi className="w-3 h-3" />
            Connected
          </span>
        ) : (
          <span className="inline-flex items-center gap-1 px-2 py-0.5 text-xs font-medium rounded-full bg-gray-100 text-gray-500">
            <WifiOff className="w-3 h-3" />
            Not Connected
          </span>
        )}
      </div>

      {/* Controls */}
      <div className="space-y-3 border-t border-gray-100 pt-3">
        {/* Connected: auto-sync toggle + frequency + last sync info */}
        {isConnected && device && (
          <>
            <div>
              <div className="flex items-center justify-between">
                <span className="text-sm text-gray-700">Auto Sync</span>
                <button
                  onClick={handleToggleSync}
                  disabled={updateSyncMutation.isPending}
                  className={clsx(
                    'relative inline-flex h-6 w-11 items-center rounded-full transition-colors',
                    device.syncEnabled ? 'bg-primary-600' : 'bg-gray-300'
                  )}
                >
                  <span
                    className={clsx(
                      'inline-block h-4 w-4 transform rounded-full bg-white transition-transform',
                      device.syncEnabled ? 'translate-x-6' : 'translate-x-1'
                    )}
                  />
                </button>
              </div>
              <p className="text-xs text-gray-400 mt-1">
                {device.syncEnabled
                  ? device.nextSyncAt
                    ? `Next sync: ${new Date(device.nextSyncAt).toLocaleString()}`
                    : 'Enabled — syncs automatically on schedule'
                  : 'Enable to sync automatically on a schedule'}
              </p>
            </div>

            {device.syncEnabled && (
              <div>
                <label className="block text-xs font-medium text-gray-500 mb-1">Sync Frequency</label>
                <select
                  value={device.syncFrequency}
                  onChange={(e) => handleFrequencyChange(e.target.value)}
                  className="w-full text-sm border border-gray-300 rounded-lg px-3 py-1.5 focus:ring-primary-500 focus:border-primary-500"
                >
                  {FREQUENCY_OPTIONS.map((opt) => (
                    <option key={opt.value} value={opt.value}>
                      {opt.label}
                    </option>
                  ))}
                </select>
                {device.nextSyncAt && (
                  <p className="text-xs text-gray-400 mt-1">
                    Next sync: {new Date(device.nextSyncAt).toLocaleString()}
                  </p>
                )}
              </div>
            )}

            {device.lastSyncAt && (
              <p className="text-xs text-gray-400">
                Last synced: {new Date(device.lastSyncAt).toLocaleString()}
              </p>
            )}
            {device.lastSyncStatus === 'failed' && device.lastSyncError && (
              <p className="text-xs text-red-500">Error: {device.lastSyncError}</p>
            )}
          </>
        )}

        {/* Primary action: Connect and Sync */}
        <button
          onClick={handleConnectAndSync}
          disabled={comingSoon || oauthUrlMutation.isPending || triggerSyncMutation.isPending}
          className="w-full inline-flex items-center justify-center gap-2 px-4 py-2 text-sm font-medium bg-primary-600 text-white rounded-lg hover:bg-primary-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
        >
          {(oauthUrlMutation.isPending || triggerSyncMutation.isPending) ? (
            <Loader2 className="w-4 h-4 animate-spin" />
          ) : isConnected ? (
            <Play className="w-4 h-4" />
          ) : (
            <Wifi className="w-4 h-4" />
          )}
          {comingSoon ? 'Coming Soon' : 'Connect and Sync'}
        </button>

        {connectError && (
          <p className="text-xs text-red-600 flex items-center gap-1">
            <AlertCircle className="w-3 h-3 shrink-0" />
            {connectError}
          </p>
        )}

        {/* Secondary actions when connected */}
        {isConnected && device && (
          <>
            <div className="flex gap-2">
              <button
                onClick={() => setShowHistory((v) => !v)}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium text-gray-600 rounded-lg hover:bg-gray-100 transition-colors"
              >
                <Clock className="w-3 h-3" />
                Sync Activity
                {showHistory ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
              </button>
              <button
                onClick={() => setConfirmDisconnect(true)}
                disabled={disconnectMutation.isPending}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium text-red-600 rounded-lg hover:bg-red-50 disabled:opacity-50 transition-colors ml-auto"
              >
                <Trash2 className="w-3 h-3" />
                Disconnect
              </button>
            </div>

            {/* Collapsible sync activity log */}
            {showHistory && (
              <div className="border border-gray-100 rounded-lg bg-gray-50 p-3 space-y-2">
                <p className="text-xs font-medium text-gray-500 uppercase tracking-wide">Recent Syncs</p>
                {historyLoading ? (
                  <div className="flex items-center gap-2 py-2">
                    <Loader2 className="w-3 h-3 animate-spin text-gray-400" />
                    <span className="text-xs text-gray-400">Loading...</span>
                  </div>
                ) : history.length === 0 ? (
                  <p className="text-xs text-gray-400 py-1">No syncs yet. Click "Connect and Sync" to pull your data.</p>
                ) : (
                  <ul className="space-y-1.5">
                    {history.slice(0, 5).map((entry) => (
                      <li key={entry.syncId} className="flex items-start gap-2 text-xs">
                        {entry.status === 'completed' ? (
                          <CheckCircle2 className="w-3.5 h-3.5 text-green-500 shrink-0 mt-0.5" />
                        ) : entry.status === 'failed' ? (
                          <AlertCircle className="w-3.5 h-3.5 text-red-500 shrink-0 mt-0.5" />
                        ) : (
                          <Loader2 className="w-3.5 h-3.5 text-blue-500 animate-spin shrink-0 mt-0.5" />
                        )}
                        <div className="min-w-0 flex-1">
                          <div className="flex items-center justify-between gap-2">
                            <span className={clsx('font-medium capitalize', {
                              'text-green-700': entry.status === 'completed',
                              'text-red-700': entry.status === 'failed',
                              'text-blue-700': entry.status === 'syncing' || entry.status === 'queued',
                            })}>
                              {entry.status}
                            </span>
                            <div className="flex items-center gap-1 shrink-0">
                              <span className="text-gray-400">
                                {entry.metricsSynced > 0 ? `${entry.metricsSynced} records` : ''}
                              </span>
                              {entry.status === 'completed' && (
                                <button
                                  onClick={() => {
                                    setRecordsSyncId(entry.syncId);
                                    setRecordsSyncDate(
                                      entry.completedAt
                                        ? new Date(entry.completedAt).toLocaleString()
                                        : ''
                                    );
                                  }}
                                  title="View synced records"
                                  className="p-0.5 text-gray-400 hover:text-blue-600 transition-colors"
                                >
                                  <Info className="w-3.5 h-3.5" />
                                </button>
                              )}
                            </div>
                          </div>
                          {entry.completedAt && (
                            <p className="text-gray-400">{new Date(entry.completedAt).toLocaleString()}</p>
                          )}
                          {entry.status === 'completed' && PLATFORM_TABLES[entry.platform] && (
                            <div className="mt-1 space-y-0.5">
                              {PLATFORM_TABLES[entry.platform]!.map((t) => (
                                <div key={t} className="flex items-center gap-1 text-gray-500">
                                  <CheckCircle2 className="w-3 h-3 text-green-500 shrink-0" />
                                  {t}
                                </div>
                              ))}
                            </div>
                          )}
                          {entry.error && (
                            <p className="text-red-500 truncate">{entry.error}</p>
                          )}
                        </div>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            )}
          </>
        )}
      </div>

      {/* Sync Records Modal */}
      {recordsSyncId && (
        <SyncRecordsModal
          syncDate={recordsSyncDate}
          data={syncRecords}
          isLoading={recordsLoading}
          onClose={() => setRecordsSyncId(null)}
        />
      )}

      {/* Disconnect Confirmation Modal */}
      {confirmDisconnect && (
        <div
          className="fixed inset-0 bg-black/40 flex items-center justify-center z-50"
          onClick={() => setConfirmDisconnect(false)}
        >
          <div
            className="bg-white rounded-xl shadow-xl p-6 max-w-sm w-full mx-4"
            onClick={(e) => e.stopPropagation()}
          >
            <h3 className="font-semibold text-gray-900 mb-2">Disconnect {provider.name}?</h3>
            <p className="text-sm text-gray-600 mb-5">
              This will remove your {provider.name} connection and stop all automatic syncing.
              Your existing health data will not be deleted.
            </p>
            <div className="flex gap-3 justify-end">
              <button
                onClick={() => setConfirmDisconnect(false)}
                className="px-4 py-2 text-sm text-gray-700 border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors"
              >
                Cancel
              </button>
              <button
                onClick={() => { setConfirmDisconnect(false); handleDisconnect(); }}
                disabled={disconnectMutation.isPending}
                className="px-4 py-2 text-sm font-medium text-white bg-red-600 rounded-lg hover:bg-red-700 disabled:opacity-50 transition-colors"
              >
                {disconnectMutation.isPending ? 'Disconnecting…' : 'Disconnect'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

// ── Sync Records Modal ─────────────────────────────────────

function formatFieldName(col: string): string {
  return col.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase());
}

function formatCellValue(val: unknown): string {
  if (val === null || val === undefined) return '—';
  if (typeof val === 'boolean') return val ? 'Yes' : 'No';
  return String(val);
}

function SyncDataTable({ rows, truncated }: {
  rows: Record<string, any>[];
  truncated: boolean;
}) {
  if (rows.length === 0) return null;
  const cols = Object.keys(rows[0]!);
  return (
    <div>
      {truncated && (
        <p className="text-xs text-amber-600 mb-1">Showing first {rows.length} rows</p>
      )}
      <div className="overflow-x-auto rounded-lg border border-gray-200">
        <table className="min-w-full text-xs">
          <thead>
            <tr className="bg-gray-50 border-b border-gray-200">
              {cols.map((col) => (
                <th key={col} className="px-3 py-2 text-left font-medium text-gray-500 whitespace-nowrap">
                  {formatFieldName(col)}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {rows.map((row, i) => (
              <tr key={i} className="hover:bg-gray-50">
                {Object.values(row).map((val, j) => (
                  <td key={j} className="px-3 py-2 text-gray-700 whitespace-nowrap">
                    {formatCellValue(val)}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function SyncRecordsModal({
  syncDate,
  data,
  isLoading,
  onClose,
}: {
  syncDate: string;
  data: import('@/services/sync-service').SyncRecordsResponse | undefined;
  isLoading: boolean;
  onClose: () => void;
}) {
  const [activeTab, setActiveTab] = useState<'changes' | 'all' | 'timing'>('changes');
  const [expandedTables, setExpandedTables] = useState<Set<string>>(new Set());

  const totalInserted = data?.tables.reduce((s, t) => s + t.insertedCount, 0) ?? 0;
  const totalUpdated  = data?.tables.reduce((s, t) => s + t.updatedCount,  0) ?? 0;
  const totalAll      = data?.tables.reduce((s, t) => s + t.allCount,      0) ?? 0;

  function toggleTable(name: string) {
    setExpandedTables((prev) => {
      const next = new Set(prev);
      if (next.has(name)) next.delete(name); else next.add(name);
      return next;
    });
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50"
      onClick={onClose}
    >
      <div
        className="bg-white rounded-xl shadow-xl w-full max-w-5xl max-h-[90vh] overflow-hidden flex flex-col"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="flex items-center justify-between px-5 py-4 border-b border-gray-200">
          <div>
            <h2 className="text-base font-semibold text-gray-900">Sync Detail — Device Table Records</h2>
            {syncDate && <p className="text-xs text-gray-500 mt-0.5">{syncDate}</p>}
          </div>
          <button onClick={onClose} className="p-1 text-gray-400 hover:text-gray-700 transition-colors">
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Body */}
        <div className="overflow-y-auto flex-1 p-5 space-y-5">
          {isLoading ? (
            <div className="flex items-center justify-center py-12 gap-2">
              <Loader2 className="w-5 h-5 animate-spin text-gray-400" />
              <span className="text-sm text-gray-500">Loading records...</span>
            </div>
          ) : data ? (
            <>
              {/* Summary strip */}
              <div className="flex items-center gap-4 bg-gray-50 rounded-lg px-4 py-3 text-sm flex-wrap">
                <div className="flex items-center gap-1.5">
                  <span className="w-2 h-2 rounded-full bg-green-500" />
                  <span className="font-medium text-green-700">{totalInserted}</span>
                  <span className="text-gray-500">new records inserted</span>
                </div>
                <div className="w-px h-4 bg-gray-300 hidden sm:block" />
                <div className="flex items-center gap-1.5">
                  <span className="w-2 h-2 rounded-full bg-blue-500" />
                  <span className="font-medium text-blue-700">{totalUpdated}</span>
                  <span className="text-gray-500">existing records refreshed</span>
                </div>
              </div>

              {/* Tab bar */}
              <div className="flex border-b border-gray-200">
                <button
                  onClick={() => setActiveTab('changes')}
                  className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors ${
                    activeTab === 'changes'
                      ? 'border-indigo-600 text-indigo-600'
                      : 'border-transparent text-gray-500 hover:text-gray-700'
                  }`}
                >
                  DB Changes
                  <span className="ml-1.5 text-xs bg-gray-100 text-gray-600 rounded-full px-1.5 py-0.5">
                    {totalInserted + totalUpdated}
                  </span>
                </button>
                <button
                  onClick={() => setActiveTab('all')}
                  className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors ${
                    activeTab === 'all'
                      ? 'border-indigo-600 text-indigo-600'
                      : 'border-transparent text-gray-500 hover:text-gray-700'
                  }`}
                >
                  From Fitbit API
                  <span className="ml-1.5 text-xs bg-gray-100 text-gray-600 rounded-full px-1.5 py-0.5">
                    {totalAll}
                  </span>
                </button>
                <button
                  onClick={() => setActiveTab('timing')}
                  className={`px-4 py-2 text-sm font-medium border-b-2 transition-colors ${
                    activeTab === 'timing'
                      ? 'border-purple-600 text-purple-600'
                      : 'border-transparent text-gray-500 hover:text-gray-700'
                  }`}
                >
                  Timing
                  {data?.timing && (
                    <span className="ml-1.5 text-xs bg-purple-100 text-purple-700 rounded-full px-1.5 py-0.5">
                      {data.timing.total_s}s
                    </span>
                  )}
                </button>
              </div>

              {/* Tab: DB Changes */}
              {activeTab === 'changes' && (
                <div className="space-y-4">
                  {data.tables.map((table) => {
                    const hasData = table.insertedCount > 0 || table.updatedCount > 0;
                    return (
                      <div key={table.tableName} className="border border-gray-200 rounded-xl overflow-hidden">
                        {/* Table header row */}
                        <div className="flex items-center justify-between bg-gray-50 px-4 py-3 border-b border-gray-200">
                          <h3 className="text-sm font-semibold text-gray-800">{table.displayName}</h3>
                          <div className="flex items-center gap-3 text-xs">
                            <span className="flex items-center gap-1">
                              <span className="w-2 h-2 rounded-full bg-green-500" />
                              <span className="text-green-700 font-medium">{table.insertedCount} inserted</span>
                            </span>
                            <span className="flex items-center gap-1">
                              <span className="w-2 h-2 rounded-full bg-blue-500" />
                              <span className="text-blue-700 font-medium">{table.updatedCount} refreshed</span>
                            </span>
                          </div>
                        </div>

                        <div className="p-4 space-y-4">
                          {!hasData ? (
                            <p className="text-xs text-gray-400 italic">
                              No data changed in this table during this sync.
                            </p>
                          ) : (
                            <>
                              {/* Inserted rows */}
                              {table.insertedCount > 0 && (
                                <div>
                                  <span className="inline-flex items-center gap-1 mb-2 px-2 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-700">
                                    <CheckCircle2 className="w-3 h-3" />
                                    {table.insertedCount} new row{table.insertedCount !== 1 ? 's' : ''} — Inserted
                                  </span>
                                  <SyncDataTable rows={table.insertedRows} truncated={table.insertedTruncated} />
                                </div>
                              )}

                              {/* Updated / refreshed rows */}
                              {table.updatedCount > 0 && (
                                <div>
                                  <div className="flex items-center gap-2 mb-2 flex-wrap">
                                    <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium bg-blue-100 text-blue-700">
                                      <RefreshCw className="w-3 h-3" />
                                      {table.updatedCount} row{table.updatedCount !== 1 ? 's' : ''} — Refreshed
                                    </span>
                                    <span className="text-xs text-gray-400">
                                      already existed; values updated from latest device data
                                    </span>
                                  </div>
                                  <SyncDataTable rows={table.updatedRows} truncated={table.updatedTruncated} />
                                </div>
                              )}
                            </>
                          )}
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}

              {/* Tab: Timing */}
              {activeTab === 'timing' && (
                <div className="space-y-4">
                  {data?.timing ? (
                    <>
                      <div className="flex items-center gap-4 bg-purple-50 rounded-lg px-4 py-3 text-sm flex-wrap">
                        <span className="font-medium text-purple-800">
                          Total: {data.timing.total_s}s
                        </span>
                        <span className="text-purple-600">·</span>
                        <span className="text-purple-700">
                          {data.timing.dates.length} date{data.timing.dates.length !== 1 ? 's' : ''} processed
                        </span>
                        <span className="text-purple-600">·</span>
                        <span className="text-purple-700 text-xs">
                          Sleep batched; activity/HR/weight parallel per date
                        </span>
                        {data.timing.sleep_batch_ms != null && (
                          <>
                            <span className="text-purple-600">·</span>
                            <span className="text-purple-700 text-xs">
                              Sleep batch: {data.timing.sleep_batch_ms}ms
                            </span>
                          </>
                        )}
                      </div>
                      <div className="overflow-x-auto rounded-lg border border-gray-200">
                        <table className="w-full text-xs">
                          <thead>
                            <tr className="bg-gray-50 border-b border-gray-200 text-gray-500 uppercase tracking-wide">
                              <th className="text-left px-4 py-2">Date</th>
                              <th className="text-right px-3 py-2">Activity</th>
                              <th className="text-right px-3 py-2">Sleep</th>
                              <th className="text-right px-3 py-2">Heart Rate</th>
                              <th className="text-right px-3 py-2">Weight</th>
                              <th className="text-right px-4 py-2 font-semibold">Total</th>
                            </tr>
                          </thead>
                          <tbody>
                            {data.timing.dates.map((d) => (
                              <tr key={d.date} className="border-b border-gray-100 last:border-0 hover:bg-gray-50">
                                <td className="px-4 py-2 font-medium text-gray-800">{d.date}</td>
                                <td className="text-right px-3 py-2 text-gray-600">
                                  {d.ops.activity != null ? `${d.ops.activity}ms` : '—'}
                                </td>
                                <td className="text-right px-3 py-2 text-gray-600">
                                  {d.ops.sleep != null ? `${d.ops.sleep}ms` : '—'}
                                </td>
                                <td className="text-right px-3 py-2 text-gray-600">
                                  {d.ops.heartrate != null ? `${d.ops.heartrate}ms` : '—'}
                                </td>
                                <td className="text-right px-3 py-2 text-gray-600">
                                  {d.ops.weight != null ? `${d.ops.weight}ms` : '—'}
                                </td>
                                <td className="text-right px-4 py-2 font-semibold text-gray-800">
                                  {d.total_ms}ms
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                      {/* API Response Summary — aggregate api_rows across dates */}
                      {data.timing.dates.some((d) => d.api_rows) && (() => {
                        const agg: Record<string, number> = {};
                        data.timing.dates.forEach((d) => {
                          if (!d.api_rows) return;
                          Object.entries(d.api_rows).forEach(([tbl, cnt]) => {
                            agg[tbl] = (agg[tbl] || 0) + cnt;
                          });
                        });
                        // Build lookup of inserted + updated per table from the tables tab
                        const dbChanges: Record<string, { inserted: number; updated: number }> = {};
                        (data.tables ?? []).forEach((t) => {
                          dbChanges[t.tableName] = {
                            inserted: t.insertedCount,
                            updated: t.updatedCount,
                          };
                        });
                        const tableLabels: Record<string, string> = {
                          daily_activity: 'Daily Activity',
                          sleep_daily: 'Sleep (Daily)',
                          sleep_minute: 'Sleep (Minute)',
                          heartrate: 'Heart Rate',
                          weight_log: 'Weight',
                        };
                        const entries = Object.entries(agg);
                        if (entries.length === 0) return null;
                        return (
                          <div className="mt-4">
                            <h4 className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">
                              API Response Summary
                            </h4>
                            <div className="overflow-x-auto rounded-lg border border-gray-200">
                              <table className="w-full text-xs">
                                <thead>
                                  <tr className="bg-blue-50 border-b border-gray-200 text-gray-500 uppercase tracking-wide">
                                    <th className="text-left px-4 py-2">Table</th>
                                    <th className="text-right px-3 py-2">API Rows</th>
                                    <th className="text-right px-3 py-2">Inserted</th>
                                    <th className="text-right px-3 py-2">Refreshed</th>
                                    <th className="text-right px-4 py-2">Unchanged</th>
                                  </tr>
                                </thead>
                                <tbody>
                                  {entries.map(([tbl, apiCount]) => {
                                    const ch = dbChanges[tbl] || { inserted: 0, updated: 0 };
                                    const unchanged = apiCount > 0
                                      ? apiCount - ch.inserted - ch.updated
                                      : null;
                                    return (
                                      <tr key={tbl} className="border-b border-gray-100 last:border-0 hover:bg-gray-50">
                                        <td className="px-4 py-2 font-medium text-gray-800">
                                          {tableLabels[tbl] || tbl}
                                        </td>
                                        <td className="text-right px-3 py-2 text-blue-700 font-semibold">
                                          {apiCount}
                                        </td>
                                        <td className="text-right px-3 py-2 text-green-700">
                                          {ch.inserted}
                                        </td>
                                        <td className="text-right px-3 py-2 text-amber-700">
                                          {ch.updated}
                                        </td>
                                        <td className="text-right px-4 py-2 text-gray-500">
                                          {unchanged != null && unchanged >= 0 ? unchanged : '—'}
                                        </td>
                                      </tr>
                                    );
                                  })}
                                </tbody>
                              </table>
                            </div>
                            <p className="text-xs text-gray-400 mt-1">
                              API Rows = transformed rows from Fitbit response. Unchanged = API returned data identical to what's already in the DB (dedup skipped update).
                            </p>
                          </div>
                        );
                      })()}

                      <p className="text-xs text-gray-400 mt-4">
                        Times shown are wall-clock ms per Fitbit API call (parallel within each date).
                        Sleep data is fetched in a single batch call when syncing multiple dates.
                        Fitbit rate limit: 150 calls/hour — far below the threshold for normal syncs.
                      </p>
                    </>
                  ) : (
                    <p className="text-sm text-gray-500 py-6 text-center">
                      Timing data not available for syncs before this feature was deployed.
                    </p>
                  )}
                </div>
              )}

              {/* Tab: From Fitbit API */}
              {activeTab === 'all' && (
                <div className="space-y-3">
                  <p className="text-xs text-gray-500">
                    All records currently in the database for the sync date window — regardless of
                    whether they changed during this sync run.
                  </p>
                  {data.tables.map((table) => {
                    const isExpanded = expandedTables.has(table.tableName);
                    return (
                      <div key={table.tableName} className="border border-gray-200 rounded-xl overflow-hidden">
                        <button
                          onClick={() => toggleTable(table.tableName)}
                          className="w-full flex items-center justify-between bg-gray-50 px-4 py-3 hover:bg-gray-100 transition-colors"
                        >
                          <h3 className="text-sm font-semibold text-gray-800">{table.displayName}</h3>
                          <div className="flex items-center gap-3 text-xs">
                            <span className="text-gray-600 font-medium">{table.allCount} row{table.allCount !== 1 ? 's' : ''}</span>
                            {table.allTruncated && (
                              <span className="text-amber-600 font-medium">truncated</span>
                            )}
                            <span className="text-gray-400">{isExpanded ? '▲' : '▼'}</span>
                          </div>
                        </button>

                        {isExpanded && (
                          <div className="p-4">
                            {table.allCount === 0 ? (
                              <p className="text-xs text-gray-400 italic">
                                No data in the database for this table in the sync date window.
                              </p>
                            ) : (
                              <SyncDataTable rows={table.allRows} truncated={table.allTruncated} />
                            )}
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>
              )}
            </>
          ) : (
            <p className="text-center text-sm text-gray-500 py-8">No records found.</p>
          )}
        </div>
      </div>
    </div>
  );
}

// ── Shared Helpers ─────────────────────────────────────────

function getUploadErrorMessage(error: unknown): string {
  if (error instanceof Error) return error.message;
  if (error && typeof error === 'object') {
    const obj = error as Record<string, any>;
    if (obj.detail) {
      if (typeof obj.detail === 'string') return obj.detail;
      if (Array.isArray(obj.detail)) {
        // Pydantic validation errors
        return obj.detail.map((e: any) => e.msg || JSON.stringify(e)).join('; ');
      }
      if (obj.detail?.message) return obj.detail.message;
      return JSON.stringify(obj.detail);
    }
    if (obj.message) return obj.message;
  }
  return 'An unexpected error occurred. Please try again.';
}

function StatCard({
  label,
  value,
  color,
}: {
  label: string;
  value: number;
  color: 'green' | 'blue' | 'red' | 'gray';
}) {
  const colorMap = {
    green: 'text-green-700 bg-green-50 border-green-200',
    blue: 'text-blue-700 bg-blue-50 border-blue-200',
    red: 'text-red-700 bg-red-50 border-red-200',
    gray: 'text-gray-700 bg-gray-50 border-gray-200',
  };
  return (
    <div className={clsx('rounded-lg border p-3 text-center', colorMap[color])}>
      <p className="text-2xl font-bold">{value.toLocaleString()}</p>
      <p className="text-xs font-medium mt-0.5">{label}</p>
    </div>
  );
}

function FileStatusIcon({ status }: { status: FileStatus | undefined }) {
  if (!status || status === 'pending') return <Clock className="w-4 h-4 text-gray-300 shrink-0" />;
  if (status === 'uploading') return <Loader2 className="w-4 h-4 text-primary-600 animate-spin shrink-0" />;
  if (status === 'done') return <CheckCircle2 className="w-4 h-4 text-green-500 shrink-0" />;
  return <XCircle className="w-4 h-4 text-red-500 shrink-0" />;
}

function ProgressStep({
  label,
  status,
}: {
  label: string;
  status: 'pending' | 'active' | 'done' | 'error';
}) {
  return (
    <div className="flex items-center gap-2">
      {status === 'done' && <CheckCircle2 className="w-5 h-5 text-green-500" />}
      {status === 'active' && <Loader2 className="w-5 h-5 text-primary-600 animate-spin" />}
      {status === 'error' && <XCircle className="w-5 h-5 text-red-500" />}
      {status === 'pending' && <Clock className="w-5 h-5 text-gray-300" />}
      <span
        className={clsx(
          'text-sm font-medium',
          status === 'done' && 'text-green-700',
          status === 'active' && 'text-primary-700',
          status === 'error' && 'text-red-700',
          status === 'pending' && 'text-gray-400'
        )}
      >
        {label}
      </span>
    </div>
  );
}

// ── History Row with Expandable Detail ────────────────────

function HistoryRow({
  item,
  isExpanded,
  onToggle,
}: {
  item: { jobId: number; startedAt: string; deviceType?: string; status: string; totalInserted: number; totalUpdated: number; totalErrors: number };
  isExpanded: boolean;
  onToggle: () => void;
}) {
  // Only fetch job detail when expanded
  const { data: detail, isLoading } = useJobStatus(isExpanded ? item.jobId : null);

  return (
    <>
      <tr
        onClick={onToggle}
        className={clsx(
          'cursor-pointer transition-colors',
          isExpanded ? 'bg-primary-50' : 'hover:bg-gray-50',
        )}
      >
        <td className="px-3 py-3">
          <ChevronRight
            className={clsx(
              'w-4 h-4 text-gray-400 transition-transform',
              isExpanded && 'rotate-90',
            )}
          />
        </td>
        <td className="px-6 py-3 text-gray-700">{new Date(item.startedAt).toLocaleString()}</td>
        <td className="px-6 py-3 text-gray-700">{item.deviceType ?? '—'}</td>
        <td className="px-6 py-3">
          <StatusBadge status={item.status} />
        </td>
        <td className="px-6 py-3 text-gray-700">{item.totalInserted + item.totalUpdated}</td>
        <td className="px-6 py-3 text-gray-700">{item.totalErrors}</td>
      </tr>
      {isExpanded && (
        <tr>
          <td colSpan={6} className="px-6 py-4 bg-gray-50 border-t border-gray-100">
            {isLoading ? (
              <div className="flex items-center justify-center py-6 gap-2">
                <Loader2 className="w-4 h-4 animate-spin text-gray-400" />
                <span className="text-sm text-gray-500">Loading job details...</span>
              </div>
            ) : detail ? (
              <JobDetailPanel detail={detail} />
            ) : (
              <p className="text-sm text-gray-500 text-center py-4">Unable to load job details.</p>
            )}
          </td>
        </tr>
      )}
    </>
  );
}

// ── Job Detail Panel (reusable) ──────────────────────────

function JobDetailPanel({ detail }: { detail: UploadJobDetail }) {
  const isRunning = detail.status === 'running';
  const isCompleted = detail.status === 'completed';
  const isFailed = detail.status === 'failed';

  return (
    <div className="space-y-4">
      {/* Status + timing header */}
      <div className="flex items-center gap-4 flex-wrap">
        <div className="flex items-center gap-2">
          {isRunning && <Loader2 className="w-4 h-4 text-blue-500 animate-spin" />}
          {isCompleted && <CheckCircle2 className="w-4 h-4 text-green-500" />}
          {isFailed && <XCircle className="w-4 h-4 text-red-500" />}
          <span className={clsx(
            'text-sm font-semibold',
            isRunning && 'text-blue-700',
            isCompleted && 'text-green-700',
            isFailed && 'text-red-700',
            !isRunning && !isCompleted && !isFailed && 'text-gray-700',
          )}>
            {detail.status.charAt(0).toUpperCase() + detail.status.slice(1)}
          </span>
        </div>
        {detail.startedAt && (
          <span className="text-xs text-gray-500">
            Started: {new Date(detail.startedAt).toLocaleString()}
          </span>
        )}
        {detail.completedAt && (
          <span className="text-xs text-gray-500">
            Completed: {new Date(detail.completedAt).toLocaleString()}
          </span>
        )}
        {detail.startedAt && detail.completedAt && (
          <span className="text-xs text-gray-400">
            Duration: {formatDuration(new Date(detail.startedAt), new Date(detail.completedAt))}
          </span>
        )}
      </div>

      {/* Stats summary cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        <StatCard label="Inserted" value={detail.totalInserted ?? 0} color="green" />
        <StatCard label="Updated" value={detail.totalUpdated ?? 0} color="blue" />
        <StatCard label="Skipped" value={detail.totalSkipped ?? 0} color="gray" />
        <StatCard label="Errors" value={detail.totalErrors ?? 0} color={detail.totalErrors > 0 ? 'red' : 'gray'} />
      </div>

      {/* Per-table breakdown */}
      {(detail.logs?.length ?? 0) > 0 && (
        <div>
          <h4 className="text-sm font-medium text-gray-700 mb-2">Per-Table Breakdown</h4>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            {detail.logs.map((log) => (
              <div key={log.id} className="border border-gray-200 rounded-lg p-3 bg-white">
                <p className="text-xs font-medium text-gray-500 mb-1">
                  {log.tableName.replace(/_/g, ' ')}
                </p>
                <p className="text-lg font-bold text-gray-900">
                  {(log.rowsInserted + log.rowsUpdated).toLocaleString()}
                </p>
                <p className="text-xs text-gray-400">
                  {log.rowsInserted} new, {log.rowsUpdated} updated
                  {log.rowsSkipped > 0 && `, ${log.rowsSkipped} skipped`}
                  {log.rowsErrored > 0 && (
                    <span className="text-red-500">, {log.rowsErrored} err</span>
                  )}
                </p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Error messages list */}
      {(detail.errorMessages?.length ?? 0) > 0 && (
        <div className="bg-red-50 border border-red-200 rounded-lg p-3">
          <p className="text-sm font-medium text-red-800 mb-1">
            Errors ({detail.errorMessages.length})
          </p>
          <ul className="text-xs text-red-700 space-y-1 max-h-32 overflow-y-auto">
            {detail.errorMessages.map((err, i) => (
              <li key={i} className="flex items-start gap-1.5">
                <AlertCircle className="w-3 h-3 text-red-500 shrink-0 mt-0.5" />
                {err}
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Sync metadata — steps */}
      {(detail.syncMetadata?.steps?.length ?? 0) > 0 && (
        <div>
          <h4 className="text-sm font-medium text-gray-700 mb-2">Processing Steps</h4>
          <div className="space-y-1">
            {detail.syncMetadata!.steps!.map((step, i) => (
              <div
                key={i}
                className={clsx(
                  'flex items-start gap-2 px-3 py-1.5 rounded text-sm',
                  step.status === 'error' && 'bg-red-50',
                  step.status === 'warning' && 'bg-yellow-50',
                )}
              >
                {step.status === 'success' && <CheckCircle2 className="w-4 h-4 text-green-500 shrink-0 mt-0.5" />}
                {step.status === 'error' && <AlertCircle className="w-4 h-4 text-red-500 shrink-0 mt-0.5" />}
                {step.status === 'warning' && <AlertTriangle className="w-4 h-4 text-yellow-500 shrink-0 mt-0.5" />}
                {!step.status && <Info className="w-4 h-4 text-gray-400 shrink-0 mt-0.5" />}
                <div className="min-w-0">
                  <span className="text-gray-800">{step.label}</span>
                  {step.detail && (
                    <p className="text-xs text-gray-500 font-mono truncate" title={step.detail}>
                      {step.detail}
                    </p>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Running indicator */}
      {isRunning && (
        <div className="flex items-center gap-2 text-sm text-blue-600">
          <Loader2 className="w-4 h-4 animate-spin" />
          Processing... This page auto-refreshes every 3 seconds.
        </div>
      )}
    </div>
  );
}

function formatDuration(start: Date, end: Date): string {
  const seconds = Math.round((end.getTime() - start.getTime()) / 1000);
  if (seconds < 60) return `${seconds}s`;
  const minutes = Math.floor(seconds / 60);
  const remaining = seconds % 60;
  return `${minutes}m ${remaining}s`;
}

function StatusBadge({ status }: { status: string }) {
  const styles: Record<string, string> = {
    completed: 'bg-green-100 text-green-700',
    success: 'bg-green-100 text-green-700',
    running: 'bg-blue-100 text-blue-700',
    queued: 'bg-yellow-100 text-yellow-700',
    failed: 'bg-red-100 text-red-700',
  };
  return (
    <span
      className={clsx(
        'inline-flex px-2 py-0.5 text-xs font-medium rounded-full',
        styles[status] ?? 'bg-gray-100 text-gray-700'
      )}
    >
      {status}
    </span>
  );
}
