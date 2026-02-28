// ── Health Summary (from GET /health/{user_id}/summary) ─────────────────

export interface HealthSummary {
  userId: string;
  date: string;
  period: string;
  steps: { total: number; goal: number; goalPercentage: number };
  calories: { active: number; total: number; goal: number };
  sleep: { durationMinutes: number; qualityScore: number };
  heartRate: { resting: number; average: number; max: number };
  activeMinutes: { total: number; goal: number };
  weight: { value: number; unit: string } | null;
}

// ── Trend Analysis (from GET /health/{user_id}/trends) ──────────────────

export interface TrendDataPoint {
  date: string;
  value: number;
  source?: string;
}

export interface TrendStatistics {
  average: number;
  minVal: number;
  maxVal: number;
  trend: string; // "increasing" | "decreasing" | "stable"
  trendPercentage: number;
}

export interface TrendResponse {
  metricType: string;
  period: string;
  aggregation: string;
  dataPoints: TrendDataPoint[];
  statistics: TrendStatistics;
}

// ── Data Overview (from GET /device/overview) ───────────────────────────

export interface TableStats {
  tableName: string;
  rowCount: number;
  earliestDate?: string;
  latestDate?: string;
}

export interface DataOverview {
  totalUsers: number;
  tables: TableStats[];
}

// ── User Data Summary (from GET /device/overview/users/{user_id}) ───────

export interface UserDataSummary {
  userId: string;
  dailyActivityCount: number;
  hourlyActivityCount: number;
  minuteActivityCount: number;
  sleepDailyCount: number;
  sleepMinuteCount: number;
  heartrateCount: number;
  weightLogCount: number;
}

// ── Heartrate Daily Aggregation ──────────────────────────────

export interface HeartrateDailyAvg {
  day: string;
  avgBpm: number;
  minBpm: number;
  maxBpm: number;
  readingCount: number;
}

// ── Paginated Responses ─────────────────────────────────────────────────

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  limit: number;
  pages: number;
}

// ── Fact Table Records ──────────────────────────────────────────────────

export interface DailyActivity {
  id: number;
  userId: string;
  activityDate: string;
  totalSteps: number;
  totalDistance: number;
  trackerDistance: number;
  loggedActivitiesDistance: number;
  veryActiveDistance: number;
  moderatelyActiveDistance: number;
  lightActiveDistance: number;
  sedentaryActiveDistance: number;
  veryActiveMinutes: number;
  fairlyActiveMinutes: number;
  lightlyActiveMinutes: number;
  sedentaryMinutes: number;
  calories: number;
  createdAt: string;
}

export interface SleepDaily {
  id: number;
  userId: string;
  sleepDay: string;
  totalSleepRecords: number;
  totalMinutesAsleep: number;
  totalTimeInBed: number;
  createdAt: string;
}

export interface HeartrateRecord {
  id: number;
  userId: string;
  recordedAt: string;
  bpm: number;
  createdAt: string;
}

export interface WeightLogRecord {
  id: number;
  userId: string;
  recordedAt: string;
  weightKg: number;
  weightLbs: number;
  fatPct: number | null;
  bmi: number;
  isManualReport: boolean;
  logId: number;
  createdAt: string;
}

// ── Query Param Types ───────────────────────────────────────────────────

export type HealthDataPeriod = '7d' | '30d' | '90d';
export type HealthMetricType = 'steps' | 'heart_rate' | 'sleep' | 'calories' | 'weight' | 'active_minutes';

export interface PaginationParams {
  startDate?: string;
  endDate?: string;
  page?: number;
  limit?: number;
}
