import { useState, useCallback, useRef, useEffect } from 'react';
import { useAuth } from '@/components/AuthProvider';
import { useUploadFiles, useUploadHistory, useActiveSources, useJobStatus, type UploadFilesResult } from '@/hooks/useUpload';
import type { UploadJobDetail } from '@/services/upload-service';
import {
  useUserSyncDevices,
  useConnectDevice,
  useDisconnectDevice,
  useUpdateSyncConfig,
  useSetManualCredentials,
  useTriggerSync,
  useSyncHistory,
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
  ChevronDown,
  ChevronUp,
  X,
  Info,
  ChevronRight,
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
  { id: 'fitbit', name: 'Fitbit', description: 'Sync activity, heart rate, sleep, and weight data' },
  { id: 'google_fit', name: 'Google Fit', description: 'Health Connect / Google Fit data sync' },
  { id: 'apple_health', name: 'Apple HealthKit', description: 'Sync data from Apple Health' },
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
  const [activeTab, setActiveTab] = useState<'upload' | 'sync'>('upload');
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
  const { data: devices = [], isLoading } = useUserSyncDevices(userId);
  const [selectedDeviceId, setSelectedDeviceId] = useState<string | null>(null);

  if (isLoading) {
    return (
      <div className="flex justify-center py-12">
        <Loader2 className="w-6 h-6 animate-spin text-gray-400" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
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
                onSelect={() => setSelectedDeviceId(device?.id ?? null)}
                isSelected={selectedDeviceId === device?.id}
              />
            );
          })}
        </div>
      </div>

      {selectedDeviceId && userId && (
        <SyncHistoryPanel userId={userId} deviceId={selectedDeviceId} />
      )}
    </div>
  );
}

// ── Device Connection Card ─────────────────────────────────

function DeviceConnectionCard({
  provider,
  device,
  userId,
  onSelect,
  isSelected,
}: {
  provider: (typeof SYNC_PROVIDERS)[number];
  device: DeviceWithSync | undefined;
  userId: string;
  onSelect: () => void;
  isSelected: boolean;
}) {
  const [showCredentials, setShowCredentials] = useState(false);
  const connectMutation = useConnectDevice();
  const disconnectMutation = useDisconnectDevice();
  const updateSyncMutation = useUpdateSyncConfig();
  const triggerSyncMutation = useTriggerSync();

  const isConnected = device?.connectionStatus === 'connected';

  const handleConnect = async () => {
    await connectMutation.mutateAsync({
      userId,
      data: {
        provider: provider.id as any,
        authorizationCode: 'manual_connect',
      },
    });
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

  const handleSyncNow = async () => {
    if (!device) return;
    await triggerSyncMutation.mutateAsync({ userId, deviceId: device.id });
  };

  return (
    <div
      className={clsx(
        'bg-white rounded-xl border shadow-sm p-5 transition-colors',
        isSelected ? 'border-primary-500 ring-1 ring-primary-200' : 'border-gray-200'
      )}
    >
      {/* Header */}
      <div className="flex items-start justify-between mb-3">
        <div>
          <h3 className="font-semibold text-gray-900">{provider.name}</h3>
          <p className="text-xs text-gray-500 mt-0.5">{provider.description}</p>
        </div>
        {isConnected ? (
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

      {/* Connected device controls */}
      {isConnected && device && (
        <div className="space-y-3 border-t border-gray-100 pt-3">
          {/* Auto-sync toggle */}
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

          {/* Frequency selector */}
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

          {/* Last sync info */}
          {device.lastSyncAt && (
            <p className="text-xs text-gray-400">
              Last synced: {new Date(device.lastSyncAt).toLocaleString()}
            </p>
          )}
          {device.lastSyncStatus === 'failed' && device.lastSyncError && (
            <p className="text-xs text-red-500">Error: {device.lastSyncError}</p>
          )}

          {/* Actions */}
          <div className="flex gap-2 pt-1">
            <button
              onClick={handleSyncNow}
              disabled={triggerSyncMutation.isPending}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium bg-primary-50 text-primary-700 rounded-lg hover:bg-primary-100 disabled:opacity-50 transition-colors"
            >
              {triggerSyncMutation.isPending ? (
                <Loader2 className="w-3 h-3 animate-spin" />
              ) : (
                <Play className="w-3 h-3" />
              )}
              Sync Now
            </button>
            <button
              onClick={() => onSelect()}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium text-gray-600 rounded-lg hover:bg-gray-100 transition-colors"
            >
              <Clock className="w-3 h-3" />
              History
            </button>
            <button
              onClick={handleDisconnect}
              disabled={disconnectMutation.isPending}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium text-red-600 rounded-lg hover:bg-red-50 disabled:opacity-50 transition-colors ml-auto"
            >
              <Trash2 className="w-3 h-3" />
              Disconnect
            </button>
          </div>

          {device.hasApiCredentials && (
            <p className="text-xs text-green-600 flex items-center gap-1">
              <CheckCircle2 className="w-3 h-3" />
              API credentials configured
            </p>
          )}
        </div>
      )}

      {/* Not connected — options to connect */}
      {!isConnected && (
        <div className="space-y-3 border-t border-gray-100 pt-3">
          <button
            onClick={handleConnect}
            disabled={connectMutation.isPending}
            className="w-full inline-flex items-center justify-center gap-2 px-4 py-2 text-sm font-medium bg-primary-600 text-white rounded-lg hover:bg-primary-700 disabled:opacity-50 transition-colors"
          >
            {connectMutation.isPending ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <Wifi className="w-4 h-4" />
            )}
            Connect via OAuth
          </button>

          <button
            onClick={() => setShowCredentials(!showCredentials)}
            className="w-full flex items-center justify-center gap-1 text-xs text-gray-500 hover:text-gray-700"
          >
            {showCredentials ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
            Enter Credentials Manually
          </button>

          {showCredentials && device && (
            <ManualCredentialsForm userId={userId} deviceId={device.id} />
          )}

          {showCredentials && !device && (
            <p className="text-xs text-gray-400 text-center">
              Click "Connect via OAuth" first to create the device record, then add credentials.
            </p>
          )}
        </div>
      )}
    </div>
  );
}

// ── Manual Credentials Form ────────────────────────────────

function ManualCredentialsForm({ userId, deviceId }: { userId: string; deviceId: string }) {
  const [apiBaseUrl, setApiBaseUrl] = useState('');
  const [clientId, setClientId] = useState('');
  const [clientSecret, setClientSecret] = useState('');
  const [apiKey, setApiKey] = useState('');
  const setCredsMutation = useSetManualCredentials();

  const handleSave = async () => {
    await setCredsMutation.mutateAsync({
      userId,
      deviceId,
      creds: {
        ...(apiBaseUrl && { apiBaseUrl }),
        ...(clientId && { clientId }),
        ...(clientSecret && { clientSecret }),
        ...(apiKey && { apiKey }),
      },
    });
  };

  return (
    <div className="space-y-2 bg-gray-50 rounded-lg p-3">
      <input
        type="text"
        placeholder="API Base URL"
        value={apiBaseUrl}
        onChange={(e) => setApiBaseUrl(e.target.value)}
        className="w-full text-xs border border-gray-300 rounded px-2.5 py-1.5 focus:ring-primary-500 focus:border-primary-500"
      />
      <input
        type="text"
        placeholder="Client ID"
        value={clientId}
        onChange={(e) => setClientId(e.target.value)}
        className="w-full text-xs border border-gray-300 rounded px-2.5 py-1.5 focus:ring-primary-500 focus:border-primary-500"
      />
      <input
        type="password"
        placeholder="Client Secret"
        value={clientSecret}
        onChange={(e) => setClientSecret(e.target.value)}
        className="w-full text-xs border border-gray-300 rounded px-2.5 py-1.5 focus:ring-primary-500 focus:border-primary-500"
      />
      <input
        type="password"
        placeholder="API Key"
        value={apiKey}
        onChange={(e) => setApiKey(e.target.value)}
        className="w-full text-xs border border-gray-300 rounded px-2.5 py-1.5 focus:ring-primary-500 focus:border-primary-500"
      />
      <button
        onClick={handleSave}
        disabled={setCredsMutation.isPending || (!apiBaseUrl && !clientId && !clientSecret && !apiKey)}
        className="w-full inline-flex items-center justify-center gap-1.5 px-3 py-1.5 text-xs font-medium bg-primary-600 text-white rounded hover:bg-primary-700 disabled:opacity-50 transition-colors"
      >
        {setCredsMutation.isPending ? <Loader2 className="w-3 h-3 animate-spin" /> : null}
        Save Credentials
      </button>
      {setCredsMutation.isError && (
        <p className="text-xs text-red-500">Failed to save credentials.</p>
      )}
      {setCredsMutation.isSuccess && (
        <p className="text-xs text-green-600">Credentials saved successfully.</p>
      )}
    </div>
  );
}

// ── Sync History Panel ─────────────────────────────────────

function SyncHistoryPanel({ userId, deviceId }: { userId: string; deviceId: string }) {
  const { data: history = [], isLoading } = useSyncHistory(userId, deviceId);

  return (
    <div className="bg-white rounded-xl border border-gray-200 shadow-sm">
      <div className="px-6 py-4 border-b border-gray-200">
        <h2 className="text-lg font-semibold text-gray-900">Sync History</h2>
      </div>
      {isLoading ? (
        <div className="flex justify-center py-8">
          <Loader2 className="w-5 h-5 animate-spin text-gray-400" />
        </div>
      ) : !history.length ? (
        <div className="p-8 text-center text-sm text-gray-500">No sync history yet.</div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-gray-50">
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Time</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Platform</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Status</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Metrics</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Error</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {history.map((entry) => (
                <tr key={entry.syncId} className="hover:bg-gray-50">
                  <td className="px-6 py-3 text-gray-700">
                    {entry.startedAt ? new Date(entry.startedAt).toLocaleString() : '—'}
                  </td>
                  <td className="px-6 py-3 text-gray-700 capitalize">{entry.platform.replace('_', ' ')}</td>
                  <td className="px-6 py-3">
                    <StatusBadge status={entry.status} />
                  </td>
                  <td className="px-6 py-3 text-gray-700">{entry.metricsSynced}</td>
                  <td className="px-6 py-3 text-gray-500 text-xs max-w-[200px] truncate">
                    {entry.error || '—'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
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
