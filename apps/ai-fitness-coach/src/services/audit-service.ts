import type { AuditLog, AuditLogQueryParams } from '@/types/audit';
import type { PaginatedResponse } from '@/types/api';
import { apiClient } from './api-client';

/** Map a single backend audit log (snake_case) to the frontend AuditLog type (camelCase). */
function mapAuditLog(raw: Record<string, any>): AuditLog {
  return {
    id: raw.id,
    timestamp: raw.timestamp,
    actorId: raw.actor_id ?? raw.actorId ?? '',
    actorEmail: raw.actor_email ?? raw.actorEmail ?? '',
    action: raw.action ?? '',
    resourceType: raw.resource_type ?? raw.resourceType ?? '',
    resourceId: raw.resource_id ?? raw.resourceId ?? '',
    category: raw.category ?? 'admin',
    severity: raw.severity ?? 'info',
    status: raw.status ?? 'success',
    details: raw.details,
    ipAddress: raw.ip_address ?? raw.ipAddress,
    userAgent: raw.user_agent ?? raw.userAgent,
    errorMessage: raw.error_message ?? raw.errorMessage,
  };
}

export const auditService = {
  async getLogs(params?: AuditLogQueryParams): Promise<PaginatedResponse<AuditLog>> {
    const raw: any = await apiClient.get('/admin/audit-logs', {
      params: {
        category: params?.category,
        severity: params?.severity,
        actor_id: params?.actorId,
        action: params?.eventType,
        resource_type: params?.resourceType,
        start_date: params?.startDate,
        end_date: params?.endDate,
        page: params?.page,
        limit: params?.limit,
      },
    });

    return {
      data: (raw.data ?? []).map(mapAuditLog),
      total: raw.total ?? 0,
      page: raw.page ?? 1,
      limit: raw.limit ?? 50,
      totalPages: raw.totalPages ?? 1,
    };
  },

  async getLog(id: string): Promise<AuditLog> {
    const raw: any = await apiClient.get(`/admin/audit-logs/${id}`);
    return mapAuditLog(raw);
  },

  async exportLogs(params?: AuditLogQueryParams): Promise<Blob> {
    return apiClient.get('/admin/audit-logs/export', {
      params: {
        category: params?.category,
        severity: params?.severity,
        actor_id: params?.actorId,
        action: params?.eventType,
        resource_type: params?.resourceType,
        start_date: params?.startDate,
        end_date: params?.endDate,
        page: params?.page,
        limit: params?.limit,
      },
      responseType: 'blob',
    });
  },
};
