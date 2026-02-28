import { apiClient } from './api-client';

export interface ServiceDefinition {
  id: string;
  name: string;
  port: number;
  healthPath: string;
  swaggerUrl: string;
  description: string;
  usedByPages: string[];
  usedByMobileApp: string[];
}

export interface ServiceEndpoint {
  method: 'GET' | 'POST' | 'PUT' | 'DELETE' | 'PATCH';
  path: string;
  description: string;
}

export interface ServiceEndpointsResponse {
  endpoints: ServiceEndpoint[];
  total: number;
  error?: string;
}

export interface ServiceCheckResult {
  status: 'healthy' | 'unhealthy' | 'unreachable';
  httpStatus?: number;
  latencyMs: number;
}

export const endpointsService = {
  async getServices(): Promise<ServiceDefinition[]> {
    const res = await apiClient.get<{ services: ServiceDefinition[] }>('/admin/system/services');
    return res.services;
  },

  async getServiceEndpoints(serviceId: string): Promise<ServiceEndpointsResponse> {
    return apiClient.get(`/admin/system/services/${serviceId}/endpoints`);
  },

  async checkAllServices(): Promise<Record<string, ServiceCheckResult>> {
    const res = await apiClient.get<{ results: Record<string, ServiceCheckResult> }>('/admin/system/services/health-check');
    return res.results;
  },
};
