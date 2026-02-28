export interface DashboardStats {
  totalUsers: number;
  activeUsers: number;
  pendingRegistrations: number;
  totalRules: number;
  activeRules: number;
  totalInteractions: number;
  aiResponseAvg: number;
  timestamp: string;
}

export interface UserGrowthPoint {
  date: string;
  newUsers: number;
}

export interface AIResponseTimePoint {
  date: string;
  avgResponseMs: number;
  count: number;
}

export interface TimeSeriesResponse {
  period: string;
  startDate: string;
  endDate: string;
  userGrowth: UserGrowthPoint[];
  aiResponseTime: AIResponseTimePoint[];
}

export interface AnalyticsQueryParams {
  dateRange: '7d' | '30d' | '90d';
}

export interface SystemHealthComponent {
  name: string;
  status: 'healthy' | 'unhealthy' | 'degraded';
  latencyMs?: number;
  message: string;
}

export interface SystemHealthResponse {
  status: 'healthy' | 'degraded' | 'unhealthy';
  timestamp: string;
  components: SystemHealthComponent[];
  resources: {
    cpuUsagePercent: number;
    memoryUsagePercent: number;
    diskUsagePercent: number;
  };
}

export interface TimeSeriesData {
  date: string;
  value: number;
}
