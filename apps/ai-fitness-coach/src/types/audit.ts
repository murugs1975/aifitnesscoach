export type AuditSeverity = 'info' | 'warning' | 'error';
export type AuditCategory = 'authorization' | 'configuration' | 'data_management' | 'system' | 'admin';

export interface AuditLog {
  id: string;
  timestamp: string;
  actorId: string;
  actorEmail: string;
  action: string;
  resourceType: string;
  resourceId: string;
  category: AuditCategory;
  severity: AuditSeverity;
  status: string;
  details?: Record<string, unknown>;
  ipAddress?: string;
  userAgent?: string;
  errorMessage?: string;
}

export interface AuditLogQueryParams {
  eventType?: string;
  category?: AuditCategory;
  severity?: AuditSeverity;
  actorId?: string;
  resourceType?: string;
  resourceId?: string;
  startDate?: string;
  endDate?: string;
  page?: number;
  limit?: number;
}
