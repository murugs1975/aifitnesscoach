import { useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Search,
  MoreVertical,
  ChevronLeft,
  ChevronRight,
  Download,
  Clock,
  Loader2,
  AlertTriangle,
  CheckCircle,
  XCircle,
  Link2,
} from 'lucide-react';
import { useUsers, useApproveRegistration, useDeclineRegistration } from '@/hooks/useUsers';
import type { User, DeclineReason } from '@/types/user';
import { DECLINE_REASON_LABELS } from '@/types/user';

function getStatusBadge(status: User['registrationStatus']) {
  const styles: Record<string, string> = {
    active: 'badge-success',
    pending: 'badge-warning',
    declined: 'badge-error',
    suspended: 'badge-error',
  };
  return styles[status] || 'badge-info';
}

function getTierBadge(tier: User['subscriptionTier']) {
  if (tier === 'enterprise') return 'text-purple-600 bg-purple-50';
  if (tier === 'premium') return 'text-blue-600 bg-blue-50';
  return 'text-gray-600 bg-gray-50';
}

export default function UsersPage() {
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');
  const [tierFilter, setTierFilter] = useState('all');
  const [page, setPage] = useState(1);
  const [showApproveConfirm, setShowApproveConfirm] = useState<string | null>(null);
  const [showDeclineModal, setShowDeclineModal] = useState<string | null>(null);
  const [declineReason, setDeclineReason] = useState<DeclineReason>('incomplete_info');
  const [declineNotes, setDeclineNotes] = useState('');

  const { data, isLoading, isError, error } = useUsers({
    search: searchQuery || undefined,
    status: statusFilter !== 'all' ? statusFilter : undefined,
    tier: tierFilter !== 'all' ? tierFilter : undefined,
    page,
    limit: 10,
  });

  const approveRegistration = useApproveRegistration();
  const declineRegistration = useDeclineRegistration();

  const users = data?.data ?? [];
  const total = data?.total ?? 0;
  const totalPages = data?.totalPages ?? 1;
  const currentPage = data?.page ?? 1;

  const pendingCount = users.filter((u) => u.registrationStatus === 'pending').length;
  const activeCount = users.filter((u) => u.registrationStatus === 'active').length;
  const suspendedDeclinedCount = users.filter(
    (u) => u.registrationStatus === 'suspended' || u.registrationStatus === 'declined'
  ).length;

  const handleApprove = (id: string) => {
    approveRegistration.mutate(
      { userId: id },
      { onSuccess: () => setShowApproveConfirm(null) },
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
      },
    );
  };

  return (
    <div className="space-y-6">
      {/* Page header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Users</h1>
          <p className="mt-1 text-sm text-gray-500">
            Manage platform users and their accounts
          </p>
        </div>
        <div className="flex gap-3">
          {pendingCount > 0 && (
            <Link to="/users/pending" className="btn-secondary">
              <Clock className="w-4 h-4 mr-2" />
              Pending ({pendingCount})
            </Link>
          )}
          <button className="btn-primary">
            <Download className="w-4 h-4 mr-2" />
            Export Users
          </button>
        </div>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <div className="card text-center">
          <p className="text-2xl font-bold text-gray-900">{total}</p>
          <p className="text-sm text-gray-500">Total</p>
        </div>
        <div className="card text-center">
          <p className="text-2xl font-bold text-green-600">{activeCount}</p>
          <p className="text-sm text-gray-500">Active</p>
        </div>
        <div className="card text-center">
          <p className="text-2xl font-bold text-yellow-600">{pendingCount}</p>
          <p className="text-sm text-gray-500">Pending</p>
        </div>
        <div className="card text-center">
          <p className="text-2xl font-bold text-red-600">{suspendedDeclinedCount}</p>
          <p className="text-sm text-gray-500">Suspended/Declined</p>
        </div>
      </div>

      {/* Filters */}
      <div className="card">
        <div className="flex flex-col sm:flex-row gap-4">
          <div className="flex-1 relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
            <input
              type="text"
              placeholder="Search users by name or email..."
              value={searchQuery}
              onChange={(e) => {
                setSearchQuery(e.target.value);
                setPage(1);
              }}
              className="input pl-10"
            />
          </div>
          <div className="flex gap-2">
            <select
              value={statusFilter}
              onChange={(e) => {
                setStatusFilter(e.target.value);
                setPage(1);
              }}
              className="input w-auto"
            >
              <option value="all">All Status</option>
              <option value="active">Active</option>
              <option value="pending">Pending</option>
              <option value="declined">Declined</option>
              <option value="suspended">Suspended</option>
            </select>
            <select
              value={tierFilter}
              onChange={(e) => {
                setTierFilter(e.target.value);
                setPage(1);
              }}
              className="input w-auto"
            >
              <option value="all">All Tiers</option>
              <option value="free">Free</option>
              <option value="premium">Premium</option>
              <option value="enterprise">Enterprise</option>
            </select>
          </div>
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
          <p className="text-gray-900 font-medium">Failed to load users</p>
          <p className="text-sm text-gray-500 mt-1">
            {error instanceof Error ? error.message : 'An unexpected error occurred'}
          </p>
        </div>
      )}

      {/* Users table */}
      {!isLoading && !isError && (
        <div className="card p-0 overflow-hidden">
          <div className="overflow-x-auto">
            <table className="table">
              <thead>
                <tr>
                  <th>User</th>
                  <th>Status</th>
                  <th>Device</th>
                  <th>Tier</th>
                  <th>Joined</th>
                  <th>Last Active</th>
                  <th className="w-24"></th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-200">
                {users.map((user) => (
                  <tr
                    key={user.id}
                    className={
                      (approveRegistration.isPending && approveRegistration.variables?.userId === user.id) ||
                      (declineRegistration.isPending && declineRegistration.variables?.userId === user.id)
                        ? 'opacity-50'
                        : ''
                    }
                  >
                    <td>
                      <Link
                        to={`/users/${user.id}`}
                        className="flex items-center gap-3 hover:text-primary-600"
                      >
                        <div className="w-10 h-10 bg-gray-200 rounded-full flex items-center justify-center">
                          <span className="text-sm font-medium text-gray-600">
                            {user.displayName?.charAt(0) ?? '?'}
                          </span>
                        </div>
                        <div>
                          <p className="font-medium">{user.displayName}</p>
                          <p className="text-sm text-gray-500">{user.email}</p>
                        </div>
                      </Link>
                    </td>
                    <td>
                      <span className={`badge ${getStatusBadge(user.registrationStatus)}`}>
                        {user.registrationStatus}
                      </span>
                    </td>
                    <td>
                      {user.deviceType || user.deviceId ? (
                        <div className="text-xs">
                          {user.deviceType && (
                            <span className="inline-flex items-center gap-1 font-medium text-blue-700 bg-blue-50 px-2 py-0.5 rounded-full">
                              <Link2 className="w-3 h-3" />
                              {user.deviceType.replace('_', ' ')}
                            </span>
                          )}
                          {user.deviceId && (
                            <p className="text-gray-500 mt-0.5 font-mono">{user.deviceId}</p>
                          )}
                        </div>
                      ) : (
                        <span className="text-xs text-gray-400">No device</span>
                      )}
                    </td>
                    <td>
                      <span className={`text-xs font-medium px-2 py-1 rounded ${getTierBadge(user.subscriptionTier)}`}>
                        {user.subscriptionTier}
                      </span>
                    </td>
                    <td>{user.createdAt}</td>
                    <td>{user.lastActiveAt ?? '-'}</td>
                    <td>
                      {user.registrationStatus === 'pending' ? (
                        <div className="flex gap-1">
                          <button
                            onClick={() => setShowApproveConfirm(user.id)}
                            disabled={approveRegistration.isPending}
                            className="p-1.5 rounded-lg text-green-600 hover:bg-green-50 transition-colors"
                            title="Approve"
                          >
                            <CheckCircle className="w-5 h-5" />
                          </button>
                          <button
                            onClick={() => setShowDeclineModal(user.id)}
                            disabled={declineRegistration.isPending}
                            className="p-1.5 rounded-lg text-red-600 hover:bg-red-50 transition-colors"
                            title="Decline"
                          >
                            <XCircle className="w-5 h-5" />
                          </button>
                        </div>
                      ) : (
                        <button className="p-1 rounded hover:bg-gray-100">
                          <MoreVertical className="w-5 h-5 text-gray-400" />
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Pagination */}
          <div className="flex items-center justify-between px-6 py-4 border-t border-gray-200">
            <p className="text-sm text-gray-500">
              Showing <span className="font-medium">{users.length > 0 ? (currentPage - 1) * 10 + 1 : 0}</span> to{' '}
              <span className="font-medium">{(currentPage - 1) * 10 + users.length}</span> of{' '}
              <span className="font-medium">{total}</span> results
            </p>
            <div className="flex gap-2">
              <button
                className="btn-secondary"
                disabled={currentPage <= 1}
                onClick={() => setPage((p) => Math.max(1, p - 1))}
              >
                <ChevronLeft className="w-4 h-4" />
              </button>
              <button
                className="btn-secondary"
                disabled={currentPage >= totalPages}
                onClick={() => setPage((p) => p + 1)}
              >
                <ChevronRight className="w-4 h-4" />
              </button>
            </div>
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
            <div className="mt-6 flex gap-3 justify-end">
              <button onClick={() => setShowApproveConfirm(null)} className="btn-secondary">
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
      {showDeclineModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black bg-opacity-50">
          <div className="bg-white rounded-xl shadow-xl max-w-md w-full mx-4 p-6">
            <h3 className="text-lg font-semibold text-gray-900">Decline Registration</h3>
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
                  {Object.entries(DECLINE_REASON_LABELS).map(([value, label]) => (
                    <option key={value} value={value}>{label}</option>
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
                  setDeclineReason('incomplete_info');
                  setDeclineNotes('');
                }}
                className="btn-secondary"
              >
                Cancel
              </button>
              <button
                onClick={() => handleDecline(showDeclineModal)}
                disabled={(declineReason === 'other' && !declineNotes.trim()) || declineRegistration.isPending}
                className="btn-danger"
              >
                {declineRegistration.isPending ? 'Declining...' : 'Decline'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
