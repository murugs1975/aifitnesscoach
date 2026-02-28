import { useQuery, useMutation } from '@tanstack/react-query';
import { endpointsService } from '@/services/endpoints-service';

export function useServices() {
  return useQuery({
    queryKey: ['services'],
    queryFn: () => endpointsService.getServices(),
    staleTime: 10 * 60 * 1000,
  });
}

export function useServiceEndpoints(serviceId: string | null) {
  return useQuery({
    queryKey: ['service-endpoints', serviceId],
    queryFn: () => endpointsService.getServiceEndpoints(serviceId!),
    enabled: !!serviceId,
    staleTime: 5 * 60 * 1000,
  });
}

export function useHealthCheck() {
  return useMutation({
    mutationFn: () => endpointsService.checkAllServices(),
  });
}
