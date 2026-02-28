import { useState } from 'react';
import {
  Search,
  Download,
  ChevronLeft,
  ChevronRight,
  Clock,
  User,
  Settings,
  Shield,
  Database,
  AlertTriangle,
  Info,
  XCircle,
  ChevronDown,
  ChevronUp,
  Loader2,
} from 'lucide-react';
import { useAuditLogs } from '@/hooks/useAuditLogs';
import { auditService } from '@/services/audit-service';
import type { AuditLog, AuditSeverity, AuditCategory } from '@/types/audit';

function formatDateTime(date: string) {
  return new Date(date).toLocaleString('en-US', {
    month: 'short', day: 'numeric', year: 'numeric', hour: '2-digit', minute: '2-digit', second: '2-digit',
  });
}

function formatRelativeTime(date: string) {
  const now = new Date();
  const then = new Date(date);
  const diffMs = now.getTime() - then.getTime();
  const diffMin = Math.floor(diffMs / 60000);
  if (diffMin < 1) return 'Just now';
  if (diffMin < 60) return `${diffMin}m ago`;
  const diffHours = Math.floor(diffMin / 60);
  if (diffHours < 24) return `${diffHours}h ago`;
  const diffDays = Math.floor(diffHours / 24);
  if (diffDays < 7) return `${diffDays}d ago`;
  return formatDateTime(date);
}

// Human-readable labels for actions
const ACTION_LABELS: Record<string, string> = {
  create: 'Created',
  update: 'Updated',
  delete: 'Deleted',
  approve: 'Approved',
  decline: 'Declined',
  toggle: 'Toggled',
  rollback: 'Rolled back',
  bulk_approve: 'Bulk approved',
  bulk_decline: 'Bulk declined',
  hard_delete: 'Permanently deleted',
  upload: 'Uploaded',
};

// Human-readable labels for resource types
const RESOURCE_LABELS: Record<string, string> = {
  user: 'User Account',
  prompt: 'AI Prompt Template',
  rule: 'Safety Rule',
  knowledge_document: 'Knowledge Document',
  platform_settings: 'Platform Settings',
  settings: 'Platform Settings',
  document: 'Knowledge Document',
};

function getActionLabel(action: string): string {
  return ACTION_LABELS[action] || action.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase());
}

function getResourceLabel(resourceType: string): string {
  return RESOURCE_LABELS[resourceType] || resourceType.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase());
}

function getActorDisplayName(log: AuditLog): string {
  if (log.actorEmail) return log.actorEmail.split('@')[0] ?? log.actorEmail;
  if (log.actorId) return log.actorId.substring(0, 8) + '...';
  return 'System';
}

function buildFriendlyMessage(log: AuditLog): string {
  const actor = getActorDisplayName(log);
  const action = getActionLabel(log.action).toLowerCase();
  const resource = getResourceLabel(log.resourceType).toLowerCase();
  return `${actor} ${action} a ${resource}`;
}

function SeverityIcon({ severity }: { severity: AuditSeverity }) {
  switch (severity) {
    case 'warning': return <AlertTriangle className="w-4 h-4 text-yellow-500" />;
    case 'error': return <XCircle className="w-4 h-4 text-red-500" />;
    default: return <Info className="w-4 h-4 text-blue-500" />;
  }
}

function CategoryIcon({ category }: { category: AuditCategory }) {
  switch (category) {
    case 'authorization': return <Shield className="w-4 h-4 text-purple-500" />;
    case 'configuration': return <Settings className="w-4 h-4 text-blue-500" />;
    case 'data_management': return <Database className="w-4 h-4 text-green-500" />;
    default: return <Settings className="w-4 h-4 text-gray-500" />;
  }
}

function CategoryLabel({ category }: { category: AuditCategory }) {
  const labels: Record<string, string> = {
    authorization: 'Authorization',
    configuration: 'Configuration',
    data_management: 'Data Management',
    system: 'System',
    admin: 'Admin',
  };
  return <span>{labels[category] || category}</span>;
}

export default function AuditLogsPage() {
  const [searchQuery, setSearchQuery] = useState('');
  const [categoryFilter, setCategoryFilter] = useState<string>('all');
  const [severityFilter, setSeverityFilter] = useState<string>('all');
  const [page, setPage] = useState(1);
  const [expandedLog, setExpandedLog] = useState<string | null>(null);
  const perPage = 25;

  const { data, isLoading, error } = useAuditLogs({
    page,
    limit: perPage,
    category: categoryFilter !== 'all' ? categoryFilter as AuditCategory : undefined,
    severity: severityFilter !== 'all' ? severityFilter as AuditSeverity : undefined,
  });

  const logs = data?.data ?? [];
  const total = data?.total ?? 0;
  const totalPages = data?.totalPages ?? 1;

  // Client-side search filtering
  const filteredLogs = searchQuery
    ? logs.filter((l) => {
        const q = searchQuery.toLowerCase();
        const friendly = buildFriendlyMessage(l).toLowerCase();
        return (
          friendly.includes(q) ||
          l.action.toLowerCase().includes(q) ||
          (l.actorEmail ?? '').toLowerCase().includes(q) ||
          (l.resourceId ?? '').toLowerCase().includes(q) ||
          (l.resourceType ?? '').toLowerCase().includes(q)
        );
      })
    : logs;

  const handleExport = async () => {
    const params = {
      category: categoryFilter !== 'all' ? categoryFilter as AuditCategory : undefined,
      severity: severityFilter !== 'all' ? severityFilter as AuditSeverity : undefined,
    };
    const blob = await auditService.exportLogs(params);
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `audit-logs-${new Date().toISOString().split('T')[0]}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Audit Logs</h1>
          <p className="mt-1 text-sm text-gray-500">
            Track all administrative actions and system events
          </p>
        </div>
        <button onClick={handleExport} className="btn-secondary">
          <Download className="w-4 h-4 mr-2" />
          Export CSV
        </button>
      </div>

      {/* Filters */}
      <div className="card">
        <div className="flex flex-col sm:flex-row gap-4">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
            <input
              type="text"
              placeholder="Search by event, user, or resource..."
              value={searchQuery}
              onChange={(e) => { setSearchQuery(e.target.value); setPage(1); }}
              className="input pl-10"
            />
          </div>
          <select
            value={categoryFilter}
            onChange={(e) => { setCategoryFilter(e.target.value); setPage(1); }}
            className="input w-auto"
          >
            <option value="all">All Categories</option>
            <option value="authorization">Authorization</option>
            <option value="configuration">Configuration</option>
            <option value="data_management">Data Management</option>
            <option value="system">System</option>
          </select>
          <select
            value={severityFilter}
            onChange={(e) => { setSeverityFilter(e.target.value); setPage(1); }}
            className="input w-auto"
          >
            <option value="all">All Severity</option>
            <option value="info">Info</option>
            <option value="warning">Warning</option>
            <option value="error">Error</option>
          </select>
        </div>
      </div>

      {/* Loading state */}
      {isLoading && (
        <div className="flex items-center justify-center py-12">
          <Loader2 className="w-8 h-8 animate-spin text-primary-600" />
        </div>
      )}

      {/* Error state */}
      {error && !isLoading && (
        <div className="card text-center py-12">
          <AlertTriangle className="w-12 h-12 text-red-400 mx-auto mb-4" />
          <p className="text-gray-500">Failed to load audit logs. Please try again later.</p>
        </div>
      )}

      {/* Logs list */}
      {!isLoading && !error && (
        <>
          <div className="space-y-2">
            {filteredLogs.map((log) => (
              <div
                key={log.id}
                className={`card cursor-pointer transition-colors hover:bg-gray-50 ${
                  log.status === 'failure' ? 'border-l-4 border-l-red-400' : ''
                }`}
                onClick={() => setExpandedLog(expandedLog === log.id ? null : log.id)}
              >
                <div className="flex items-center gap-4">
                  <SeverityIcon severity={log.severity} />
                  <div className="flex-1 min-w-0">
                    {/* Friendly message */}
                    <p className="text-sm font-medium text-gray-900">
                      {buildFriendlyMessage(log)}
                    </p>
                    <div className="flex items-center gap-4 mt-1 text-xs text-gray-500">
                      <span className={`inline-flex items-center gap-1 px-1.5 py-0.5 rounded-full text-[10px] font-medium ${
                        log.status === 'success'
                          ? 'bg-green-100 text-green-700'
                          : 'bg-red-100 text-red-700'
                      }`}>
                        {log.status === 'success' ? 'Success' : 'Failed'}
                      </span>
                      <span className="flex items-center gap-1">
                        <CategoryIcon category={log.category} />
                        <CategoryLabel category={log.category} />
                      </span>
                      <span className="flex items-center gap-1">
                        <Clock className="w-3 h-3" />
                        {formatRelativeTime(log.timestamp)}
                      </span>
                    </div>
                  </div>
                  {expandedLog === log.id ? (
                    <ChevronUp className="w-5 h-5 text-gray-400" />
                  ) : (
                    <ChevronDown className="w-5 h-5 text-gray-400" />
                  )}
                </div>

                {expandedLog === log.id && (
                  <div className="mt-4 pt-4 border-t border-gray-200">
                    <div className="grid grid-cols-2 gap-4 text-sm">
                      <div>
                        <p className="text-gray-500 text-xs font-medium uppercase tracking-wider">Performed By</p>
                        <p className="text-gray-700 mt-0.5 flex items-center gap-1.5">
                          <User className="w-3.5 h-3.5 text-gray-400" />
                          {log.actorEmail || 'Unknown'}
                        </p>
                      </div>
                      <div>
                        <p className="text-gray-500 text-xs font-medium uppercase tracking-wider">Action</p>
                        <p className="text-gray-700 mt-0.5">{getActionLabel(log.action)}</p>
                      </div>
                      <div>
                        <p className="text-gray-500 text-xs font-medium uppercase tracking-wider">Resource</p>
                        <p className="text-gray-700 mt-0.5">{getResourceLabel(log.resourceType)}</p>
                      </div>
                      <div>
                        <p className="text-gray-500 text-xs font-medium uppercase tracking-wider">Date &amp; Time</p>
                        <p className="text-gray-700 mt-0.5">{formatDateTime(log.timestamp)}</p>
                      </div>
                      {log.resourceId && (
                        <div>
                          <p className="text-gray-500 text-xs font-medium uppercase tracking-wider">Resource ID</p>
                          <p className="font-mono text-gray-700 mt-0.5 text-xs">{log.resourceId}</p>
                        </div>
                      )}
                      {log.ipAddress && (
                        <div>
                          <p className="text-gray-500 text-xs font-medium uppercase tracking-wider">IP Address</p>
                          <p className="font-mono text-gray-700 mt-0.5 text-xs">{log.ipAddress}</p>
                        </div>
                      )}
                    </div>
                    {log.errorMessage && (
                      <div className="mt-3 p-2 bg-red-50 rounded-lg text-sm text-red-700">
                        <p className="text-xs font-medium text-red-500 uppercase tracking-wider mb-0.5">Error</p>
                        {log.errorMessage}
                      </div>
                    )}
                    {log.details && Object.keys(log.details).length > 0 && (
                      <div className="mt-3">
                        <p className="text-gray-500 text-xs font-medium uppercase tracking-wider mb-1">Changes</p>
                        <div className="bg-gray-50 rounded-lg p-2 text-xs font-mono text-gray-600 max-h-32 overflow-auto">
                          {JSON.stringify(log.details, null, 2)}
                        </div>
                      </div>
                    )}
                  </div>
                )}
              </div>
            ))}
          </div>

          {/* Pagination */}
          <div className="flex items-center justify-between">
            <p className="text-sm text-gray-500">
              Showing {(page - 1) * perPage + 1} to {Math.min(page * perPage, total)} of {total} logs
            </p>
            <div className="flex gap-2">
              <button
                onClick={() => setPage((p) => Math.max(1, p - 1))}
                disabled={page === 1}
                className="btn-secondary"
              >
                <ChevronLeft className="w-4 h-4" />
              </button>
              <span className="flex items-center px-3 text-sm text-gray-600">
                Page {page} of {totalPages}
              </span>
              <button
                onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                disabled={page === totalPages}
                className="btn-secondary"
              >
                <ChevronRight className="w-4 h-4" />
              </button>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
