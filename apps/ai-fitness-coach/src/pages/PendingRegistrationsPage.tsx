import { useState } from 'react';
import { Link } from 'react-router-dom';
import {
  CheckCircle,
  XCircle,
  Clock,
  Smartphone,
  Monitor,
  AlertCircle,
  Users,
  Search,
  Loader2,
  AlertTriangle,
} from 'lucide-react';
import {
  usePendingRegistrations,
  useApproveRegistration,
  useDeclineRegistration,
  useBulkApprove,
  useBulkDecline,
} from '@/hooks/useUsers';
import type { DeclineReason } from '@/types/user';

const DECLINE_REASONS: { value: DeclineReason; label: string }[] = [
  { value: 'incomplete_info', label: 'Incomplete Information' },
  { value: 'suspected_fraud', label: 'Suspected Fraudulent Account' },
  { value: 'duplicate_account', label: 'Duplicate Account' },
  { value: 'eligibility_criteria', label: 'Does Not Meet Eligibility' },
  { value: 'other', label: 'Other' },
];

function formatDate(date: string) {
  return new Date(date).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
}

function formatRelative(date: string) {
  const diff = Date.now() - new Date(date).getTime();
  const hours = Math.floor(diff / 3600000);
  if (hours < 1) return 'Less than 1 hour ago';
  if (hours < 24) return `${hours}h ago`;
  return `${Math.floor(hours / 24)}d ago`;
}

function PlatformIcon({ platform }: { platform: string }) {
  switch (platform) {
    case 'ios': return <Smartphone className="w-4 h-4 text-gray-400" />;
    case 'android': return <Smartphone className="w-4 h-4 text-green-500" />;
    default: return <Monitor className="w-4 h-4 text-blue-500" />;
  }
}

export default function PendingRegistrationsPage() {
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const [searchQuery, setSearchQuery] = useState('');
  const [platformFilter, setPlatformFilter] = useState('all');
  const [showDeclineModal, setShowDeclineModal] = useState<string | null>(null);
  const [showBulkDeclineModal, setShowBulkDeclineModal] = useState(false);
  const [declineReason, setDeclineReason] = useState<DeclineReason>('incomplete_info');
  const [declineNotes, setDeclineNotes] = useState('');
  const [showApproveConfirm, setShowApproveConfirm] = useState<string | null>(null);
  const [welcomeNote, setWelcomeNote] = useState('');
  const [page] = useState(1);

  const { data, isLoading, isError, error } = usePendingRegistrations({ page, limit: 20 });
  const approveRegistration = useApproveRegistration();
  const declineRegistration = useDeclineRegistration();
  const bulkApprove = useBulkApprove();
  const bulkDecline = useBulkDecline();

  const users = data?.data ?? [];

  const filtered = users.filter((u) => {
    const matchesSearch = u.displayName.toLowerCase().includes(searchQuery.toLowerCase()) ||
      u.email.toLowerCase().includes(searchQuery.toLowerCase());
    const matchesPlatform = platformFilter === 'all' || u.registrationSource === platformFilter;
    return matchesSearch && matchesPlatform;
  });

  const processingIds = new Set<string>();
  if (approveRegistration.isPending && approveRegistration.variables) {
    processingIds.add(approveRegistration.variables.userId);
  }
  if (declineRegistration.isPending && declineRegistration.variables) {
    processingIds.add(declineRegistration.variables.userId);
  }
  if (bulkApprove.isPending) {
    selected.forEach((id) => processingIds.add(id));
  }
  if (bulkDecline.isPending) {
    selected.forEach((id) => processingIds.add(id));
  }

  const toggleSelect = (id: string) => {
    setSelected((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  };

  const toggleSelectAll = () => {
    if (selected.size === filtered.length) {
      setSelected(new Set());
    } else {
      setSelected(new Set(filtered.map((u) => u.id)));
    }
  };

  const handleApprove = (id: string) => {
    approveRegistration.mutate(
      { userId: id, data: welcomeNote ? { welcomeNote } : undefined },
      {
        onSuccess: () => {
          setShowApproveConfirm(null);
          setWelcomeNote('');
        },
      }
    );
  };

  const handleDecline = (id: string) => {
    declineRegistration.mutate(
      { userId: id, data: { reason: declineReason, notes: declineNotes || undefined } },
      {
        onSuccess: () => {
          setShowDeclineModal(null);
          setDeclineReason('incomplete_info');
          setDeclineNotes('');
        },
      }
    );
  };

  const handleBulkApprove = () => {
    const ids = Array.from(selected);
    bulkApprove.mutate(ids, {
      onSuccess: () => {
        setSelected(new Set());
      },
    });
  };

  const handleBulkDecline = () => {
    const ids = Array.from(selected);
    bulkDecline.mutate(
      { userIds: ids, reason: declineReason },
      {
        onSuccess: () => {
          setSelected(new Set());
          setShowBulkDeclineModal(false);
          setDeclineReason('incomplete_info');
          setDeclineNotes('');
        },
      }
    );
  };

  const oldestPending = users.length > 0
    ? Math.max(...users.map((u) => Date.now() - new Date(u.createdAt).getTime()))
    : 0;
  const oldestHours = Math.floor(oldestPending / 3600000);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Pending Registrations</h1>
          <p className="mt-1 text-sm text-gray-500">
            Review and process user registration requests
          </p>
        </div>
        <Link to="/users" className="btn-secondary">
          <Users className="w-4 h-4 mr-2" />
          All Users
        </Link>
      </div>

      {/* Stats bar */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="card flex items-center gap-3">
          <div className="p-2 bg-yellow-100 rounded-lg">
            <Clock className="w-5 h-5 text-yellow-600" />
          </div>
          <div>
            <p className="text-2xl font-bold text-gray-900">{data?.total ?? users.length}</p>
            <p className="text-sm text-gray-500">Pending</p>
          </div>
        </div>
        <div className="card flex items-center gap-3">
          <div className="p-2 bg-blue-100 rounded-lg">
            <Clock className="w-5 h-5 text-blue-600" />
          </div>
          <div>
            <p className="text-2xl font-bold text-gray-900">{oldestHours}h</p>
            <p className="text-sm text-gray-500">Oldest Pending</p>
          </div>
        </div>
        {oldestHours > 24 && (
          <div className="card flex items-center gap-3 border-l-4 border-l-red-500">
            <div className="p-2 bg-red-100 rounded-lg">
              <AlertCircle className="w-5 h-5 text-red-600" />
            </div>
            <div>
              <p className="text-sm font-medium text-red-700">SLA Alert</p>
              <p className="text-xs text-red-500">Registration pending &gt; 24h</p>
            </div>
          </div>
        )}
      </div>

      {/* Filters & Bulk Actions */}
      <div className="card">
        <div className="flex flex-col sm:flex-row gap-4 items-start sm:items-center justify-between">
          <div className="flex flex-1 gap-3">
            <div className="relative flex-1">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
              <input
                type="text"
                placeholder="Search by name or email..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="input pl-10"
              />
            </div>
            <select
              value={platformFilter}
              onChange={(e) => setPlatformFilter(e.target.value)}
              className="input w-auto"
            >
              <option value="all">All Platforms</option>
              <option value="ios">iOS</option>
              <option value="android">Android</option>
              <option value="web">Web</option>
            </select>
          </div>
          {selected.size > 0 && (
            <div className="flex gap-2">
              <button
                onClick={handleBulkApprove}
                disabled={bulkApprove.isPending}
                className="btn-primary text-sm"
              >
                <CheckCircle className="w-4 h-4 mr-1" />
                Approve ({selected.size})
              </button>
              <button
                onClick={() => setShowBulkDeclineModal(true)}
                disabled={bulkDecline.isPending}
                className="btn-danger text-sm"
              >
                <XCircle className="w-4 h-4 mr-1" />
                Decline ({selected.size})
              </button>
            </div>
          )}
        </div>
      </div>

      {/* Loading state */}
      {isLoading && (
        <div className="flex items-center justify-center py-12">
          <Loader2 className="w-8 h-8 animate-spin text-primary-600" />
        </div>
      )}

      {/* Error state */}
      {isError && (
        <div className="card text-center py-12">
          <AlertTriangle className="w-12 h-12 text-red-400 mx-auto mb-3" />
          <p className="text-gray-900 font-medium">Failed to load pending registrations</p>
          <p className="text-sm text-gray-500 mt-1">
            {error instanceof Error ? error.message : 'An unexpected error occurred'}
          </p>
        </div>
      )}

      {/* Table */}
      {!isLoading && !isError && (
        <div className="card p-0 overflow-hidden">
          <div className="overflow-x-auto">
            <table className="table">
              <thead>
                <tr>
                  <th className="w-12">
                    <input
                      type="checkbox"
                      checked={selected.size === filtered.length && filtered.length > 0}
                      onChange={toggleSelectAll}
                      className="h-4 w-4 text-primary-600 rounded border-gray-300"
                    />
                  </th>
                  <th>User</th>
                  <th>Platform</th>
                  <th>Email Verified</th>
                  <th>Registered</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-200">
                {filtered.map((user) => (
                  <tr key={user.id} className={processingIds.has(user.id) ? 'opacity-50' : ''}>
                    <td>
                      <input
                        type="checkbox"
                        checked={selected.has(user.id)}
                        onChange={() => toggleSelect(user.id)}
                        className="h-4 w-4 text-primary-600 rounded border-gray-300"
                      />
                    </td>
                    <td>
                      <Link to={`/users/${user.id}`} className="flex items-center gap-3 hover:text-primary-600">
                        <div className="w-10 h-10 bg-gray-200 rounded-full flex items-center justify-center">
                          <span className="text-sm font-medium text-gray-600">
                            {user.displayName.charAt(0)}
                          </span>
                        </div>
                        <div>
                          <p className="font-medium">{user.displayName}</p>
                          <p className="text-sm text-gray-500">{user.email}</p>
                        </div>
                      </Link>
                    </td>
                    <td>
                      <div className="flex items-center gap-2">
                        <PlatformIcon platform={user.registrationSource} />
                        <span className="text-sm capitalize">{user.registrationSource}</span>
                      </div>
                    </td>
                    <td>
                      {user.emailVerified ? (
                        <span className="badge badge-success">Verified</span>
                      ) : (
                        <span className="badge badge-warning">Unverified</span>
                      )}
                    </td>
                    <td>
                      <div>
                        <p className="text-sm">{formatDate(user.createdAt)}</p>
                        <p className="text-xs text-gray-400">{formatRelative(user.createdAt)}</p>
                      </div>
                    </td>
                    <td>
                      <div className="flex gap-2">
                        <button
                          onClick={() => setShowApproveConfirm(user.id)}
                          disabled={processingIds.has(user.id)}
                          className="p-2 rounded-lg text-green-600 hover:bg-green-50 transition-colors"
                          title="Approve"
                        >
                          <CheckCircle className="w-5 h-5" />
                        </button>
                        <button
                          onClick={() => setShowDeclineModal(user.id)}
                          disabled={processingIds.has(user.id)}
                          className="p-2 rounded-lg text-red-600 hover:bg-red-50 transition-colors"
                          title="Decline"
                        >
                          <XCircle className="w-5 h-5" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
                {filtered.length === 0 && (
                  <tr>
                    <td colSpan={7} className="text-center py-12">
                      <CheckCircle className="w-12 h-12 text-green-300 mx-auto mb-3" />
                      <p className="text-gray-500 font-medium">All caught up!</p>
                      <p className="text-sm text-gray-400">No pending registrations to review</p>
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Approve Confirmation Modal */}
      {showApproveConfirm && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black bg-opacity-50">
          <div className="bg-white rounded-xl shadow-xl max-w-md w-full mx-4 p-6">
            <h3 className="text-lg font-semibold text-gray-900">Approve Registration</h3>
            <p className="mt-2 text-sm text-gray-500">
              This will activate the user's account and send them a welcome notification.
            </p>
            <div className="mt-4">
              <label className="label">Welcome Note (optional)</label>
              <textarea
                value={welcomeNote}
                onChange={(e) => setWelcomeNote(e.target.value)}
                placeholder="Welcome to AI Fitness Coach! We're excited to have you..."
                className="input"
                rows={3}
              />
            </div>
            <div className="mt-6 flex gap-3 justify-end">
              <button onClick={() => { setShowApproveConfirm(null); setWelcomeNote(''); }} className="btn-secondary">
                Cancel
              </button>
              <button
                onClick={() => handleApprove(showApproveConfirm)}
                disabled={approveRegistration.isPending}
                className="btn-primary"
              >
                {approveRegistration.isPending ? 'Approving...' : 'Approve'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Decline Modal */}
      {(showDeclineModal || showBulkDeclineModal) && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black bg-opacity-50">
          <div className="bg-white rounded-xl shadow-xl max-w-md w-full mx-4 p-6">
            <h3 className="text-lg font-semibold text-gray-900">
              {showBulkDeclineModal ? `Decline ${selected.size} Registrations` : 'Decline Registration'}
            </h3>
            <p className="mt-2 text-sm text-gray-500">
              Please select a reason for declining. The user will be notified via email.
            </p>
            <div className="mt-4 space-y-4">
              <div>
                <label className="label">Reason *</label>
                <select
                  value={declineReason}
                  onChange={(e) => setDeclineReason(e.target.value as DeclineReason)}
                  className="input"
                >
                  {DECLINE_REASONS.map((r) => (
                    <option key={r.value} value={r.value}>{r.label}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="label">Notes {declineReason === 'other' ? '*' : '(optional)'}</label>
                <textarea
                  value={declineNotes}
                  onChange={(e) => setDeclineNotes(e.target.value)}
                  placeholder="Additional context..."
                  className="input"
                  rows={3}
                />
              </div>
            </div>
            <div className="mt-6 flex gap-3 justify-end">
              <button
                onClick={() => {
                  setShowDeclineModal(null);
                  setShowBulkDeclineModal(false);
                  setDeclineReason('incomplete_info');
                  setDeclineNotes('');
                }}
                className="btn-secondary"
              >
                Cancel
              </button>
              <button
                onClick={() => showBulkDeclineModal ? handleBulkDecline() : handleDecline(showDeclineModal!)}
                disabled={(declineReason === 'other' && !declineNotes.trim()) || declineRegistration.isPending || bulkDecline.isPending}
                className="btn-danger"
              >
                {showBulkDeclineModal ? `Decline ${selected.size} Users` : 'Decline'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
