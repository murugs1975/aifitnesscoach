import { useState } from 'react';
import {
  Globe,
  Play,
  Loader2,
  CheckCircle,
  XCircle,
  ExternalLink,
  Server,
  Clock,
  AlertTriangle,
} from 'lucide-react';
import { clearFailedEndpoints } from '@/services/api-status';
import { useServices, useHealthCheck } from '@/hooks/useEndpoints';
import type { ServiceDefinition, ServiceCheckResult } from '@/services/endpoints-service';

export default function ApiEndpointsPage() {
  const { data: services, isLoading: servicesLoading, error: servicesError } = useServices();
  const healthCheck = useHealthCheck();
  const [lastChecked, setLastChecked] = useState<Date | null>(null);

  const results = healthCheck.data || {};
  const checking = healthCheck.isPending;

  const checkAllServices = () => {
    healthCheck.mutate(undefined, {
      onSuccess: (data) => {
        setLastChecked(new Date());
        const healthyServices = Object.values(data).filter(
          (r: ServiceCheckResult) => r.status === 'healthy'
        ).length;
        if (healthyServices >= Math.floor((services?.length || 0) / 2)) {
          clearFailedEndpoints();
        }
      },
    });
  };

  const hasResults = Object.keys(results).length > 0;
  const healthyCount = Object.values(results).filter(
    (r: ServiceCheckResult) => r.status === 'healthy'
  ).length;
  const unreachableCount = Object.values(results).filter(
    (r: ServiceCheckResult) => r.status !== 'healthy'
  ).length;

  const getStatusBadge = (serviceId: string) => {
    const result = results[serviceId];
    if (!result) {
      return (
        <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-gray-100 text-gray-600">
          Not checked
        </span>
      );
    }
    if (result.status === 'healthy') {
      return (
        <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-800">
          <CheckCircle className="w-3 h-3" />
          Healthy
        </span>
      );
    }
    return (
      <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-medium bg-red-100 text-red-800">
        <XCircle className="w-3 h-3" />
        Unreachable
      </span>
    );
  };

  if (servicesLoading) {
    return (
      <div className="flex items-center justify-center py-12">
        <Loader2 className="w-8 h-8 animate-spin text-primary-600" />
      </div>
    );
  }

  if (servicesError || !services) {
    return (
      <div className="card bg-red-50 border-red-200 flex items-center gap-3">
        <AlertTriangle className="w-5 h-5 text-red-600" />
        <p className="text-red-700">
          Failed to load services. Make sure the admin-service is running on port 8007.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Page header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">API Endpoints</h1>
          <p className="mt-1 text-sm text-gray-500">
            Service connectivity and API documentation
          </p>
        </div>
        <div className="flex items-center gap-3">
          {lastChecked && (
            <span className="text-xs text-gray-400">
              Last checked: {lastChecked.toLocaleTimeString()}
            </span>
          )}
          <button
            onClick={checkAllServices}
            disabled={checking}
            className="btn-primary"
          >
            {checking ? (
              <>
                <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                Checking...
              </>
            ) : (
              <>
                <Play className="w-4 h-4 mr-2" />
                Check All Services
              </>
            )}
          </button>
        </div>
      </div>

      {/* Summary cards */}
      {hasResults && (
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div className="card">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 bg-blue-50 rounded-lg flex items-center justify-center">
                <Server className="w-5 h-5 text-blue-600" />
              </div>
              <div>
                <p className="text-sm font-medium text-gray-500">Total Services</p>
                <p className="text-2xl font-semibold text-gray-900">{services.length}</p>
              </div>
            </div>
          </div>
          <div className="card">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 bg-green-50 rounded-lg flex items-center justify-center">
                <CheckCircle className="w-5 h-5 text-green-600" />
              </div>
              <div>
                <p className="text-sm font-medium text-gray-500">Healthy</p>
                <p className="text-2xl font-semibold text-green-600">{healthyCount}</p>
              </div>
            </div>
          </div>
          <div className="card">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 bg-red-50 rounded-lg flex items-center justify-center">
                <XCircle className="w-5 h-5 text-red-600" />
              </div>
              <div>
                <p className="text-sm font-medium text-gray-500">Unreachable</p>
                <p className="text-2xl font-semibold text-red-600">{unreachableCount}</p>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Service cards */}
      <div className="grid grid-cols-1 lg:grid-cols-2 xl:grid-cols-3 gap-4">
        {services.map((service: ServiceDefinition) => {
          const result = results[service.id];

          return (
            <div key={service.id} className="card flex flex-col">
              {/* Card header */}
              <div className="flex items-start justify-between mb-3">
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2">
                    <h3 className="font-semibold text-gray-900 truncate">{service.name}</h3>
                    {getStatusBadge(service.id)}
                  </div>
                  <p className="text-sm text-gray-500 mt-1">{service.description}</p>
                </div>
              </div>

              {/* Port + latency */}
              <div className="flex items-center gap-4 mb-3 text-sm">
                <span className="inline-flex items-center gap-1 text-gray-500">
                  <Globe className="w-3.5 h-3.5" />
                  Port {service.port}
                </span>
                {result && result.status === 'healthy' && (
                  <span className="inline-flex items-center gap-1 text-gray-500">
                    <Clock className="w-3.5 h-3.5" />
                    {result.latencyMs}ms
                  </span>
                )}
              </div>

              {/* Used by pages */}
              {service.usedByPages.length > 0 && (
                <div className="mb-3">
                  <p className="text-xs text-gray-400 mb-1.5">Used by (Web App)</p>
                  <div className="flex flex-wrap gap-1.5">
                    {service.usedByPages.map((page: string) => (
                      <span
                        key={page}
                        className="inline-flex items-center px-2 py-0.5 rounded-md text-xs font-medium bg-primary-50 text-primary-700"
                      >
                        {page}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              {/* Used by mobile app */}
              {service.usedByMobileApp.length > 0 && (
                <div className="mb-3">
                  <p className="text-xs text-gray-400 mb-1.5">Used by (Mobile App)</p>
                  <div className="flex flex-wrap gap-1.5">
                    {service.usedByMobileApp.map((screen: string) => (
                      <span
                        key={screen}
                        className="inline-flex items-center px-2 py-0.5 rounded-md text-xs font-medium bg-teal-50 text-teal-700"
                      >
                        {screen}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              {/* Swagger docs link */}
              <div className="mt-auto pt-3 border-t border-gray-100">
                <a
                  href={service.swaggerUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-2 text-sm font-medium text-primary-600 hover:text-primary-700 transition-colors"
                >
                  <ExternalLink className="w-4 h-4" />
                  View Swagger Documentation
                </a>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
