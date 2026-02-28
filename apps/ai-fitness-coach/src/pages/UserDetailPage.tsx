import { useState } from 'react';
import { useParams, Link, useNavigate } from 'react-router-dom';
import {
  ArrowLeft, Mail, Calendar, Activity, CreditCard, Loader2, AlertTriangle,
  Pencil, Trash2, CheckCircle, XCircle,
  Shield, Watch, Hash,
} from 'lucide-react';
import {
  useUser, useUpdateUser, useDeleteUser, useHardDeleteUser,
  useApproveRegistration, useDeclineRegistration,
} from '@/hooks/useUsers';
import { useAuth } from '@/components/AuthProvider';
import type { UserRole, SubscriptionTier, DeclineReason } from '@/types/user';
import { DECLINE_REASON_LABELS, ROLE_LABELS } from '@/types/user';

const DEVICE_TYPES = [
  { value: 'apple_watch', label: 'Apple Watch' },
  { value: 'fitbit', label: 'Fitbit' },
  { value: 'garmin', label: 'Garmin' },
] as const;

export default function UserDetailPage() {
  const { userId } = useParams<{ userId: string }>();
  const navigate = useNavigate();
  const { user: currentUser } = useAuth();
  const { data: user, isLoading, isError, error } = useUser(userId!);
  const isSuperAdmin = currentUser?.role === 'super_admin';

  // Modals
  const [showEditModal, setShowEditModal] = useState(false);
  const [showDeleteModal, setShowDeleteModal] = useState(false);
  const [showHardDeleteModal, setShowHardDeleteModal] = useState(false);
  const [showApproveModal, setShowApproveModal] = useState(false);
  const [showDeclineModal, setShowDeclineModal] = useState(false);

  // Edit form state
  const [editDisplayName, setEditDisplayName] = useState('');
  const [editRole, setEditRole] = useState<UserRole>('user');
  const [editTier, setEditTier] = useState<SubscriptionTier>('free');
  const [editDeviceType, setEditDeviceType] = useState('');
  const [editDeviceId, setEditDeviceId] = useState('');

  // Approve/Decline state
  const [welcomeNote, setWelcomeNote] = useState('');
  const [declineReason, setDeclineReason] = useState<DeclineReason>('incomplete_info');
  const [declineNotes, setDeclineNotes] = useState('');

  // Mutations
  const updateUser = useUpdateUser();
  const deleteUser = useDeleteUser();
  const hardDeleteUser = useHardDeleteUser();
  const approveRegistration = useApproveRegistration();
  const declineRegistration = useDeclineRegistration();

  const openEditModal = () => {
    if (!user) return;
    setEditDisplayName(user.displayName);
    setEditRole((user.role as UserRole) || 'user');
    setEditTier(user.subscriptionTier || 'free');
    setEditDeviceType(user.deviceType || '');
    setEditDeviceId(user.deviceId || '');
    setShowEditModal(true);
  };

  const handleSaveEdit = async () => {
    if (!userId) return;
    await updateUser.mutateAsync({
      id: userId,
      data: {
        displayName: editDisplayName,
        role: editRole,
        subscriptionTier: editTier,
        deviceType: editDeviceType || undefined,
        deviceId: editDeviceId || undefined,
      },
    });
    setShowEditModal(false);
  };

  const handleDelete = async () => {
    if (!userId) return;
    await deleteUser.mutateAsync(userId);
    navigate('/users');
  };

  const handleHardDelete = async () => {
    if (!userId) return;
    await hardDeleteUser.mutateAsync(userId);
    navigate('/users');
  };

  const handleApprove = async () => {
    if (!userId) return;
    await approveRegistration.mutateAsync({
      userId,
      data: welcomeNote ? { welcomeNote } : undefined,
    });
    setShowApproveModal(false);
    setWelcomeNote('');
  };

  const handleDecline = async () => {
    if (!userId) return;
    await declineRegistration.mutateAsync({
      userId,
      data: { reason: declineReason, notes: declineNotes || undefined },
    });
    setShowDeclineModal(false);
    setDeclineReason('incomplete_info');
    setDeclineNotes('');
  };

  if (isLoading) {
    return (
      <div className="space-y-6">
        <Link to="/users" className="inline-flex items-center gap-2 text-sm text-gray-600 hover:text-gray-900">
          <ArrowLeft className="w-4 h-4" /> Back to Users
        </Link>
        <div className="flex items-center justify-center py-12">
          <Loader2 className="w-8 h-8 animate-spin text-primary-600" />
        </div>
      </div>
    );
  }

  if (isError || !user) {
    return (
      <div className="space-y-6">
        <Link to="/users" className="inline-flex items-center gap-2 text-sm text-gray-600 hover:text-gray-900">
          <ArrowLeft className="w-4 h-4" /> Back to Users
        </Link>
        <div className="card text-center py-12">
          <AlertTriangle className="w-12 h-12 text-red-400 mx-auto mb-3" />
          <p className="text-gray-900 font-medium">Failed to load user</p>
          <p className="text-sm text-gray-500 mt-1">
            {error instanceof Error ? error.message : 'User not found or an unexpected error occurred'}
          </p>
        </div>
      </div>
    );
  }

  const statusColors: Record<string, string> = {
    active: 'badge-success',
    pending: 'bg-yellow-100 text-yellow-800',
    declined: 'badge-error',
    suspended: 'bg-orange-100 text-orange-800',
    deleted: 'bg-gray-100 text-gray-800',
  };

  const roleColors: Record<string, string> = {
    user: 'bg-gray-100 text-gray-700',
    admin: 'bg-blue-100 text-blue-700',
    super_admin: 'bg-purple-100 text-purple-700',
  };

  const statusBadge = statusColors[user.registrationStatus] || 'badge-error';
  const roleBadge = roleColors[user.role || 'user'] || 'bg-gray-100 text-gray-700';

  return (
    <div className="space-y-6">
      {/* Back link */}
      <Link to="/users" className="inline-flex items-center gap-2 text-sm text-gray-600 hover:text-gray-900">
        <ArrowLeft className="w-4 h-4" /> Back to Users
      </Link>

      {/* User header */}
      <div className="card">
        <div className="flex flex-col sm:flex-row items-start sm:items-center gap-4">
          <div className="w-20 h-20 bg-gray-200 rounded-full flex items-center justify-center">
            <span className="text-2xl font-medium text-gray-600">
              {user.displayName.charAt(0)}
            </span>
          </div>
          <div className="flex-1">
            <div className="flex items-center gap-3 flex-wrap">
              <h1 className="text-2xl font-bold text-gray-900">{user.displayName}</h1>
              <span className={`badge ${statusBadge}`}>{user.registrationStatus}</span>
              <span className={`badge ${roleBadge}`}>
                {ROLE_LABELS[(user.role as UserRole) || 'user'] || user.role}
              </span>
            </div>
            <p className="text-gray-500">{user.email}</p>
          </div>
          <div className="flex gap-2 flex-wrap">
            {user.registrationStatus === 'pending' && (
              <>
                <button onClick={() => setShowApproveModal(true)} className="inline-flex items-center gap-1.5 px-3 py-2 bg-green-600 text-white rounded-lg text-sm hover:bg-green-700">
                  <CheckCircle className="w-4 h-4" /> Approve
                </button>
                <button onClick={() => setShowDeclineModal(true)} className="inline-flex items-center gap-1.5 px-3 py-2 bg-red-600 text-white rounded-lg text-sm hover:bg-red-700">
                  <XCircle className="w-4 h-4" /> Decline
                </button>
              </>
            )}
            <button onClick={openEditModal} className="btn-secondary inline-flex items-center gap-1.5">
              <Pencil className="w-4 h-4" /> Edit
            </button>
            <button onClick={() => setShowDeleteModal(true)} className="btn-danger inline-flex items-center gap-1.5">
              <Trash2 className="w-4 h-4" /> Delete
            </button>
            {isSuperAdmin && (
              <button onClick={() => setShowHardDeleteModal(true)} className="inline-flex items-center gap-1.5 px-3 py-2 bg-red-900 text-white rounded-lg text-sm hover:bg-red-950">
                <Trash2 className="w-4 h-4" /> Permanently Delete
              </button>
            )}
          </div>
        </div>
      </div>

      {/* Details grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Account info */}
        <div className="card">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">Account Information</h3>
          <div className="space-y-4">
            <InfoRow icon={<Mail className="w-5 h-5 text-gray-400" />} label="Email" value={user.email} />
            <InfoRow icon={<Shield className="w-5 h-5 text-gray-400" />} label="Role" value={ROLE_LABELS[(user.role as UserRole) || 'user'] || user.role || 'user'} />
            <InfoRow icon={<CreditCard className="w-5 h-5 text-gray-400" />} label="Subscription" value={<span className="capitalize">{user.subscriptionTier}</span>} />
            <InfoRow icon={<Calendar className="w-5 h-5 text-gray-400" />} label="Joined" value={user.createdAt ? new Date(user.createdAt).toLocaleDateString() : '-'} />
            <InfoRow icon={<Activity className="w-5 h-5 text-gray-400" />} label="Last Active" value={user.lastActiveAt ? new Date(user.lastActiveAt).toLocaleDateString() : '-'} />
            <InfoRow
              icon={<CheckCircle className="w-5 h-5 text-gray-400" />}
              label="Email Verified"
              value={user.emailVerified ? <span className="text-green-600">Yes</span> : <span className="text-gray-400">No</span>}
            />
          </div>
        </div>

        {/* Device info */}
        <div className="card">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">Device Information</h3>
          <div className="space-y-4">
            <InfoRow
              icon={<Watch className="w-5 h-5 text-gray-400" />}
              label="Device Type"
              value={
                user.deviceType
                  ? DEVICE_TYPES.find((d) => d.value === user.deviceType)?.label || user.deviceType
                  : <span className="text-gray-400">Not set</span>
              }
            />
            <InfoRow
              icon={<Hash className="w-5 h-5 text-gray-400" />}
              label="Device ID"
              value={user.deviceId || <span className="text-gray-400">Not set</span>}
            />
          </div>

          {/* Approval/Decline info */}
          {user.approvedAt && (
            <div className="mt-6 pt-4 border-t">
              <h4 className="text-sm font-medium text-gray-700 mb-2">Approval Info</h4>
              <p className="text-sm text-gray-500">Approved on {new Date(user.approvedAt).toLocaleDateString()}</p>
              {user.welcomeNote && <p className="text-sm text-gray-500 mt-1">Note: {user.welcomeNote}</p>}
            </div>
          )}
          {user.declinedAt && (
            <div className="mt-6 pt-4 border-t">
              <h4 className="text-sm font-medium text-gray-700 mb-2">Decline Info</h4>
              <p className="text-sm text-gray-500">Declined on {new Date(user.declinedAt).toLocaleDateString()}</p>
              {user.declineReason && (
                <p className="text-sm text-gray-500 mt-1">
                  Reason: {DECLINE_REASON_LABELS[user.declineReason] || user.declineReason}
                </p>
              )}
              {user.declineNotes && <p className="text-sm text-gray-500 mt-1">Notes: {user.declineNotes}</p>}
            </div>
          )}
        </div>
      </div>

      {/* ─── Edit Modal ─── */}
      {showEditModal && (
        <Modal title="Edit User" onClose={() => setShowEditModal(false)}>
          <div className="space-y-4">
            <div>
              <label className="label">Display Name</label>
              <input type="text" value={editDisplayName} onChange={(e) => setEditDisplayName(e.target.value)} className="input" />
            </div>
            <div>
              <label className="label">Role</label>
              <select value={editRole} onChange={(e) => setEditRole(e.target.value as UserRole)} className="input">
                <option value="user">User</option>
                <option value="admin">Admin</option>
                <option value="super_admin">Super Admin</option>
              </select>
            </div>
            <div>
              <label className="label">Subscription Tier</label>
              <select value={editTier} onChange={(e) => setEditTier(e.target.value as SubscriptionTier)} className="input">
                <option value="free">Free</option>
                <option value="premium">Premium</option>
                <option value="enterprise">Enterprise</option>
              </select>
            </div>
            <div>
              <label className="label">Device Type</label>
              <select value={editDeviceType} onChange={(e) => setEditDeviceType(e.target.value)} className="input">
                <option value="">None</option>
                {DEVICE_TYPES.map((dt) => (
                  <option key={dt.value} value={dt.value}>{dt.label}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="label">Device ID</label>
              <input type="text" value={editDeviceId} onChange={(e) => setEditDeviceId(e.target.value)} className="input" placeholder="Device serial number or user ID" />
            </div>
          </div>
          <div className="flex justify-end gap-3 mt-6">
            <button onClick={() => setShowEditModal(false)} className="btn-secondary">Cancel</button>
            <button onClick={handleSaveEdit} disabled={updateUser.isPending} className="btn-primary">
              {updateUser.isPending ? 'Saving...' : 'Save Changes'}
            </button>
          </div>
        </Modal>
      )}

      {/* ─── Delete Modal ─── */}
      {showDeleteModal && (
        <Modal title="Delete User" onClose={() => setShowDeleteModal(false)}>
          <div className="flex items-start gap-3 mb-4">
            <AlertTriangle className="w-6 h-6 text-red-500 flex-shrink-0 mt-0.5" />
            <div>
              <p className="text-gray-900 font-medium">Are you sure you want to delete this user?</p>
              <p className="text-sm text-gray-500 mt-1">
                This will deactivate <strong>{user.displayName}</strong>&apos;s account. This action can be reversed by an admin.
              </p>
            </div>
          </div>
          <div className="flex justify-end gap-3">
            <button onClick={() => setShowDeleteModal(false)} className="btn-secondary">Cancel</button>
            <button onClick={handleDelete} disabled={deleteUser.isPending} className="btn-danger">
              {deleteUser.isPending ? 'Deleting...' : 'Delete User'}
            </button>
          </div>
        </Modal>
      )}

      {/* ─── Hard Delete Modal ─── */}
      {showHardDeleteModal && (
        <Modal title="Permanently Delete User" onClose={() => setShowHardDeleteModal(false)}>
          <div className="flex items-start gap-3 mb-4">
            <AlertTriangle className="w-6 h-6 text-red-600 flex-shrink-0 mt-0.5" />
            <div>
              <p className="text-gray-900 font-medium">This action is irreversible!</p>
              <p className="text-sm text-gray-500 mt-1">
                This will permanently remove <strong>{user.displayName}</strong> and all associated data (preferences, devices) from the database. This cannot be undone.
              </p>
            </div>
          </div>
          <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg text-sm mb-4">
            Only use this for GDPR requests or when the user record must be completely removed from the system.
          </div>
          <div className="flex justify-end gap-3">
            <button onClick={() => setShowHardDeleteModal(false)} className="btn-secondary">Cancel</button>
            <button onClick={handleHardDelete} disabled={hardDeleteUser.isPending} className="inline-flex items-center gap-1.5 px-4 py-2 bg-red-900 text-white rounded-lg text-sm hover:bg-red-950 disabled:opacity-50">
              {hardDeleteUser.isPending ? 'Deleting...' : 'Permanently Delete'}
            </button>
          </div>
        </Modal>
      )}

      {/* ─── Approve Modal ─── */}
      {showApproveModal && (
        <Modal title="Approve Registration" onClose={() => setShowApproveModal(false)}>
          <p className="text-gray-600 mb-4">
            Approve <strong>{user.displayName}</strong>&apos;s registration? They will be able to sign in.
          </p>
          <div className="mb-4">
            <label className="label">Welcome Note (optional)</label>
            <textarea value={welcomeNote} onChange={(e) => setWelcomeNote(e.target.value)} className="input" rows={3} placeholder="Add a welcome message..." />
          </div>
          <div className="flex justify-end gap-3">
            <button onClick={() => setShowApproveModal(false)} className="btn-secondary">Cancel</button>
            <button onClick={handleApprove} disabled={approveRegistration.isPending} className="inline-flex items-center gap-1.5 px-4 py-2 bg-green-600 text-white rounded-lg text-sm hover:bg-green-700 disabled:opacity-50">
              {approveRegistration.isPending ? 'Approving...' : 'Approve'}
            </button>
          </div>
        </Modal>
      )}

      {/* ─── Decline Modal ─── */}
      {showDeclineModal && (
        <Modal title="Decline Registration" onClose={() => setShowDeclineModal(false)}>
          <p className="text-gray-600 mb-4">
            Decline <strong>{user.displayName}</strong>&apos;s registration?
          </p>
          <div className="space-y-4 mb-4">
            <div>
              <label className="label">Reason</label>
              <select value={declineReason} onChange={(e) => setDeclineReason(e.target.value as DeclineReason)} className="input">
                {Object.entries(DECLINE_REASON_LABELS).map(([value, label]) => (
                  <option key={value} value={value}>{label}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="label">Notes {declineReason === 'other' && <span className="text-red-500">*</span>}</label>
              <textarea value={declineNotes} onChange={(e) => setDeclineNotes(e.target.value)} className="input" rows={3} placeholder="Additional notes..." />
            </div>
          </div>
          <div className="flex justify-end gap-3">
            <button onClick={() => setShowDeclineModal(false)} className="btn-secondary">Cancel</button>
            <button
              onClick={handleDecline}
              disabled={declineRegistration.isPending || (declineReason === 'other' && !declineNotes.trim())}
              className="btn-danger"
            >
              {declineRegistration.isPending ? 'Declining...' : 'Decline'}
            </button>
          </div>
        </Modal>
      )}
    </div>
  );
}

function InfoRow({ icon, label, value }: { icon: React.ReactNode; label: string; value: React.ReactNode }) {
  return (
    <div className="flex items-center gap-3">
      {icon}
      <div>
        <p className="text-sm text-gray-500">{label}</p>
        <p className="font-medium">{value}</p>
      </div>
    </div>
  );
}

function Modal({ title, onClose, children }: { title: string; onClose: () => void; children: React.ReactNode }) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40">
      <div className="bg-white rounded-xl shadow-xl w-full max-w-md mx-4 p-6">
        <div className="flex items-center justify-between mb-4">
          <h4 className="text-lg font-semibold">{title}</h4>
          <button onClick={onClose} className="text-gray-400 hover:text-gray-600 text-xl leading-none">&times;</button>
        </div>
        {children}
      </div>
    </div>
  );
}

