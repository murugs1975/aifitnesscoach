import { useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  ArrowLeft,
  Clock,
  RotateCcw,
  GitBranch,
  User,
  ChevronDown,
  ChevronUp,
  AlertTriangle,
  Loader2,
} from 'lucide-react';
import { useRuleHistory, useRollbackRule } from '@/hooks/useRules';
import type { RuleVersion } from '@/types/rule';

function formatDateTime(date: string) {
  return new Date(date).toLocaleString('en-US', {
    month: 'short', day: 'numeric', year: 'numeric', hour: '2-digit', minute: '2-digit',
  });
}

function formatRelative(date: string) {
  const diff = Date.now() - new Date(date).getTime();
  const days = Math.floor(diff / 86400000);
  if (days === 0) return 'Today';
  if (days === 1) return 'Yesterday';
  if (days < 7) return `${days} days ago`;
  if (days < 30) return `${Math.floor(days / 7)} weeks ago`;
  return `${Math.floor(days / 30)} months ago`;
}

export default function RuleHistoryPage() {
  const { ruleId } = useParams();
  const navigate = useNavigate();
  const [expandedVersion, setExpandedVersion] = useState<number | null>(null);
  const [showRollbackConfirm, setShowRollbackConfirm] = useState<number | null>(null);

  const { data: versions, isLoading, error } = useRuleHistory(ruleId!);
  const rollbackRule = useRollbackRule();

  const handleRollback = async (version: number) => {
    await rollbackRule.mutateAsync({ id: ruleId!, version });
    setShowRollbackConfirm(null);
    navigate(`/rules-engine`);
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-12">
        <Loader2 className="w-8 h-8 animate-spin text-primary-600" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="max-w-4xl mx-auto space-y-6">
        <div className="flex items-center gap-4">
          <button onClick={() => navigate('/rules-engine')} className="p-2 rounded-lg hover:bg-gray-100">
            <ArrowLeft className="w-5 h-5 text-gray-500" />
          </button>
          <div>
            <h1 className="text-2xl font-bold text-gray-900">Version History</h1>
          </div>
        </div>
        <div className="card text-center py-12">
          <AlertTriangle className="w-12 h-12 text-red-400 mx-auto mb-4" />
          <p className="text-gray-500">Failed to load version history. Please try again later.</p>
        </div>
      </div>
    );
  }

  const sortedVersions = [...(versions as RuleVersion[])].sort(
    (a, b) => b.versionNumber - a.versionNumber
  );

  const currentVersion = sortedVersions[0];
  if (!currentVersion) return null;

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex items-center gap-4">
        <button onClick={() => navigate('/rules-engine')} className="p-2 rounded-lg hover:bg-gray-100">
          <ArrowLeft className="w-5 h-5 text-gray-500" />
        </button>
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Version History</h1>
          <p className="mt-1 text-sm text-gray-500">
            {currentVersion.ruleSnapshot.name} ({ruleId}) — {sortedVersions.length} versions
          </p>
        </div>
      </div>

      {/* Current version banner */}
      <div className="card bg-primary-50 border border-primary-200">
        <div className="flex items-center gap-3">
          <GitBranch className="w-5 h-5 text-primary-600" />
          <div>
            <p className="font-medium text-primary-900">
              Current Version: v{currentVersion.versionNumber}
            </p>
            <p className="text-sm text-primary-700">
              Last modified {formatRelative(currentVersion.changedAt)} by {currentVersion.changedBy}
            </p>
          </div>
        </div>
      </div>

      {/* Version timeline */}
      <div className="space-y-0">
        {sortedVersions.map((version, idx) => (
          <div key={version.versionNumber} className="relative">
            {/* Timeline connector */}
            {idx < sortedVersions.length - 1 && (
              <div className="absolute left-6 top-16 w-0.5 h-full bg-gray-200" />
            )}

            <div className="card relative ml-0">
              <div className="flex items-start gap-4">
                {/* Version badge */}
                <div className={`w-12 h-12 rounded-full flex items-center justify-center flex-shrink-0 ${
                  idx === 0 ? 'bg-primary-600 text-white' : 'bg-gray-200 text-gray-600'
                }`}>
                  <span className="text-sm font-bold">v{version.versionNumber}</span>
                </div>

                {/* Content */}
                <div className="flex-1 min-w-0">
                  <div className="flex items-start justify-between">
                    <div>
                      <p className="font-medium text-gray-900">{version.changeDescription}</p>
                      <div className="flex items-center gap-4 mt-1 text-xs text-gray-500">
                        <span className="flex items-center gap-1">
                          <User className="w-3 h-3" />
                          {version.changedBy}
                        </span>
                        <span className="flex items-center gap-1">
                          <Clock className="w-3 h-3" />
                          {formatDateTime(version.changedAt)}
                        </span>
                      </div>
                      {version.changedFields[0] !== '*' && (
                        <div className="flex flex-wrap gap-1 mt-2">
                          {version.changedFields.map((field) => (
                            <span key={field} className="text-xs bg-gray-100 text-gray-600 px-2 py-0.5 rounded">
                              {field}
                            </span>
                          ))}
                        </div>
                      )}
                    </div>

                    <div className="flex items-center gap-2">
                      {idx > 0 && (
                        <button
                          onClick={() => setShowRollbackConfirm(version.versionNumber)}
                          className="btn-secondary text-xs"
                        >
                          <RotateCcw className="w-3 h-3 mr-1" />
                          Rollback
                        </button>
                      )}
                      <button
                        onClick={() => setExpandedVersion(
                          expandedVersion === version.versionNumber ? null : version.versionNumber
                        )}
                        className="p-2 rounded-lg hover:bg-gray-100"
                      >
                        {expandedVersion === version.versionNumber ? (
                          <ChevronUp className="w-4 h-4 text-gray-400" />
                        ) : (
                          <ChevronDown className="w-4 h-4 text-gray-400" />
                        )}
                      </button>
                    </div>
                  </div>

                  {/* Expanded snapshot */}
                  {expandedVersion === version.versionNumber && (
                    <div className="mt-4 pt-4 border-t border-gray-200">
                      <div className="grid grid-cols-2 gap-4 text-sm">
                        <div>
                          <p className="text-gray-500 text-xs uppercase">Condition</p>
                          <code className="text-xs bg-gray-50 px-2 py-1 rounded block mt-1">
                            {version.ruleSnapshot.condition.field} {version.ruleSnapshot.condition.operator} {String(version.ruleSnapshot.condition.value)}
                          </code>
                        </div>
                        <div>
                          <p className="text-gray-500 text-xs uppercase">Action</p>
                          <code className="text-xs bg-gray-50 px-2 py-1 rounded block mt-1">
                            {version.ruleSnapshot.action.type}
                            {version.ruleSnapshot.action.target && ` → ${version.ruleSnapshot.action.target}`}
                            {version.ruleSnapshot.action.value != null && ` = ${JSON.stringify(version.ruleSnapshot.action.value)}`}
                          </code>
                        </div>
                        <div>
                          <p className="text-gray-500 text-xs uppercase">Priority</p>
                          <p className="text-gray-700 mt-1">{version.ruleSnapshot.priority}</p>
                        </div>
                        <div>
                          <p className="text-gray-500 text-xs uppercase">Status</p>
                          <span className={`badge mt-1 ${version.ruleSnapshot.isActive ? 'badge-success' : 'badge-warning'}`}>
                            {version.ruleSnapshot.isActive ? 'Active' : 'Inactive'}
                          </span>
                        </div>
                      </div>
                    </div>
                  )}
                </div>
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Rollback Confirmation Modal */}
      {showRollbackConfirm !== null && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black bg-opacity-50">
          <div className="bg-white rounded-xl shadow-xl max-w-md w-full mx-4 p-6">
            <div className="flex items-center gap-3 text-yellow-600 mb-4">
              <AlertTriangle className="w-6 h-6" />
              <h3 className="text-lg font-semibold text-gray-900">Confirm Rollback</h3>
            </div>
            <p className="text-sm text-gray-500">
              Are you sure you want to rollback to version {showRollbackConfirm}? This will create a new version
              with the configuration from v{showRollbackConfirm}.
            </p>
            <div className="mt-6 flex gap-3 justify-end">
              <button onClick={() => setShowRollbackConfirm(null)} className="btn-secondary">
                Cancel
              </button>
              <button
                onClick={() => handleRollback(showRollbackConfirm)}
                disabled={rollbackRule.isPending}
                className="btn-primary"
              >
                {rollbackRule.isPending ? 'Rolling back...' : 'Confirm Rollback'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
