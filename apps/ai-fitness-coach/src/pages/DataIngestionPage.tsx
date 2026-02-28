import { Component, useState, type ErrorInfo, type ReactNode } from 'react';
import {
  Database,
  HardDrive,
  Cpu,
  BarChart3,
  Plus,
  Pencil,
  Trash2,
  Check,
  X,
  ChevronRight,
  RefreshCw,
  Loader2,
  History,
  AlertCircle,
  Clock,
  Layers,
  Info,
  FolderOpen,
  FileText,
} from 'lucide-react';
import {
  useIngestionSources,
  useCreateIngestionSource,
  useUpdateIngestionSource,
  useDeleteIngestionSource,
  useDeviceTypes,
  useCreateDeviceType,
  useDeleteDeviceType,
  useDataOverview,
  useSyncSource,
  useIngestionJobs,
  useIngestionJob,
  useCleanupStaleJobs,
  useStagingStats,
  useCleanupStaging,
} from '@/hooks/useDevice';
import type {
  IngestionSource,
  CreateIngestionSourceDto,
  CreateDeviceTypeDto,
  IngestionJob,
  SyncMetadata,
  SyncStep,
} from '@/types/device';

type Tab = 'sources' | 'device-types' | 'overview' | 'sync-history' | 'staging';

const tabs: { id: Tab; label: string; icon: typeof Database }[] = [
  { id: 'sources', label: 'Ingestion Sources', icon: HardDrive },
  { id: 'device-types', label: 'Device Types', icon: Cpu },
  { id: 'overview', label: 'Data Overview', icon: BarChart3 },
  { id: 'sync-history', label: 'Sync History', icon: History },
  { id: 'staging', label: 'Staging Data', icon: Layers },
];

function getErrorMessage(err: unknown): string {
  if (err && typeof err === 'object') {
    const obj = err as Record<string, any>;
    // FastAPI HTTPException format: { detail: "..." } or { detail: { error: { message: "..." } } }
    if (obj.detail) {
      if (typeof obj.detail === 'string') return obj.detail;
      if (obj.detail?.error?.message) return obj.detail.error.message;
      if (obj.detail?.message) return obj.detail.message;
      return JSON.stringify(obj.detail);
    }
    // Health service error format: { error: { message: "..." } }
    if (obj.error?.message) return obj.error.message;
    if (obj.message) return obj.message;
  }
  return 'An unexpected error occurred';
}

function QueryErrorBanner({ error, label }: { error: unknown; label?: string }) {
  const message = getErrorMessage(error);
  const prefix = label ? `${label}: ` : '';
  return (
    <div className="bg-red-50 border border-red-200 rounded-lg p-4 mb-4 flex items-start gap-3">
      <AlertCircle className="w-5 h-5 text-red-500 flex-shrink-0 mt-0.5" />
      <div>
        <p className="text-sm font-medium text-red-800">{prefix}Failed to load data</p>
        <p className="text-sm text-red-600 mt-1">{message}</p>
      </div>
    </div>
  );
}

export default function DataIngestionPage() {
  return (
    <DataIngestionErrorBoundary>
      <DataIngestionPageContent />
    </DataIngestionErrorBoundary>
  );
}

function DataIngestionPageContent() {
  const [activeTab, setActiveTab] = useState<Tab>('sources');

  return (
    <div>
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-900">Data Ingestion</h1>
        <p className="mt-1 text-sm text-gray-500">
          Manage wearable device data sources, device types, and monitor ingested data.
        </p>
      </div>

      {/* Tab navigation */}
      <div className="border-b border-gray-200 mb-6">
        <nav className="-mb-px flex space-x-8">
          {tabs.map((tab) => (
            <button
              type="button"
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`flex items-center gap-2 py-3 px-1 border-b-2 text-sm font-medium transition-colors ${
                activeTab === tab.id
                  ? 'border-primary-500 text-primary-600'
                  : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
              }`}
            >
              <tab.icon className="w-4 h-4" />
              {tab.label}
            </button>
          ))}
        </nav>
      </div>

      {/* Tab content */}
      {activeTab === 'sources' && <SourcesTab onSyncStarted={() => setActiveTab('sync-history')} />}
      {activeTab === 'device-types' && <DeviceTypesTab />}
      {activeTab === 'overview' && <OverviewTab />}
      {activeTab === 'sync-history' && <SyncHistoryTab />}
      {activeTab === 'staging' && <StagingTab />}
    </div>
  );
}

// ── Sources Tab ────────────────────────────────────────────

function SourcesTab({ onSyncStarted }: { onSyncStarted: () => void }) {
  const { data: sources = [], isLoading, isError, error: queryError } = useIngestionSources();
  const createMutation = useCreateIngestionSource();
  const updateMutation = useUpdateIngestionSource();
  const deleteMutation = useDeleteIngestionSource();
  const syncMutation = useSyncSource();
  const [showForm, setShowForm] = useState(false);
  const [editingSource, setEditingSource] = useState<IngestionSource | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [showSyncModal, setShowSyncModal] = useState(false);
  const [syncSourceId, setSyncSourceId] = useState<number | null>(null);

  const handleSubmit = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    setError(null);
    const form = new FormData(e.currentTarget);
    const data: CreateIngestionSourceDto = {
      sourceName: form.get('source_name') as string,
      storageType: form.get('storage_type') as 'local' | 'gcs' | 's3' | 'azure_blob',
      basePath: form.get('base_path') as string,
      userFolderPattern: (form.get('user_folder_pattern') as string) || '{user_id}',
      isActive: form.get('is_active') === 'on',
      description: (form.get('description') as string) || undefined,
    };

    try {
      if (editingSource) {
        await updateMutation.mutateAsync({ id: editingSource.sourceId, data });
      } else {
        await createMutation.mutateAsync(data);
      }
      setShowForm(false);
      setEditingSource(null);
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const handleSync = async () => {
    if (!syncSourceId) return;
    setError(null);
    try {
      await syncMutation.mutateAsync({ sourceId: syncSourceId });
      // Sync started successfully - switch to Sync History tab to monitor
      setShowSyncModal(false);
      onSyncStarted();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const saving = createMutation.isPending || updateMutation.isPending;

  const storageTypeColors: Record<string, string> = {
    local: 'bg-gray-100 text-gray-700',
    gcs: 'bg-blue-100 text-blue-700',
    s3: 'bg-orange-100 text-orange-700',
    azure_blob: 'bg-purple-100 text-purple-700',
  };

  if (isLoading) return <LoadingSkeleton />;
  if (isError) return <QueryErrorBanner error={queryError} label="Ingestion Sources" />;

  const activeSources = sources.filter((s) => s.isActive);

  return (
    <div>
      <div className="flex justify-between items-center mb-4">
        <h2 className="text-lg font-semibold text-gray-900">Ingestion Sources</h2>
        <div className="flex gap-3">
          <button
            type="button"
            onClick={() => {
              setSyncSourceId(activeSources[0]?.sourceId ?? null);
              setError(null);
              setShowSyncModal(true);
            }}
            disabled={activeSources.length === 0}
            className="flex items-center gap-2 px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 text-sm disabled:opacity-50 disabled:cursor-not-allowed"
          >
            <RefreshCw className="w-4 h-4" /> Synchronize Wearable Data
          </button>
          <button
            type="button"
            onClick={() => { setEditingSource(null); setError(null); setShowForm(true); }}
            className="flex items-center gap-2 px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 text-sm"
          >
            <Plus className="w-4 h-4" /> Add Source
          </button>
        </div>
      </div>

      {/* Sync Modal */}
      {showSyncModal && (
        <div className="bg-white border border-gray-200 rounded-lg p-6 mb-6">
          <h3 className="text-md font-medium mb-4 flex items-center gap-2">
            <RefreshCw className="w-5 h-5 text-green-600" />
            Synchronize Wearable Data
          </h3>
          <div>
            <p className="text-sm text-gray-600 mb-4">
              Read CSV files from the selected ingestion source and ingest data into the database.
              Supports multiple device types (Fitbit, Apple Watch, Garmin) via auto-detected subfolders.
              The job will run in the background — you can monitor progress in the Sync History tab.
            </p>
            <div className="mb-4">
              <label className="block text-sm font-medium text-gray-700 mb-1">Select Source</label>
              <select
                value={syncSourceId || ''}
                onChange={(e) => setSyncSourceId(Number(e.target.value))}
                className="w-full max-w-sm px-3 py-2 border border-gray-300 rounded-md text-sm"
              >
                {activeSources.map((s) => (
                  <option key={s.sourceId} value={s.sourceId}>
                    {s.sourceName} — {s.storageType}: {s.basePath}
                  </option>
                ))}
              </select>
            </div>
            {error && <p className="text-sm text-red-600 mb-3">{error}</p>}
            <div className="flex gap-3">
              <button
                type="button"
                onClick={handleSync}
                disabled={!syncSourceId || syncMutation.isPending}
                className="px-4 py-2 bg-green-600 text-white rounded-md text-sm hover:bg-green-700 disabled:opacity-50"
              >
                {syncMutation.isPending ? 'Starting...' : 'Start Synchronization'}
              </button>
              <button
                type="button"
                onClick={() => { setShowSyncModal(false); setError(null); }}
                className="px-4 py-2 border border-gray-300 rounded-md text-sm text-gray-700 hover:bg-gray-50"
              >
                Cancel
              </button>
            </div>
          </div>
        </div>
      )}

      {showForm && (
        <div className="bg-white border border-gray-200 rounded-lg p-6 mb-6">
          <h3 className="text-md font-medium mb-4">
            {editingSource ? 'Edit Source' : 'New Ingestion Source'}
          </h3>
          <form onSubmit={handleSubmit} className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Source Name</label>
              <input
                name="source_name"
                defaultValue={editingSource?.sourceName || ''}
                required
                className="w-full px-3 py-2 border border-gray-300 rounded-md text-sm"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Storage Type</label>
              <select
                name="storage_type"
                defaultValue={editingSource?.storageType || 'local'}
                className="w-full px-3 py-2 border border-gray-300 rounded-md text-sm"
              >
                <option value="local">Local Filesystem</option>
                <option value="gcs">Google Cloud Storage</option>
                <option value="s3">AWS S3</option>
                <option value="azure_blob">Azure Blob Storage</option>
              </select>
            </div>
            <div className="md:col-span-2">
              <label className="block text-sm font-medium text-gray-700 mb-1">Base Path</label>
              <input
                name="base_path"
                defaultValue={editingSource?.basePath || ''}
                required
                placeholder="gs://bucket/raw/ or /data/raw/"
                className="w-full px-3 py-2 border border-gray-300 rounded-md text-sm"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">User Folder Pattern</label>
              <input
                name="user_folder_pattern"
                defaultValue={editingSource?.userFolderPattern || '{user_id}'}
                className="w-full px-3 py-2 border border-gray-300 rounded-md text-sm"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Description</label>
              <input
                name="description"
                defaultValue={editingSource?.description || ''}
                className="w-full px-3 py-2 border border-gray-300 rounded-md text-sm"
              />
            </div>
            <div className="flex items-center gap-2">
              <input
                type="checkbox"
                name="is_active"
                defaultChecked={editingSource?.isActive ?? true}
                className="rounded border-gray-300"
              />
              <label className="text-sm text-gray-700">Active</label>
            </div>
            <div className="md:col-span-2">
              {error && <p className="text-sm text-red-600 mb-2">{error}</p>}
              <div className="flex gap-3 justify-end">
                <button
                  type="button"
                  onClick={() => { setShowForm(false); setEditingSource(null); setError(null); }}
                  className="px-4 py-2 border border-gray-300 rounded-md text-sm text-gray-700 hover:bg-gray-50"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={saving}
                  className="px-4 py-2 bg-primary-600 text-white rounded-md text-sm hover:bg-primary-700 disabled:opacity-50"
                >
                  {saving ? 'Saving...' : editingSource ? 'Update' : 'Create'}
                </button>
              </div>
            </div>
          </form>
        </div>
      )}

      <div className="bg-white border border-gray-200 rounded-lg overflow-hidden">
        <table className="min-w-full divide-y divide-gray-200">
          <thead className="bg-gray-50">
            <tr>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Name</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Type</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Base Path</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Status</th>
              <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-200">
            {sources.length === 0 ? (
              <tr>
                <td colSpan={5} className="px-6 py-8 text-center text-sm text-gray-500">
                  No ingestion sources configured. Add one to get started.
                </td>
              </tr>
            ) : (
              sources.map((source) => (
                <tr key={source.sourceId} className="hover:bg-gray-50">
                  <td className="px-6 py-4 text-sm font-medium text-gray-900">{source.sourceName}</td>
                  <td className="px-6 py-4">
                    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${storageTypeColors[source.storageType] || 'bg-gray-100 text-gray-700'}`}>
                      {source.storageType}
                    </span>
                  </td>
                  <td className="px-6 py-4 text-sm text-gray-500 font-mono truncate max-w-xs">{source.basePath}</td>
                  <td className="px-6 py-4">
                    {source.isActive ? (
                      <span className="inline-flex items-center gap-1 text-xs text-green-700"><Check className="w-3 h-3" /> Active</span>
                    ) : (
                      <span className="inline-flex items-center gap-1 text-xs text-gray-500"><X className="w-3 h-3" /> Inactive</span>
                    )}
                  </td>
                  <td className="px-6 py-4 text-right">
                    <button
                      type="button"
                      onClick={() => { setEditingSource(source); setError(null); setShowForm(true); }}
                      className="text-gray-400 hover:text-gray-600 mr-3"
                    >
                      <Pencil className="w-4 h-4" />
                    </button>
                    <button
                      type="button"
                      onClick={() => {
                        if (confirm(`Delete source "${source.sourceName}"?`)) {
                          deleteMutation.mutate(source.sourceId);
                        }
                      }}
                      className="text-gray-400 hover:text-red-600"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}

// ── Device Types Tab ───────────────────────────────────────

function DeviceTypesTab() {
  const { data: types = [], isLoading, isError, error: queryError } = useDeviceTypes();
  const createMutation = useCreateDeviceType();
  const deleteMutation = useDeleteDeviceType();
  const [showForm, setShowForm] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    setError(null);
    const form = new FormData(e.currentTarget);
    const data: CreateDeviceTypeDto = {
      manufacturer: form.get('manufacturer') as string,
      model: form.get('model') as string,
      hasHrSensor: form.get('has_hr_sensor') === 'on',
      hasGps: form.get('has_gps') === 'on',
      hasSleepTracking: form.get('has_sleep_tracking') === 'on',
      hasWeightSync: form.get('has_weight_sync') === 'on',
      releaseYear: form.get('release_year') ? Number(form.get('release_year')) : undefined,
    };
    try {
      await createMutation.mutateAsync(data);
      setShowForm(false);
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  if (isLoading) return <LoadingSkeleton />;
  if (isError) return <QueryErrorBanner error={queryError} label="Device Types" />;

  return (
    <div>
      <div className="flex justify-between items-center mb-4">
        <h2 className="text-lg font-semibold text-gray-900">Device Types</h2>
        <button
          type="button"
          onClick={() => { setError(null); setShowForm(true); }}
          className="flex items-center gap-2 px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 text-sm"
        >
          <Plus className="w-4 h-4" /> Add Device Type
        </button>
      </div>

      {showForm && (
        <div className="bg-white border border-gray-200 rounded-lg p-6 mb-6">
          <h3 className="text-md font-medium mb-4">New Device Type</h3>
          <form onSubmit={handleSubmit} className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Manufacturer</label>
              <input name="manufacturer" required className="w-full px-3 py-2 border border-gray-300 rounded-md text-sm" />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Model</label>
              <input name="model" required className="w-full px-3 py-2 border border-gray-300 rounded-md text-sm" />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Release Year</label>
              <input name="release_year" type="number" className="w-full px-3 py-2 border border-gray-300 rounded-md text-sm" />
            </div>
            <div className="flex flex-wrap items-center gap-4 pt-6">
              <label className="flex items-center gap-2 text-sm">
                <input type="checkbox" name="has_hr_sensor" className="rounded border-gray-300" /> HR Sensor
              </label>
              <label className="flex items-center gap-2 text-sm">
                <input type="checkbox" name="has_gps" className="rounded border-gray-300" /> GPS
              </label>
              <label className="flex items-center gap-2 text-sm">
                <input type="checkbox" name="has_sleep_tracking" className="rounded border-gray-300" /> Sleep
              </label>
              <label className="flex items-center gap-2 text-sm">
                <input type="checkbox" name="has_weight_sync" className="rounded border-gray-300" /> Weight
              </label>
            </div>
            <div className="md:col-span-2">
              {error && <p className="text-sm text-red-600 mb-2">{error}</p>}
              <div className="flex gap-3 justify-end">
                <button type="button" onClick={() => { setShowForm(false); setError(null); }} className="px-4 py-2 border border-gray-300 rounded-md text-sm text-gray-700 hover:bg-gray-50">Cancel</button>
                <button
                  type="submit"
                  disabled={createMutation.isPending}
                  className="px-4 py-2 bg-primary-600 text-white rounded-md text-sm hover:bg-primary-700 disabled:opacity-50"
                >
                  {createMutation.isPending ? 'Saving...' : 'Create'}
                </button>
              </div>
            </div>
          </form>
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {types.length === 0 ? (
          <div className="col-span-full text-center py-8 text-sm text-gray-500 bg-white rounded-lg border border-gray-200">
            No device types configured. Add one to get started.
          </div>
        ) : (
          types.map((dt) => (
            <div key={dt.deviceTypeId} className="bg-white border border-gray-200 rounded-lg p-4">
              <div className="flex justify-between items-start mb-3">
                <div>
                  <h3 className="font-medium text-gray-900">{dt.manufacturer}</h3>
                  <p className="text-sm text-gray-500">{dt.model}</p>
                </div>
                <button
                  type="button"
                  onClick={() => {
                    if (confirm(`Delete "${dt.manufacturer} ${dt.model}"?`)) {
                      deleteMutation.mutate(dt.deviceTypeId);
                    }
                  }}
                  className="text-gray-400 hover:text-red-600"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
              <div className="flex flex-wrap gap-2">
                {dt.hasHrSensor && <Badge label="HR Sensor" color="red" />}
                {dt.hasGps && <Badge label="GPS" color="blue" />}
                {dt.hasSleepTracking && <Badge label="Sleep" color="purple" />}
                {dt.hasWeightSync && <Badge label="Weight" color="green" />}
              </div>
              {dt.releaseYear && (
                <p className="mt-2 text-xs text-gray-400">Released {dt.releaseYear}</p>
              )}
            </div>
          ))
        )}
      </div>
    </div>
  );
}

// ── Data Overview Tab ──────────────────────────────────────

function OverviewTab() {
  const { data: overview, isLoading, isError, error: queryError } = useDataOverview();

  if (isLoading) return <LoadingSkeleton />;
  if (isError) return <QueryErrorBanner error={queryError} label="Data Overview" />;
  if (!overview) return <p className="text-sm text-gray-500">No data available.</p>;

  const formatNumber = (n: number) => n.toLocaleString();

  const tableColors: Record<string, string> = {
    daily_activity: 'bg-blue-50 border-blue-200',
    hourly_activity: 'bg-indigo-50 border-indigo-200',
    minute_activity: 'bg-purple-50 border-purple-200',
    sleep_daily: 'bg-violet-50 border-violet-200',
    sleep_minute: 'bg-fuchsia-50 border-fuchsia-200',
    heartrate: 'bg-red-50 border-red-200',
    weight_log: 'bg-green-50 border-green-200',
  };

  return (
    <div>
      <div className="mb-6">
        <div className="bg-white border border-gray-200 rounded-lg p-6">
          <div className="flex items-center gap-3 mb-2">
            <Database className="w-6 h-6 text-primary-600" />
            <h2 className="text-lg font-semibold text-gray-900">Data Overview</h2>
          </div>
          <p className="text-3xl font-bold text-gray-900">{formatNumber(overview.totalUsers)}</p>
          <p className="text-sm text-gray-500">Registered device users</p>
        </div>
      </div>

      <h3 className="text-md font-medium text-gray-700 mb-4">Fact Tables</h3>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
        {overview.tables.map((t) => (
          <div key={t.tableName} className={`border rounded-lg p-4 ${tableColors[t.tableName] || 'bg-gray-50 border-gray-200'}`}>
            <h4 className="text-sm font-medium text-gray-700 mb-2">
              {t.tableName.replace(/_/g, ' ')}
            </h4>
            <p className="text-2xl font-bold text-gray-900">{formatNumber(t.rowCount)}</p>
            <p className="text-xs text-gray-500 mt-1">rows</p>
            {t.earliestDate && (
              <p className="text-xs text-gray-400 mt-2">
                {t.earliestDate.split('T')[0]} - {t.latestDate?.split('T')[0]}
              </p>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

// ── Sync History Tab ───────────────────────────────────────

function SyncHistoryTab() {
  const { data: sources = [] } = useIngestionSources();
  const [page, setPage] = useState(1);
  const [filterSourceId, setFilterSourceId] = useState<number | undefined>(undefined);
  const [filterStatus, setFilterStatus] = useState<string | undefined>(undefined);
  const [selectedJobId, setSelectedJobId] = useState<number | null>(null);
  const [showStaleCleanup, setShowStaleCleanup] = useState(false);
  const [staleThreshold, setStaleThreshold] = useState(60);
  const [cleanupResult, setCleanupResult] = useState<{ count: number; ids: number[] } | null>(null);
  const staleCleanupMutation = useCleanupStaleJobs();

  const { data: jobsData, isLoading, isError, error: queryError } = useIngestionJobs({
    source_id: filterSourceId,
    status: filterStatus,
    page,
    limit: 15,
  });
  const { data: jobDetail, isLoading: detailLoading } = useIngestionJob(selectedJobId);

  const jobs = jobsData?.items || [];
  const totalPages = jobsData?.pages || 1;
  const hasRunning = jobs.some((j) => j.status === 'running');

  const sourceName = (sourceId: number) => {
    const s = sources.find((src) => src.sourceId === sourceId);
    return s ? s.sourceName : `Source #${sourceId}`;
  };

  const formatDuration = (start: string, end: string | null) => {
    if (!end) return 'In progress...';
    const ms = new Date(end).getTime() - new Date(start).getTime();
    if (ms < 1000) return `${ms}ms`;
    const secs = Math.round(ms / 1000);
    if (secs < 60) return `${secs}s`;
    const mins = Math.floor(secs / 60);
    const rem = secs % 60;
    return `${mins}m ${rem}s`;
  };

  const statusBadge = (status: string) => {
    switch (status) {
      case 'running':
        return (
          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium bg-blue-100 text-blue-700">
            <Loader2 className="w-3 h-3 animate-spin" /> Running
          </span>
        );
      case 'completed':
        return (
          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-700">
            <Check className="w-3 h-3" /> Completed
          </span>
        );
      case 'failed':
        return (
          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium bg-red-100 text-red-700">
            <AlertCircle className="w-3 h-3" /> Failed
          </span>
        );
      default:
        return <span className="text-xs text-gray-500">{status}</span>;
    }
  };

  if (isLoading) return <LoadingSkeleton />;
  if (isError) return <QueryErrorBanner error={queryError} label="Sync History" />;

  return (
    <div>
      <div className="flex justify-between items-center mb-4">
        <h2 className="text-lg font-semibold text-gray-900 flex items-center gap-2">
          Sync History
          {hasRunning && (
            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium bg-blue-100 text-blue-700">
              <Loader2 className="w-3 h-3 animate-spin" /> Live
            </span>
          )}
        </h2>
        <div className="flex gap-3">
          <select
            value={filterSourceId ?? ''}
            onChange={(e) => {
              setFilterSourceId(e.target.value ? Number(e.target.value) : undefined);
              setPage(1);
            }}
            className="px-3 py-1.5 border border-gray-300 rounded-md text-sm"
          >
            <option value="">All Sources</option>
            {sources.map((s) => (
              <option key={s.sourceId} value={s.sourceId}>{s.sourceName}</option>
            ))}
          </select>
          <select
            value={filterStatus ?? ''}
            onChange={(e) => {
              setFilterStatus(e.target.value || undefined);
              setPage(1);
            }}
            className="px-3 py-1.5 border border-gray-300 rounded-md text-sm"
          >
            <option value="">All Statuses</option>
            <option value="running">Running</option>
            <option value="completed">Completed</option>
            <option value="failed">Failed</option>
          </select>
          <button
            type="button"
            onClick={() => { setShowStaleCleanup(!showStaleCleanup); setCleanupResult(null); }}
            className={`flex items-center gap-2 px-3 py-1.5 rounded-md text-sm border ${
              showStaleCleanup
                ? 'bg-amber-100 border-amber-300 text-amber-800'
                : 'border-gray-300 text-gray-700 hover:bg-gray-50'
            }`}
          >
            <AlertCircle className="w-4 h-4" /> Stale Jobs
          </button>
        </div>
      </div>

      {/* Stale Job Cleanup */}
      {showStaleCleanup && (
        <div className="bg-amber-50 border border-amber-200 rounded-lg p-4 mb-6">
          <h3 className="text-sm font-medium text-amber-800 mb-3 flex items-center gap-2">
            <AlertCircle className="w-4 h-4" />
            Clean Up Stale Jobs
          </h3>
          <p className="text-xs text-amber-700 mb-3">
            Mark any job still showing &quot;running&quot; that started more than the threshold ago as failed.
            These are orphaned jobs left behind by service restarts or crashes.
          </p>
          <div className="flex items-center gap-3 flex-wrap">
            <label className="text-sm text-amber-800">Threshold:</label>
            <input
              type="number"
              value={staleThreshold}
              onChange={(e) => setStaleThreshold(Math.max(1, Number(e.target.value)))}
              min={1}
              className="w-24 px-3 py-1.5 border border-amber-300 rounded-md text-sm"
            />
            <span className="text-sm text-amber-700">minutes</span>
            <button
              type="button"
              onClick={async () => {
                try {
                  const res = await staleCleanupMutation.mutateAsync(staleThreshold);
                  setCleanupResult({ count: res.jobsMarkedFailed, ids: res.jobIds });
                } catch {
                  // error handled by mutation state
                }
              }}
              disabled={staleCleanupMutation.isPending}
              className="px-4 py-1.5 bg-amber-600 text-white rounded-md text-sm hover:bg-amber-700 disabled:opacity-50"
            >
              {staleCleanupMutation.isPending ? 'Cleaning...' : 'Mark Stale as Failed'}
            </button>
            <button
              type="button"
              onClick={() => { setShowStaleCleanup(false); setCleanupResult(null); }}
              className="px-4 py-1.5 border border-gray-300 rounded-md text-sm text-gray-700 hover:bg-gray-50"
            >
              Close
            </button>
          </div>
          {cleanupResult !== null && (
            <div className="mt-3">
              {cleanupResult.count === 0 ? (
                <p className="text-sm text-green-700">
                  <Check className="w-4 h-4 inline mr-1" />
                  No stale jobs found — all running jobs are within the threshold.
                </p>
              ) : (
                <p className="text-sm text-amber-800">
                  <Check className="w-4 h-4 inline mr-1" />
                  Marked {cleanupResult.count} job(s) as failed: #{cleanupResult.ids.join(', #')}
                </p>
              )}
            </div>
          )}
          {staleCleanupMutation.isError && (
            <p className="mt-2 text-sm text-red-600">
              {(staleCleanupMutation.error as any)?.detail || 'Failed to clean up stale jobs'}
            </p>
          )}
        </div>
      )}

      {/* Job Detail Panel */}
      {selectedJobId && (
        <div className="bg-white border border-gray-200 rounded-lg p-6 mb-6">
          {detailLoading ? (
            <div className="flex items-center gap-3 py-4">
              <Loader2 className="w-5 h-5 text-gray-400 animate-spin" />
              <span className="text-sm text-gray-500">Loading job details...</span>
            </div>
          ) : jobDetail ? (
            <div>
              <div className="flex justify-between items-start mb-4">
                <div>
                  <h3 className="text-md font-medium text-gray-900 flex items-center gap-2">
                    Job #{jobDetail.id} {statusBadge(jobDetail.status)}
                  </h3>
                  <p className="text-sm text-gray-500 mt-1">
                    {sourceName(jobDetail.sourceId)} &middot;{' '}
                    {new Date(jobDetail.startedAt).toLocaleString()} &middot;{' '}
                    <Clock className="w-3 h-3 inline" />{' '}
                    {formatDuration(jobDetail.startedAt, jobDetail.completedAt)}
                  </p>
                  <p className="text-xs text-gray-400 mt-0.5">
                    {jobDetail.usersProcessed} user(s) &middot;{' '}
                    {jobDetail.totalInserted.toLocaleString()} inserted &middot;{' '}
                    {jobDetail.totalUpdated.toLocaleString()} updated
                    {jobDetail.totalErrors > 0 && (
                      <span className="text-red-500"> &middot; {jobDetail.totalErrors} errors</span>
                    )}
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => setSelectedJobId(null)}
                  className="text-gray-400 hover:text-gray-600"
                >
                  <X className="w-5 h-5" />
                </button>
              </div>

              {/* Sync Metadata — Steps Timeline & Folder Info */}
              {jobDetail.syncMetadata && Object.keys(jobDetail.syncMetadata).length > 0 && (
                <SyncMetadataPanel metadata={jobDetail.syncMetadata as SyncMetadata} />
              )}

              {/* Per-table breakdown */}
              {(jobDetail.logs?.length ?? 0) > 0 && (
                <div className="mb-4">
                  <h4 className="text-sm font-medium text-gray-700 mb-2">Per-Table Breakdown</h4>
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                    {jobDetail.logs.map((log) => (
                      <div key={log.id} className="border border-gray-200 rounded-lg p-3">
                        <p className="text-xs font-medium text-gray-500 mb-1">{log.tableName.replace(/_/g, ' ')}</p>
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

              {/* Error messages */}
              {(jobDetail.errorMessages?.length ?? 0) > 0 && (
                <div className="bg-red-50 border border-red-200 rounded-lg p-3">
                  <p className="text-sm font-medium text-red-800 mb-1">
                    Errors ({jobDetail.errorMessages.length})
                  </p>
                  <ul className="text-xs text-red-700 space-y-1 max-h-32 overflow-y-auto">
                    {jobDetail.errorMessages.map((err, i) => (
                      <li key={i}>{err}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          ) : (
            <p className="text-sm text-gray-500">Job not found.</p>
          )}
        </div>
      )}

      {/* Jobs Table */}
      <div className="bg-white border border-gray-200 rounded-lg overflow-hidden">
        <table className="min-w-full divide-y divide-gray-200">
          <thead className="bg-gray-50">
            <tr>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">ID</th>
              <th className="px-4 py-3 text-center text-xs font-medium text-gray-500 uppercase">Info</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Source</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Device</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Status</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Users</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Inserted</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Updated</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Errors</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Started</th>
              <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Duration</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-200">
            {jobs.length === 0 ? (
              <tr>
                <td colSpan={11} className="px-6 py-8 text-center text-sm text-gray-500">
                  No sync jobs found. Run a synchronization from the Sources tab to get started.
                </td>
              </tr>
            ) : (
              jobs.map((job) => (
                <JobRow
                  key={job.id}
                  job={job}
                  isSelected={selectedJobId === job.id}
                  onToggle={() => setSelectedJobId(selectedJobId === job.id ? null : job.id)}
                  sourceName={sourceName(job.sourceId)}
                  statusBadge={statusBadge(job.status)}
                  formatDuration={formatDuration}
                />
              ))
            )}
          </tbody>
        </table>

        {totalPages > 1 && (
          <div className="flex justify-between items-center px-6 py-3 bg-gray-50 border-t border-gray-200">
            <button
              type="button"
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              disabled={page === 1}
              className="px-3 py-1 text-sm border border-gray-300 rounded-md disabled:opacity-50"
            >
              Previous
            </button>
            <span className="text-sm text-gray-500">
              Page {page} of {totalPages} ({jobsData?.total ?? 0} total jobs)
            </span>
            <button
              type="button"
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              disabled={page === totalPages}
              className="px-3 py-1 text-sm border border-gray-300 rounded-md disabled:opacity-50"
            >
              Next
            </button>
          </div>
        )}
      </div>
    </div>
  );
}

// ── Job Row with Inline Progress ─────────────────────────

const PHASE_LABELS: Record<string, string> = {
  loading_source: 'Loading source config...',
  scanning_folders: 'Scanning for device folders...',
  phase1_loading: 'Phase 1: Loading CSV data to staging...',
  phase2_transforming: 'Phase 2: Transforming staged data...',
  ingesting: 'Ingesting CSV data to fact tables...',
  completed: 'Completed',
  failed: 'Failed',
};

function JobRow({
  job,
  isSelected,
  onToggle,
  sourceName,
  statusBadge,
  formatDuration,
}: {
  job: IngestionJob;
  isSelected: boolean;
  onToggle: () => void;
  sourceName: string;
  statusBadge: React.ReactNode;
  formatDuration: (start: string, end: string | null) => string;
}) {
  const meta = job.syncMetadata as SyncMetadata | null;
  const isRunning = job.status === 'running';
  const lastStep = meta?.steps?.length ? meta.steps[meta.steps.length - 1] : null;
  const phaseLabel = meta?.currentPhase ? PHASE_LABELS[meta.currentPhase] || meta.currentPhase : null;
  const currentFile = meta?.currentFile;

  return (
    <>
      <tr
        className={`hover:bg-gray-50 cursor-pointer ${isSelected ? 'bg-primary-50' : ''}`}
        onClick={onToggle}
      >
        <td className="px-6 py-3 text-sm font-mono text-gray-900">#{job.id}</td>
        <td className="px-4 py-3 text-center">
          {job.status === 'completed' ? (
            <Check className="w-4 h-4 text-green-500 inline" />
          ) : job.status === 'failed' ? (
            <AlertCircle className="w-4 h-4 text-red-500 inline" />
          ) : (
            <Loader2 className="w-4 h-4 text-blue-500 animate-spin inline" />
          )}
        </td>
        <td className="px-6 py-3 text-sm text-gray-700">{sourceName}</td>
        <td className="px-6 py-3 text-sm">
          {job.deviceType ? (
            <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium bg-indigo-100 text-indigo-700">
              {job.deviceType}
            </span>
          ) : (
            <span className="text-gray-400">-</span>
          )}
        </td>
        <td className="px-6 py-3">{statusBadge}</td>
        <td className="px-6 py-3 text-sm text-gray-700">{job.usersProcessed}</td>
        <td className="px-6 py-3 text-sm text-gray-700">{job.totalInserted.toLocaleString()}</td>
        <td className="px-6 py-3 text-sm text-gray-700">{job.totalUpdated.toLocaleString()}</td>
        <td className="px-6 py-3 text-sm">
          {job.totalErrors > 0 ? (
            <span className="text-red-600 font-medium">{job.totalErrors}</span>
          ) : (
            <span className="text-gray-400">0</span>
          )}
        </td>
        <td className="px-6 py-3 text-sm text-gray-500">
          {new Date(job.startedAt).toLocaleString()}
        </td>
        <td className="px-6 py-3 text-sm text-gray-500">
          {formatDuration(job.startedAt, job.completedAt)}
        </td>
      </tr>
      {/* Inline progress row for running jobs */}
      {isRunning && meta && (meta.steps?.length ?? 0) > 0 && (
        <tr className="bg-blue-50/50">
          <td colSpan={11} className="px-6 py-2">
            <div className="flex items-start gap-3">
              {/* Phase indicator */}
              <div className="flex items-center gap-2 flex-shrink-0">
                <Loader2 className="w-3.5 h-3.5 text-blue-500 animate-spin" />
                <span className="text-xs font-medium text-blue-700">
                  {phaseLabel || 'Processing...'}
                </span>
              </div>
              {/* Folder path */}
              {meta.basePath && (
                <span className="text-xs text-gray-500 font-mono flex items-center gap-1">
                  <FolderOpen className="w-3 h-3" />
                  {meta.basePath}
                </span>
              )}
              {/* Detected folders */}
              {(meta.detectedFolders?.length ?? 0) > 0 && (
                <div className="flex items-center gap-1">
                  {meta.detectedFolders.map((f) => (
                    <span key={f} className="text-xs px-1.5 py-0.5 rounded bg-green-100 text-green-700">
                      {f}
                    </span>
                  ))}
                </div>
              )}
            </div>
            {/* Current file being processed */}
            {currentFile && (
              <div className="mt-1 flex items-center gap-2 text-xs bg-blue-100/60 rounded px-2 py-1">
                <FileText className="w-3 h-3 text-blue-600 flex-shrink-0" />
                <span className="text-blue-800 font-medium capitalize">{currentFile.deviceType?.replace(/_/g, ' ')}</span>
                <span className="text-blue-600">&rarr;</span>
                <span className="text-blue-700">{currentFile.tableTarget?.replace(/_/g, ' ')}</span>
                {currentFile.files && currentFile.files.length > 0 && (
                  <span className="text-blue-500 font-mono">
                    ({currentFile.files.join(', ')})
                  </span>
                )}
                {currentFile.phase === 'transform' && (
                  <span className="text-purple-600 font-medium">transforming</span>
                )}
                <Loader2 className="w-3 h-3 text-blue-500 animate-spin" />
              </div>
            )}
            {/* Mini steps list */}
            <div className="mt-1.5 flex flex-wrap gap-x-4 gap-y-0.5">
              {(meta.steps ?? []).map((step, i) => (
                <span key={i} className="inline-flex items-center gap-1 text-xs text-gray-600">
                  {step.status === 'success' ? (
                    <Check className="w-3 h-3 text-green-500" />
                  ) : step.status === 'error' ? (
                    <AlertCircle className="w-3 h-3 text-red-500" />
                  ) : step.status === 'warning' ? (
                    <AlertCircle className="w-3 h-3 text-yellow-500" />
                  ) : (
                    <Loader2 className="w-3 h-3 text-blue-400 animate-spin" />
                  )}
                  {step.label}
                </span>
              ))}
              {/* Show spinner for current activity */}
              {lastStep && lastStep.status === 'success' && (
                <span className="inline-flex items-center gap-1 text-xs text-blue-500">
                  <Loader2 className="w-3 h-3 animate-spin" />
                  {phaseLabel?.includes('...') ? phaseLabel : 'Working...'}
                </span>
              )}
            </div>
          </td>
        </tr>
      )}
    </>
  );
}

// ── Sync Metadata Panel ──────────────────────────────────

function SyncMetadataPanel({ metadata }: { metadata: SyncMetadata }) {
  const [showRawJson, setShowRawJson] = useState(false);

  const stepIcon = (step: SyncStep) => {
    switch (step.status) {
      case 'success':
        return <Check className="w-4 h-4 text-green-500 flex-shrink-0" />;
      case 'error':
        return <AlertCircle className="w-4 h-4 text-red-500 flex-shrink-0" />;
      case 'warning':
        return <AlertCircle className="w-4 h-4 text-yellow-500 flex-shrink-0" />;
      default:
        return <Info className="w-4 h-4 text-gray-400 flex-shrink-0" />;
    }
  };

  const stepBg = (step: SyncStep) => {
    switch (step.status) {
      case 'error':
        return 'bg-red-50';
      case 'warning':
        return 'bg-yellow-50';
      default:
        return '';
    }
  };

  return (
    <div className="mb-4 space-y-4">
      {/* Folder Path */}
      {metadata.basePath && (
        <div className="bg-gray-50 border border-gray-200 rounded-lg p-3">
          <div className="flex items-center gap-2 mb-1">
            <FolderOpen className="w-4 h-4 text-gray-500" />
            <span className="text-sm font-medium text-gray-700">Base Path</span>
          </div>
          <p className="text-sm font-mono text-gray-900 bg-white px-3 py-1.5 rounded border border-gray-200">
            {metadata.basePath}
          </p>
          <div className="mt-2 flex flex-wrap gap-2">
            {(metadata.detectedFolders?.length ?? 0) > 0 && (
              <div className="flex items-center gap-1">
                <span className="text-xs text-gray-500">Detected:</span>
                {metadata.detectedFolders.map((f) => (
                  <span key={f} className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-700">
                    {f}
                  </span>
                ))}
              </div>
            )}
            {(metadata.unrecognizedFolders?.length ?? 0) > 0 && (
              <div className="flex items-center gap-1">
                <span className="text-xs text-gray-500">Unrecognized:</span>
                {metadata.unrecognizedFolders.map((f) => (
                  <span key={f} className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium bg-gray-100 text-gray-500">
                    {f}
                  </span>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* Per-Adapter Details */}
      {(metadata.adapters?.length ?? 0) > 0 && (
        <div>
          <h4 className="text-sm font-medium text-gray-700 mb-2 flex items-center gap-1">
            <FileText className="w-4 h-4" /> Adapter Details
          </h4>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {metadata.adapters.map((adapter) => (
              <div key={adapter.deviceType} className="border border-gray-200 rounded-lg p-3 bg-white">
                <p className="text-sm font-medium text-gray-900 capitalize mb-1">
                  {adapter.deviceType.replace(/_/g, ' ')}
                </p>
                <p className="text-xs text-gray-500 font-mono mb-2 truncate" title={adapter.folderPath}>
                  {adapter.folderPath}
                </p>
                <div className="space-y-1">
                  {Object.entries(adapter.csvFiles).map(([table, files]) => (
                    <div key={table} className="flex justify-between text-xs">
                      <span className="text-gray-600">{table.replace(/_/g, ' ')}</span>
                      <span className="text-gray-400">{files.join(', ')}</span>
                    </div>
                  ))}
                </div>
                {adapter.rowsIngested && Object.keys(adapter.rowsIngested).length > 0 && (
                  <div className="mt-2 pt-2 border-t border-gray-100">
                    <p className="text-xs text-gray-500 mb-1">Rows ingested:</p>
                    <div className="flex flex-wrap gap-2">
                      {Object.entries(adapter.rowsIngested).map(([table, count]) => (
                        <span key={table} className="text-xs bg-green-50 text-green-700 px-1.5 py-0.5 rounded">
                          {table}: {count}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
                {adapter.rowsStaged && Object.keys(adapter.rowsStaged).length > 0 && (
                  <div className="mt-2 pt-2 border-t border-gray-100">
                    <p className="text-xs text-gray-500 mb-1">Rows staged (legacy):</p>
                    <div className="flex flex-wrap gap-2">
                      {Object.entries(adapter.rowsStaged).map(([table, count]) => (
                        <span key={table} className="text-xs bg-blue-50 text-blue-700 px-1.5 py-0.5 rounded">
                          {table}: {count}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Steps Timeline */}
      {(metadata.steps?.length ?? 0) > 0 && (
        <div>
          <h4 className="text-sm font-medium text-gray-700 mb-2">Steps</h4>
          <div className="space-y-1">
            {(metadata.steps ?? []).map((step, i) => (
              <div key={i} className={`flex items-start gap-2 px-3 py-1.5 rounded ${stepBg(step)}`}>
                {stepIcon(step)}
                <div className="min-w-0">
                  <span className="text-sm text-gray-800">{step.label}</span>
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

      {/* Raw JSON toggle */}
      <div>
        <button
          type="button"
          onClick={() => setShowRawJson(!showRawJson)}
          className="text-xs text-gray-400 hover:text-gray-600 flex items-center gap-1"
        >
          <ChevronRight className={`w-3 h-3 transition-transform ${showRawJson ? 'rotate-90' : ''}`} />
          Raw JSON
        </button>
        {showRawJson && (
          <pre className="mt-2 p-3 bg-gray-900 text-green-400 rounded-lg text-xs overflow-x-auto max-h-48">
            {JSON.stringify(metadata, null, 2)}
          </pre>
        )}
      </div>
    </div>
  );
}

// ── Staging Data Tab ──────────────────────────────────────

function StagingTab() {
  const { data: stats, isLoading, isError, error: queryError } = useStagingStats();
  const cleanupMutation = useCleanupStaging();
  const [cleanupDays, setCleanupDays] = useState(30);
  const [showConfirm, setShowConfirm] = useState(false);
  const [cleanupResult, setCleanupResult] = useState<number | null>(null);

  const handleCleanup = async () => {
    try {
      const result = await cleanupMutation.mutateAsync(cleanupDays);
      setCleanupResult(result.rowsDeleted);
      setShowConfirm(false);
    } catch {
      // Error handled by mutation state
    }
  };

  if (isLoading) return <LoadingSkeleton />;
  if (isError) return <QueryErrorBanner error={queryError} label="Staging Data" />;

  const totalRows = stats?.totalRows || 0;
  const entries = stats?.stats || [];

  // Group by device_type
  const byDevice: Record<string, typeof entries> = {};
  for (const entry of entries) {
    const dt = entry.deviceType;
    if (!byDevice[dt]) byDevice[dt] = [];
    byDevice[dt]!.push(entry);
  }

  const statusColor: Record<string, string> = {
    staged: 'bg-yellow-100 text-yellow-700',
    processed: 'bg-green-100 text-green-700',
    error: 'bg-red-100 text-red-700',
  };

  const deviceColor: Record<string, string> = {
    fitbit: 'bg-blue-50 border-blue-200',
    apple_watch: 'bg-gray-50 border-gray-200',
    garmin: 'bg-orange-50 border-orange-200',
  };

  return (
    <div>
      <div className="flex justify-between items-center mb-4">
        <h2 className="text-lg font-semibold text-gray-900">Staging Data</h2>
        <div className="flex items-center gap-3">
          <span className="text-sm text-gray-500">{totalRows.toLocaleString()} total rows</span>
          <button
            type="button"
            onClick={() => { setShowConfirm(true); setCleanupResult(null); }}
            className="flex items-center gap-2 px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700 text-sm"
          >
            <Trash2 className="w-4 h-4" /> Cleanup Processed
          </button>
        </div>
      </div>

      {/* Cleanup confirmation */}
      {showConfirm && (
        <div className="bg-red-50 border border-red-200 rounded-lg p-4 mb-6">
          <p className="text-sm text-red-800 mb-3">
            Delete all staging rows with status "processed" older than:
          </p>
          <div className="flex items-center gap-3">
            <input
              type="number"
              value={cleanupDays}
              onChange={(e) => setCleanupDays(Math.max(1, Number(e.target.value)))}
              min={1}
              className="w-20 px-3 py-1.5 border border-red-300 rounded-md text-sm"
            />
            <span className="text-sm text-red-700">days</span>
            <button
              type="button"
              onClick={handleCleanup}
              disabled={cleanupMutation.isPending}
              className="px-4 py-1.5 bg-red-600 text-white rounded-md text-sm hover:bg-red-700 disabled:opacity-50"
            >
              {cleanupMutation.isPending ? 'Deleting...' : 'Confirm Delete'}
            </button>
            <button
              type="button"
              onClick={() => setShowConfirm(false)}
              className="px-4 py-1.5 border border-gray-300 rounded-md text-sm text-gray-700 hover:bg-gray-50"
            >
              Cancel
            </button>
          </div>
        </div>
      )}

      {cleanupResult !== null && (
        <div className="bg-green-50 border border-green-200 rounded-lg p-4 mb-6">
          <p className="text-sm text-green-800">
            <Check className="w-4 h-4 inline mr-1" />
            Deleted {cleanupResult.toLocaleString()} processed staging rows.
          </p>
        </div>
      )}

      {totalRows === 0 ? (
        <div className="bg-white border border-gray-200 rounded-lg p-8 text-center text-sm text-gray-500">
          No staging data. The current pipeline ingests CSV data directly to fact tables without staging. Legacy staging rows from older jobs may appear here.
        </div>
      ) : (
        <div className="space-y-6">
          {Object.entries(byDevice).map(([deviceType, deviceEntries]) => (
            <div key={deviceType} className={`border rounded-lg p-4 ${deviceColor[deviceType] || 'bg-gray-50 border-gray-200'}`}>
              <h3 className="text-md font-medium text-gray-800 mb-3 capitalize">
                {deviceType.replace(/_/g, ' ')}
              </h3>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
                {deviceEntries.map((entry, i) => (
                  <div key={i} className="bg-white rounded-lg border border-gray-200 p-3">
                    <div className="flex justify-between items-start mb-1">
                      <span className="text-sm font-medium text-gray-700">
                        {entry.tableTarget.replace(/_/g, ' ')}
                      </span>
                      <span className={`inline-flex px-2 py-0.5 rounded-full text-xs font-medium ${statusColor[entry.status] || 'bg-gray-100 text-gray-700'}`}>
                        {entry.status}
                      </span>
                    </div>
                    <p className="text-xl font-bold text-gray-900">{entry.rowCount.toLocaleString()}</p>
                    <p className="text-xs text-gray-400">rows</p>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

// ── Shared Components ──────────────────────────────────────

function Badge({ label, color }: { label: string; color: string }) {
  const colorMap: Record<string, string> = {
    red: 'bg-red-100 text-red-700',
    blue: 'bg-blue-100 text-blue-700',
    purple: 'bg-purple-100 text-purple-700',
    green: 'bg-green-100 text-green-700',
  };
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium ${colorMap[color] || 'bg-gray-100 text-gray-700'}`}>
      {label}
    </span>
  );
}

function LoadingSkeleton() {
  return (
    <div className="space-y-4">
      {[1, 2, 3].map((i) => (
        <div key={i} className="bg-white border border-gray-200 rounded-lg p-6 animate-pulse">
          <div className="h-4 bg-gray-200 rounded w-1/3 mb-3" />
          <div className="h-3 bg-gray-200 rounded w-2/3" />
        </div>
      ))}
    </div>
  );
}

// ── Error Boundary ─────────────────────────────────────────

interface ErrorBoundaryState {
  hasError: boolean;
  error: Error | null;
}

class DataIngestionErrorBoundary extends Component<{ children: ReactNode }, ErrorBoundaryState> {
  state: ErrorBoundaryState = { hasError: false, error: null };

  static getDerivedStateFromError(error: Error) {
    return { hasError: true, error };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error('DataIngestionPage crashed:', error, info.componentStack);
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="p-6">
          <div className="bg-red-50 border border-red-200 rounded-lg p-6">
            <h2 className="text-lg font-semibold text-red-800 mb-2">Something went wrong</h2>
            <p className="text-sm text-red-700 mb-4">
              {this.state.error?.message || 'An unexpected error occurred on the Data Ingestion page.'}
            </p>
            <button
              type="button"
              onClick={() => this.setState({ hasError: false, error: null })}
              className="px-4 py-2 bg-red-600 text-white rounded-md text-sm hover:bg-red-700"
            >
              Try Again
            </button>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}
