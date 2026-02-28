import { useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Users,
  MessageSquare,

  Activity,
  Clock,
  Cpu,
  CheckCircle,
  XCircle,
  Shield,
  ArrowRight,
  AlertCircle,
  Loader2,
  Trash2,
  Edit,
  Eye,
  type LucideIcon,
} from 'lucide-react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  LineChart,
  Line,
} from 'recharts';
import { useDashboardStats, useTimeSeries } from '@hooks/useAnalytics';
import { useAuditLogs } from '@/hooks/useAuditLogs';
import type { AuditLog } from '@/types/audit';

function getActivityIcon(action: string): { icon: LucideIcon; color: string } {
  const lower = action.toLowerCase();
  if (lower.includes('approve')) return { icon: CheckCircle, color: 'text-green-500' };
  if (lower.includes('decline') || lower.includes('reject')) return { icon: XCircle, color: 'text-red-500' };
  if (lower.includes('delete') || lower.includes('remove')) return { icon: Trash2, color: 'text-red-500' };
  if (lower.includes('update') || lower.includes('edit')) return { icon: Edit, color: 'text-blue-500' };
  if (lower.includes('create') || lower.includes('register')) return { icon: CheckCircle, color: 'text-green-500' };
  if (lower.includes('suspend') || lower.includes('deactivate')) return { icon: AlertCircle, color: 'text-yellow-500' };
  if (lower.includes('view') || lower.includes('read')) return { icon: Eye, color: 'text-gray-500' };
  if (lower.includes('role') || lower.includes('permission')) return { icon: Shield, color: 'text-purple-500' };
  return { icon: Activity, color: 'text-gray-500' };
}

function getActivityDescription(log: AuditLog): string {
  const action = log.action.replace(/_/g, ' ');
  const resource = log.resourceType ? `${log.resourceType}` : '';
  if (resource && log.resourceId) {
    return `${action} on ${resource} (${log.resourceId.substring(0, 8)}...)`;
  }
  if (resource) {
    return `${action} on ${resource}`;
  }
  return action;
}

function formatTimeAgo(timestamp: string): string {
  const now = new Date();
  const then = new Date(timestamp);
  const diffMs = now.getTime() - then.getTime();
  const diffMins = Math.floor(diffMs / 60000);
  if (diffMins < 1) return 'just now';
  if (diffMins < 60) return `${diffMins}m ago`;
  const diffHours = Math.floor(diffMins / 60);
  if (diffHours < 24) return `${diffHours}h ago`;
  const diffDays = Math.floor(diffHours / 24);
  if (diffDays < 30) return `${diffDays}d ago`;
  return then.toLocaleDateString();
}

const dateRanges = [
  { id: '7d' as const, name: 'Last 7 days' },
  { id: '30d' as const, name: 'Last 30 days' },
  { id: '90d' as const, name: 'Last 90 days' },
];

export default function DashboardPage() {
  const [selectedRange, setSelectedRange] = useState<'7d' | '30d' | '90d'>('30d');
  const { data: dashboardStats, isLoading: statsLoading } = useDashboardStats();
  const { data: timeSeries, isLoading: tsLoading } = useTimeSeries({ dateRange: selectedRange });
  const { data: auditData, isLoading: auditLoading } = useAuditLogs({ limit: 5 });

  const recentActivity = auditData?.data ?? [];
  const isLoading = statsLoading || tsLoading;

  const stats = [
    {
      name: 'Total Users',
      value: dashboardStats?.totalUsers?.toLocaleString() ?? '—',
      icon: Users,
    },
    {
      name: 'Active Users',
      value: dashboardStats?.activeUsers?.toLocaleString() ?? '—',
      icon: Activity,
    },
    {
      name: 'Pending Registrations',
      value: dashboardStats?.pendingRegistrations?.toLocaleString() ?? '—',
      icon: Clock,
    },
    {
      name: 'Avg AI Response',
      value: dashboardStats?.aiResponseAvg ? `${dashboardStats.aiResponseAvg.toFixed(0)}ms` : '—',
      icon: Cpu,
    },
    {
      name: 'Active Rules',
      value: dashboardStats?.activeRules?.toLocaleString() ?? '—',
      icon: Shield,
    },
    {
      name: 'AI Interactions (7d)',
      value: dashboardStats?.totalInteractions?.toLocaleString() ?? '—',
      icon: MessageSquare,
    },
  ];

  // Format chart data
  const userGrowthData = timeSeries?.userGrowth?.map((d) => ({
    date: new Date(d.date).toLocaleDateString('en-US', { month: 'short', day: 'numeric' }),
    users: d.newUsers,
  })) ?? [];

  const aiPerformanceData = timeSeries?.aiResponseTime?.map((d) => ({
    date: new Date(d.date).toLocaleDateString('en-US', { month: 'short', day: 'numeric' }),
    responseTime: d.avgResponseMs,
    count: d.count ?? 0,
  })) ?? [];

  return (
    <div className="space-y-6">
      {/* Page header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Admin Dashboard</h1>
          <p className="mt-1 text-sm text-gray-500">
            Overview of your AI Fitness Coach platform
          </p>
        </div>
        <select
          value={selectedRange}
          onChange={(e) => setSelectedRange(e.target.value as '7d' | '30d' | '90d')}
          className="rounded-lg border border-gray-300 px-3 py-2 text-sm focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
        >
          {dateRanges.map((range) => (
            <option key={range.id} value={range.id}>
              {range.name}
            </option>
          ))}
        </select>
      </div>

      {/* Loading */}
      {isLoading && (
        <div className="flex items-center justify-center py-8">
          <Loader2 className="w-6 h-6 animate-spin text-primary-600" />
        </div>
      )}

      {/* Pending registrations alert */}
      {(dashboardStats?.pendingRegistrations ?? 0) > 0 && (
        <Link
          to="/users/pending"
          className="card flex items-center justify-between border-l-4 border-l-yellow-500 hover:bg-yellow-50 transition-colors"
        >
          <div className="flex items-center gap-3">
            <div className="p-2 bg-yellow-100 rounded-lg">
              <Clock className="w-5 h-5 text-yellow-600" />
            </div>
            <div>
              <p className="font-medium text-gray-900">
                {dashboardStats?.pendingRegistrations} Pending Registrations
              </p>
              <p className="text-sm text-gray-500">
                Review and approve new user registrations
              </p>
            </div>
          </div>
          <ArrowRight className="w-5 h-5 text-gray-400" />
        </Link>
      )}

      {/* Stats grid */}
      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3">
        {stats.map((stat) => (
          <div key={stat.name} className="card">
            <div className="flex items-center">
              <div className="flex-shrink-0">
                <div className="w-12 h-12 bg-primary-50 rounded-lg flex items-center justify-center">
                  <stat.icon className="w-6 h-6 text-primary-600" />
                </div>
              </div>
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-500">{stat.name}</p>
                <p className="text-2xl font-semibold text-gray-900">{stat.value}</p>
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Charts section */}
      {!isLoading && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="card">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">User Growth</h3>
            <div className="h-64">
              {userGrowthData.length > 0 ? (
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={userGrowthData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                    <XAxis dataKey="date" tick={{ fontSize: 12 }} interval={Math.max(0, Math.floor(userGrowthData.length / 8) - 1)} />
                    <YAxis tick={{ fontSize: 12 }} allowDecimals={false} />
                    <Tooltip />
                    <Bar dataKey="users" fill="#2563eb" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              ) : (
                <div className="h-full flex items-center justify-center text-gray-400">
                  No user growth data available
                </div>
              )}
            </div>
          </div>

          <div className="card">
            <h3 className="text-lg font-semibold text-gray-900 mb-4">AI Response Time (ms)</h3>
            <div className="h-64">
              {aiPerformanceData.length > 0 ? (
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={aiPerformanceData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                    <XAxis dataKey="date" tick={{ fontSize: 12 }} interval={Math.max(0, Math.floor(aiPerformanceData.length / 8) - 1)} />
                    <YAxis tick={{ fontSize: 12 }} />
                    <Tooltip />
                    <Line
                      type="monotone"
                      dataKey="responseTime"
                      stroke="#2563eb"
                      strokeWidth={2}
                      dot={false}
                    />
                  </LineChart>
                </ResponsiveContainer>
              ) : (
                <div className="h-full flex items-center justify-center text-gray-400">
                  No AI response data available
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* AI Interactions per Day chart */}
      {!isLoading && (
        <div className="card">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">
            AI Interactions per Day
          </h3>
          <div className="h-64">
            {aiPerformanceData.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={aiPerformanceData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                  <XAxis dataKey="date" tick={{ fontSize: 11 }} interval={Math.max(0, Math.floor(aiPerformanceData.length / 8) - 1)} />
                  <YAxis tick={{ fontSize: 12 }} allowDecimals={false} />
                  <Tooltip />
                  <Bar dataKey="count" fill="#10b981" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full flex items-center justify-center text-gray-400">
                No interaction data for this period
              </div>
            )}
          </div>
        </div>
      )}

      {/* Bottom section: Stats + Recent activity */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Quick stats */}
        <div className="card">
          <h3 className="text-lg font-semibold text-gray-900 mb-4">Quick Stats</h3>
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <span className="text-sm text-gray-500">Pending</span>
              <span className="font-semibold text-yellow-600">{dashboardStats?.pendingRegistrations ?? 0}</span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-sm text-gray-500">Total Rules</span>
              <span className="font-semibold text-gray-900">{dashboardStats?.totalRules ?? 0}</span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-sm text-gray-500">Active Rules</span>
              <span className="font-semibold text-primary-600">{dashboardStats?.activeRules ?? 0}</span>
            </div>
            <hr />
            <div className="flex items-center justify-between">
              <span className="text-sm text-gray-500">Avg AI Response</span>
              <span className="font-semibold text-gray-900">{dashboardStats?.aiResponseAvg ? `${dashboardStats.aiResponseAvg.toFixed(0)}ms` : '—'}</span>
            </div>
          </div>
        </div>

        {/* Recent activity */}
        <div className="card lg:col-span-2">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-lg font-semibold text-gray-900">Recent Activity</h3>
            <Link to="/audit-logs" className="text-sm text-primary-600 hover:text-primary-700 font-medium">
              View all
            </Link>
          </div>
          <div className="space-y-3">
            {auditLoading && (
              <div className="flex items-center justify-center py-6">
                <Loader2 className="w-5 h-5 animate-spin text-gray-400" />
              </div>
            )}
            {!auditLoading && recentActivity.length === 0 && (
              <p className="text-sm text-gray-400 text-center py-6">No recent activity</p>
            )}
            {!auditLoading && recentActivity.map((log) => {
              const { icon: Icon, color } = getActivityIcon(log.action);
              return (
                <div
                  key={log.id}
                  className="flex items-center gap-4 p-3 rounded-lg hover:bg-gray-50 transition-colors"
                >
                  <div className="w-10 h-10 bg-gray-100 rounded-full flex items-center justify-center">
                    <Icon className={`w-5 h-5 ${color}`} />
                  </div>
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium text-gray-900">
                      {getActivityDescription(log)}
                    </p>
                    <p className="text-xs text-gray-500">{log.actorEmail}</p>
                  </div>
                  <span className="text-xs text-gray-400 whitespace-nowrap">
                    {formatTimeAgo(log.timestamp)}
                  </span>
                </div>
              );
            })}
          </div>
        </div>
      </div>
    </div>
  );
}
