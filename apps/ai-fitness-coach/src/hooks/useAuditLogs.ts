import { useQuery } from '@tanstack/react-query';
import { auditService } from '@/services/audit-service';
import type { AuditLogQueryParams } from '@/types/audit';

export function useAuditLogs(params?: AuditLogQueryParams) {
  return useQuery({
    queryKey: ['audit-logs', params],
    queryFn: () => auditService.getLogs(params),
    staleTime: 60 * 1000,
  });
}

export function useAuditLog(id: string) {
  return useQuery({
    queryKey: ['audit-logs', id],
    queryFn: () => auditService.getLog(id),
    enabled: !!id,
  });
}
