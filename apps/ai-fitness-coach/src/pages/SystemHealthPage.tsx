import { useState } from 'react';
import {
  Activity,
  Server,
  Database,
  Shield,
  AlertTriangle,
  CheckCircle,
  RefreshCw,
  Loader2,
  XCircle,
  Users,
  HeartPulse,
  Dumbbell,
  MessageSquare,
  Mic,
  Brain,
  Settings,
  BookOpen,
  Scale,
} from 'lucide-react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Cell,
} from 'recharts';
import { useSystemHealth } from '@hooks/useAnalytics';

const componentIcons: Record<string, React.ElementType> = {
  postgresql: Database,
  firebase_auth: Shield,
  'user-service': Users,
  'health-service': HeartPulse,
  'coaching-service': Dumbbell,
  'chat-service': MessageSquare,
  'voice-service': Mic,
  'ml-prediction-service': Brain,
  'admin-service': Settings,
  'knowledge-service': BookOpen,
  'rules-service': Scale,
  default: Server,
};

export default function SystemHealthPage() {
  const [autoRefresh, setAutoRefresh] = useState(true);
  const { data: health, isLoading, error, refetch } = useSystemHealth(autoRefresh);

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'healthy':
        return 'text-green-600 bg-green-100';
      case 'degraded':
        return 'text-yellow-600 bg-yellow-100';
      case 'unhealthy':
        return 'text-red-600 bg-red-100';
      default:
        return 'text-gray-600 bg-gray-100';
    }
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'healthy':
        return <CheckCircle className="w-5 h-5 text-green-600" />;
      case 'degraded':
        return <AlertTriangle className="w-5 h-5 text-yellow-600" />;
      case 'unhealthy':
        return <XCircle className="w-5 h-5 text-red-600" />;
      default:
        return null;
    }
  };

  const overallStatus = health?.status ?? 'unknown';
  const overallGradient =
    overallStatus === 'healthy'
      ? 'from-green-50 to-green-100 border-green-200'
      : overallStatus === 'degraded'
      ? 'from-yellow-50 to-yellow-100 border-yellow-200'
      : 'from-red-50 to-red-100 border-red-200';

  const overallIconBg =
    overallStatus === 'healthy'
      ? 'bg-green-500'
      : overallStatus === 'degraded'
      ? 'bg-yellow-500'
      : 'bg-red-500';

  const overallTextColor =
    overallStatus === 'healthy'
      ? 'text-green-800'
      : overallStatus === 'degraded'
      ? 'text-yellow-800'
      : 'text-red-800';

  const overallSubColor =
    overallStatus === 'healthy'
      ? 'text-green-600'
      : overallStatus === 'degraded'
      ? 'text-yellow-600'
      : 'text-red-600';

  // Resource usage chart data
  const resourceData = health?.resources
    ? [
        { name: 'CPU', value: health.resources.cpuUsagePercent },
        { name: 'Memory', value: health.resources.memoryUsagePercent },
        { name: 'Disk', value: health.resources.diskUsagePercent },
      ]
    : [];

  const getResourceBarColor = (value: number) => {
    if (value > 80) return '#ef4444';
    if (value > 60) return '#f59e0b';
    return '#10b981';
  };

  return (
    <div className="space-y-6">
      {/* Page header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">System Health</h1>
          <p className="mt-1 text-sm text-gray-500">
            Monitor platform status and performance
          </p>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={() => refetch()}
            className="btn-secondary"
          >
            <RefreshCw className="w-4 h-4 mr-2" />
            Refresh
          </button>
          <button
            onClick={() => setAutoRefresh(!autoRefresh)}
            className={`btn-secondary ${autoRefresh ? 'text-green-600' : ''}`}
          >
            {autoRefresh ? 'Auto-refresh ON' : 'Auto-refresh OFF'}
          </button>
        </div>
      </div>

      {/* Error state */}
      {error && (
        <div className="card bg-red-50 border-red-200 flex items-center gap-3">
          <AlertTriangle className="w-5 h-5 text-red-600" />
          <p className="text-red-700">
            Failed to load system health. Make sure the admin-service is running on port 8007.
          </p>
        </div>
      )}

      {/* Loading state */}
      {isLoading && (
        <div className="flex items-center justify-center py-12">
          <Loader2 className="w-8 h-8 animate-spin text-primary-600" />
        </div>
      )}

      {health && (
        <>
          {/* Overall status */}
          <div className={`card bg-gradient-to-r ${overallGradient}`}>
            <div className="flex items-center gap-4">
              <div className={`w-16 h-16 ${overallIconBg} rounded-full flex items-center justify-center`}>
                <Activity className="w-8 h-8 text-white" />
              </div>
              <div>
                <h2 className={`text-xl font-semibold ${overallTextColor}`}>
                  {overallStatus === 'healthy'
                    ? 'System Operational'
                    : overallStatus === 'degraded'
                    ? 'System Degraded'
                    : 'System Unhealthy'}
                </h2>
                <p className={overallSubColor}>
                  {overallStatus === 'healthy'
                    ? 'All components are running normally'
                    : 'Some components need attention'}
                </p>
              </div>
              <div className="ml-auto text-right">
                <p className={`text-sm ${overallSubColor}`}>Last checked</p>
                <p className={`font-medium ${overallTextColor}`}>
                  {new Date(health.timestamp).toLocaleTimeString()}
                </p>
              </div>
            </div>
          </div>

          {/* Components grid */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {health.components.map((component) => {
              const IconComp = componentIcons[component.name] ?? Server;
              return (
                <div key={component.name} className="card">
                  <div className="flex items-start justify-between">
                    <div className="flex items-center gap-3">
                      <div className="w-10 h-10 bg-gray-100 rounded-lg flex items-center justify-center">
                        <IconComp className="w-5 h-5 text-gray-600" />
                      </div>
                      <div>
                        <h3 className="font-medium text-gray-900 capitalize">
                          {component.name.replace(/_/g, ' ')}
                        </h3>
                        <span
                          className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium ${getStatusColor(
                            component.status
                          )}`}
                        >
                          {component.status}
                        </span>
                      </div>
                    </div>
                    {getStatusIcon(component.status)}
                  </div>
                  <div className="mt-4 grid grid-cols-2 gap-4">
                    <div>
                      <p className="text-xs text-gray-500">Message</p>
                      <p className="font-medium text-gray-900 text-sm">{component.message}</p>
                    </div>
                    {component.latencyMs !== undefined && (
                      <div>
                        <p className="text-xs text-gray-500">Latency</p>
                        <p className="font-medium text-gray-900">{component.latencyMs}ms</p>
                      </div>
                    )}
                  </div>
                </div>
              );
            })}
          </div>

          {/* Resource usage chart */}
          {resourceData.length > 0 && resourceData.some((d) => d.value > 0) && (
            <div className="card">
              <h3 className="text-lg font-semibold text-gray-900 mb-4">
                Resource Usage (%)
              </h3>
              <div className="h-48">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={resourceData} layout="vertical">
                    <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                    <XAxis type="number" domain={[0, 100]} tick={{ fontSize: 12 }} />
                    <YAxis type="category" dataKey="name" tick={{ fontSize: 12 }} width={70} />
                    <Tooltip formatter={(value: number) => [`${value}%`, 'Usage']} />
                    <Bar dataKey="value" radius={[0, 4, 4, 0]}>
                      {resourceData.map((entry, index) => (
                        <Cell key={index} fill={getResourceBarColor(entry.value)} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}
