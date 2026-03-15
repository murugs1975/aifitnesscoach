import { useState, useMemo } from 'react';
import {
  Footprints,
  Flame,
  Moon,
  HeartPulse,
  Weight,
  TrendingUp,
  TrendingDown,
  Minus,
  Loader2,
  Activity,
  Database,
} from 'lucide-react';
import {
  LineChart,
  Line,
  AreaChart,
  Area,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from 'recharts';
import { useAuth } from '@/components/AuthProvider';
import {
  useDailyActivity,
  useSleepDaily,
  useWeightLog,
  useHeartrateDailyAvg,
  useUserDataSummary,
} from '@/hooks/useHealthData';
import { useUserSyncDevices } from '@/hooks/useSync';
type Period = '7d' | '30d' | '90d';

const PERIODS: { id: Period; label: string; days: number }[] = [
  { id: '7d', label: '7 Days', days: 7 },
  { id: '30d', label: '30 Days', days: 30 },
  { id: '90d', label: '90 Days', days: 90 },
];

const TABS = ['Activity', 'Sleep', 'Vitals'] as const;
type Tab = (typeof TABS)[number];

// ── Helpers ─────────────────────────────────────────────────────────────

function formatNumber(n: number): string {
  if (n >= 10_000) return `${(n / 1000).toFixed(1)}k`;
  return n.toLocaleString();
}

function formatMinutesToHours(mins: number): string {
  const h = Math.floor(mins / 60);
  const m = Math.round(mins % 60);
  return `${h}h ${m}m`;
}

function computeTrend(values: number[]): { trend: string; pct: number } {
  if (values.length < 4) return { trend: 'stable', pct: 0 };
  const mid = Math.floor(values.length / 2);
  const firstHalf = values.slice(0, mid);
  const secondHalf = values.slice(mid);
  const avgFirst = firstHalf.reduce((a, b) => a + b, 0) / firstHalf.length;
  const avgSecond = secondHalf.reduce((a, b) => a + b, 0) / secondHalf.length;
  if (avgFirst === 0) return { trend: 'stable', pct: 0 };
  const pctChange = ((avgSecond - avgFirst) / avgFirst) * 100;
  if (Math.abs(pctChange) < 2) return { trend: 'stable', pct: 0 };
  return {
    trend: pctChange > 0 ? 'increasing' : 'decreasing',
    pct: Math.abs(pctChange),
  };
}

function TrendArrow({ trend, pct }: { trend: string; pct: number }) {
  if (trend === 'increasing')
    return (
      <span className="flex items-center gap-0.5 text-green-600 text-xs font-medium">
        <TrendingUp className="w-3.5 h-3.5" /> {pct.toFixed(1)}%
      </span>
    );
  if (trend === 'decreasing')
    return (
      <span className="flex items-center gap-0.5 text-red-600 text-xs font-medium">
        <TrendingDown className="w-3.5 h-3.5" /> {pct.toFixed(1)}%
      </span>
    );
  return (
    <span className="flex items-center gap-0.5 text-gray-500 text-xs font-medium">
      <Minus className="w-3.5 h-3.5" /> stable
    </span>
  );
}

function chartDateLabel(dateStr: string) {
  const d = new Date(dateStr + (dateStr.length === 10 ? 'T00:00:00' : ''));
  return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
}

/** Keep only items whose date falls within the last `days` calendar days, return ascending. */
function filterByPeriod<T>(items: T[], getDate: (item: T) => string, days: number): T[] {
  const cutoff = new Date();
  cutoff.setDate(cutoff.getDate() - days);
  // items arrive date-descending from server; filter then reverse to ascending for charts
  return items
    .filter(item => new Date(getDate(item).substring(0, 10) + 'T00:00:00') >= cutoff)
    .reverse();
}

// ── User Selector ───────────────────────────────────────────────────────

// ── Chart Wrapper ───────────────────────────────────────────────────────

function ChartCard({
  title,
  stats,
  children,
}: {
  title: string;
  stats?: { label: string; value: string }[];
  children: React.ReactNode;
}) {
  return (
    <div className="bg-white rounded-xl border border-gray-200 p-4">
      <div className="flex items-center justify-between mb-3">
        <h4 className="text-sm font-semibold text-gray-700">{title}</h4>
        {stats && (
          <div className="flex items-center gap-3 text-xs text-gray-500">
            {stats.map((s) => (
              <span key={s.label}>
                {s.label}: {s.value}
              </span>
            ))}
          </div>
        )}
      </div>
      {children}
    </div>
  );
}

function EmptyChart({ message }: { message: string }) {
  return (
    <div className="flex items-center justify-center h-48 text-gray-400 text-sm">{message}</div>
  );
}

// ── Main Page ───────────────────────────────────────────────────────────

export default function HealthDataPage() {
  const { user } = useAuth();
  const selectedUserId = user?.uid ?? null;
  const [period, setPeriod] = useState<Period>('30d');
  const [tab, setTab] = useState<Tab>('Activity');

  const periodDays = PERIODS.find((p) => p.id === period)!.days;

  // Fetch fact table data (limit=100 to get all records for most users)
  const { data: activityData, isLoading: activityLoading } = useDailyActivity(selectedUserId, { limit: 100 });
  const { data: sleepData, isLoading: sleepLoading } = useSleepDaily(selectedUserId, { limit: 100 });
  const { data: weightData, isLoading: weightLoading } = useWeightLog(selectedUserId, { limit: 100 });
  const { data: hrDailyData, isLoading: hrLoading } = useHeartrateDailyAvg(selectedUserId);
  const { data: dataSummary } = useUserDataSummary(selectedUserId);
  const { data: devices } = useUserSyncDevices(selectedUserId ?? undefined);

  const isLoading = activityLoading || sleepLoading || weightLoading || hrLoading;
  const hasData = !!(activityData?.items?.length || sleepData?.items?.length || weightData?.items?.length || hrDailyData?.length);

  // ── Last sync timestamp from connected device ────────────────────
  const lastSyncAt = useMemo(
    () =>
      devices
        ?.filter((d) => d.lastSyncAt)
        .map((d) => d.lastSyncAt!)
        .sort()
        .reverse()[0] ?? null,
    [devices],
  );

  // ── Most recent record per metric (cards show latest, not period avg) ─
  const latestActivity = activityData?.items[0] ?? null;
  const latestSleep    = sleepData?.items[0] ?? null;
  const latestHr       = hrDailyData?.[0] ?? null;
  const latestWeight   = weightData?.items[0] ?? null;

  // ── Filter data for selected period (calendar-date-based, not count-based) ─
  const activities = useMemo(
    () => filterByPeriod(activityData?.items ?? [], (a) => a.activityDate, periodDays),
    [activityData, periodDays],
  );

  const sleeps = useMemo(
    () => filterByPeriod(sleepData?.items ?? [], (s) => s.sleepDay, periodDays),
    [sleepData, periodDays],
  );

  const weights = useMemo(
    () => filterByPeriod(weightData?.items ?? [], (w) => w.recordedAt, periodDays),
    [weightData, periodDays],
  );

  const hrDaily = useMemo(
    () => filterByPeriod(hrDailyData ?? [], (h) => h.day, periodDays),
    [hrDailyData, periodDays],
  );

  // ── Summary Cards ───────────────────────────────────────────────────

  const cards = useMemo(() => {
    if (!hasData) return [];

    // Cards show the most recent day's value, not a period average
    const latestSteps    = latestActivity?.totalSteps ?? 0;
    const latestCals     = latestActivity?.calories ?? 0;
    const latestSleepMin = latestSleep?.totalMinutesAsleep ?? 0;
    const latestBpm      = latestHr?.avgBpm ?? 0;

    // Trend arrow still reflects direction of change over the selected period
    const stepsTrend  = computeTrend(activities.map((a) => a.totalSteps));
    const calTrend    = computeTrend(activities.map((a) => a.calories));
    const sleepTrend  = computeTrend(sleeps.map((s) => s.totalMinutesAsleep));
    const hrTrend     = computeTrend(hrDaily.map((h) => h.avgBpm));
    const weightTrend = computeTrend(weights.map((w) => w.weightKg));

    return [
      {
        label: 'Steps',
        value: latestSteps ? formatNumber(latestSteps) : '--',
        sub: 'today',
        icon: Footprints,
        color: 'text-blue-600 bg-blue-50',
        trend: stepsTrend,
      },
      {
        label: 'Calories',
        value: latestCals ? formatNumber(latestCals) : '--',
        sub: 'kcal today',
        icon: Flame,
        color: 'text-orange-600 bg-orange-50',
        trend: calTrend,
      },
      {
        label: 'Sleep',
        value: latestSleepMin ? formatMinutesToHours(latestSleepMin) : '--',
        sub: 'last night',
        icon: Moon,
        color: 'text-indigo-600 bg-indigo-50',
        trend: sleepTrend,
      },
      {
        label: 'Heart Rate',
        value: latestBpm ? `${latestBpm} bpm` : '--',
        sub: 'resting',
        icon: HeartPulse,
        color: 'text-red-600 bg-red-50',
        trend: hrTrend,
      },
      {
        label: 'Weight',
        value: latestWeight ? `${latestWeight.weightKg.toFixed(1)} kg` : '--',
        sub: latestWeight?.bmi ? `BMI ${latestWeight.bmi.toFixed(1)}` : '',
        icon: Weight,
        color: 'text-emerald-600 bg-emerald-50',
        trend: weightTrend,
      },
    ];
  }, [hasData, latestActivity, latestSleep, latestHr, latestWeight,
      activities, sleeps, hrDaily, weights]);

  // ── Chart Data ────────────────────────────────────────────────────

  const stepsChartData = useMemo(
    () => activities.map((a) => ({ date: chartDateLabel(a.activityDate), steps: a.totalSteps })),
    [activities],
  );

  const caloriesChartData = useMemo(
    () => activities.map((a) => ({ date: chartDateLabel(a.activityDate), calories: a.calories })),
    [activities],
  );

  const activeMinutesChartData = useMemo(
    () =>
      activities.map((a) => ({
        date: chartDateLabel(a.activityDate),
        veryActive: a.veryActiveMinutes,
        fairlyActive: a.fairlyActiveMinutes,
        lightlyActive: a.lightlyActiveMinutes,
      })),
    [activities],
  );

  const sleepChartData = useMemo(
    () =>
      sleeps.map((s) => ({
        date: chartDateLabel(s.sleepDay),
        asleep: Math.round(s.totalMinutesAsleep / 60 * 10) / 10,
        inBed: Math.round(s.totalTimeInBed / 60 * 10) / 10,
      })),
    [sleeps],
  );

  const hrChartData = useMemo(
    () =>
      hrDaily.map((h) => ({
        date: chartDateLabel(h.day),
        avg: h.avgBpm,
        min: h.minBpm,
        max: h.maxBpm,
      })),
    [hrDaily],
  );

  const weightChartData = useMemo(
    () =>
      weights.map((w) => ({
        date: chartDateLabel(w.recordedAt),
        weight: w.weightKg,
        bmi: w.bmi,
      })),
    [weights],
  );

  // ── Data Overview ─────────────────────────────────────────────────

  const dataRows = useMemo(() => {
    if (!dataSummary) return [];
    return [
      { name: 'Daily Activity', count: dataSummary.dailyActivityCount },
      { name: 'Hourly Activity', count: dataSummary.hourlyActivityCount },
      { name: 'Minute Activity', count: dataSummary.minuteActivityCount },
      { name: 'Sleep Daily', count: dataSummary.sleepDailyCount },
      { name: 'Sleep Minute', count: dataSummary.sleepMinuteCount },
      { name: 'Heart Rate', count: dataSummary.heartrateCount },
      { name: 'Weight Log', count: dataSummary.weightLogCount },
    ].filter((row) => row.count > 0);
  }, [dataSummary]);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Health Data Explorer</h1>
          <p className="text-sm text-gray-500 mt-1">
            {lastSyncAt
              ? `Last sync ${new Date(lastSyncAt).toLocaleString('en-US', { month: 'short', day: 'numeric', year: 'numeric', hour: 'numeric', minute: '2-digit' })} — health data, trends, and insights from your wearable device`
              : 'Health data, trends, and insights from your wearable device'
            }
          </p>
        </div>
        <div className="flex items-center gap-1 bg-gray-100 rounded-lg p-1">
          {PERIODS.map((p) => (
            <button
              key={p.id}
              onClick={() => setPeriod(p.id)}
              className={`px-3 py-1.5 text-sm rounded-md font-medium transition-colors ${
                period === p.id
                  ? 'bg-white text-gray-900 shadow-sm'
                  : 'text-gray-500 hover:text-gray-700'
              }`}
            >
              {p.label}
            </button>
          ))}
        </div>
      </div>

      {/* No user placeholder (should not happen when logged in) */}
      {!selectedUserId && (
        <div className="bg-white rounded-xl border border-gray-200 p-12 text-center">
          <Activity className="w-12 h-12 text-gray-300 mx-auto mb-3" />
          <h3 className="text-lg font-medium text-gray-700">Please log in to view your health data</h3>
        </div>
      )}

      {/* Loading state */}
      {selectedUserId && isLoading && (
        <div className="flex items-center justify-center py-12">
          <Loader2 className="w-6 h-6 animate-spin text-primary-600" />
          <span className="ml-2 text-sm text-gray-500">Loading health data...</span>
        </div>
      )}

      {/* Content */}
      {selectedUserId && !isLoading && (
        <>
          {/* No data message */}
          {!hasData && (
            <div className="bg-white rounded-xl border border-gray-200 p-12 text-center">
              <Database className="w-12 h-12 text-gray-300 mx-auto mb-3" />
              <h3 className="text-lg font-medium text-gray-700">No health data found for this user</h3>
              <p className="text-sm text-gray-400 mt-1">
                This user has no device data in the fact tables yet.
              </p>
            </div>
          )}

          {/* Summary Cards */}
          {hasData && (
            <>
              <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-4">
                {cards.map((card) => (
                  <div key={card.label} className="bg-white rounded-xl border border-gray-200 p-4">
                    <div className="flex items-center gap-2 mb-2">
                      <div className={`w-8 h-8 rounded-lg flex items-center justify-center ${card.color}`}>
                        <card.icon className="w-4 h-4" />
                      </div>
                      <span className="text-xs font-medium text-gray-500">{card.label}</span>
                    </div>
                    <div className="text-xl font-bold text-gray-900">{card.value}</div>
                    <div className="flex items-center justify-between mt-1">
                      <span className="text-xs text-gray-400">{card.sub}</span>
                      <TrendArrow trend={card.trend.trend} pct={card.trend.pct} />
                    </div>
                  </div>
                ))}
              </div>

              {/* Tabs */}
              <div className="border-b border-gray-200">
                <nav className="flex gap-6">
                  {TABS.map((t) => (
                    <button
                      key={t}
                      onClick={() => setTab(t)}
                      className={`pb-3 text-sm font-medium border-b-2 transition-colors ${
                        tab === t
                          ? 'border-primary-600 text-primary-600'
                          : 'border-transparent text-gray-500 hover:text-gray-700'
                      }`}
                    >
                      {t}
                    </button>
                  ))}
                </nav>
              </div>

              {/* ── Activity Tab ──────────────────────────────────────── */}
              {tab === 'Activity' && (
                <div className="space-y-4">
                  <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                    {/* Steps Chart */}
                    <ChartCard
                      title="Steps Over Time"
                      stats={
                        stepsChartData.length
                          ? [
                              { label: 'Avg', value: formatNumber(Math.round(activities.reduce((s, a) => s + a.totalSteps, 0) / activities.length)) },
                              { label: 'Max', value: formatNumber(Math.max(...activities.map((a) => a.totalSteps))) },
                            ]
                          : undefined
                      }
                    >
                      {stepsChartData.length > 0 ? (
                        <ResponsiveContainer width="100%" height={200}>
                          <LineChart data={stepsChartData}>
                            <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                            <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                            <YAxis tick={{ fontSize: 11 }} />
                            <Tooltip />
                            <Line type="monotone" dataKey="steps" stroke="#3b82f6" strokeWidth={2} dot={false} />
                          </LineChart>
                        </ResponsiveContainer>
                      ) : (
                        <EmptyChart message="No activity data available" />
                      )}
                    </ChartCard>

                    {/* Calories Chart */}
                    <ChartCard
                      title="Calories Over Time"
                      stats={
                        caloriesChartData.length
                          ? [
                              { label: 'Avg', value: `${Math.round(activities.reduce((s, a) => s + a.calories, 0) / activities.length)} kcal` },
                            ]
                          : undefined
                      }
                    >
                      {caloriesChartData.length > 0 ? (
                        <ResponsiveContainer width="100%" height={200}>
                          <LineChart data={caloriesChartData}>
                            <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                            <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                            <YAxis tick={{ fontSize: 11 }} />
                            <Tooltip />
                            <Line type="monotone" dataKey="calories" stroke="#f97316" strokeWidth={2} dot={false} />
                          </LineChart>
                        </ResponsiveContainer>
                      ) : (
                        <EmptyChart message="No calorie data available" />
                      )}
                    </ChartCard>
                  </div>

                  {/* Active Minutes Stacked Bar */}
                  <ChartCard title="Active Minutes Breakdown">
                    {activeMinutesChartData.length > 0 ? (
                      <ResponsiveContainer width="100%" height={200}>
                        <BarChart data={activeMinutesChartData}>
                          <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                          <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                          <YAxis tick={{ fontSize: 11 }} />
                          <Tooltip />
                          <Bar dataKey="veryActive" stackId="a" fill="#7c3aed" name="Very Active" radius={[0, 0, 0, 0]} />
                          <Bar dataKey="fairlyActive" stackId="a" fill="#a78bfa" name="Fairly Active" />
                          <Bar dataKey="lightlyActive" stackId="a" fill="#c4b5fd" name="Lightly Active" radius={[4, 4, 0, 0]} />
                        </BarChart>
                      </ResponsiveContainer>
                    ) : (
                      <EmptyChart message="No activity data available" />
                    )}
                  </ChartCard>
                </div>
              )}

              {/* ── Sleep Tab ─────────────────────────────────────────── */}
              {tab === 'Sleep' && (
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                  {/* Sleep Duration */}
                  <ChartCard
                    title="Sleep Duration (hours)"
                    stats={
                      sleeps.length
                        ? [
                            { label: 'Avg', value: formatMinutesToHours(Math.round(sleeps.reduce((s, a) => s + a.totalMinutesAsleep, 0) / sleeps.length)) },
                          ]
                        : undefined
                    }
                  >
                    {sleepChartData.length > 0 ? (
                      <ResponsiveContainer width="100%" height={200}>
                        <AreaChart data={sleepChartData}>
                          <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                          <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                          <YAxis tick={{ fontSize: 11 }} unit="h" />
                          <Tooltip />
                          <Area type="monotone" dataKey="asleep" stroke="#6366f1" fill="#6366f1" fillOpacity={0.15} strokeWidth={2} name="Asleep" />
                        </AreaChart>
                      </ResponsiveContainer>
                    ) : (
                      <EmptyChart message="No sleep data available" />
                    )}
                  </ChartCard>

                  {/* Asleep vs In-Bed */}
                  <ChartCard title="Asleep vs In-Bed (hours)">
                    {sleepChartData.length > 0 ? (
                      <ResponsiveContainer width="100%" height={200}>
                        <BarChart data={sleepChartData}>
                          <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                          <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                          <YAxis tick={{ fontSize: 11 }} unit="h" />
                          <Tooltip />
                          <Bar dataKey="inBed" fill="#c7d2fe" name="In Bed" radius={[4, 4, 0, 0]} />
                          <Bar dataKey="asleep" fill="#6366f1" name="Asleep" radius={[4, 4, 0, 0]} />
                        </BarChart>
                      </ResponsiveContainer>
                    ) : (
                      <EmptyChart message="No sleep data available" />
                    )}
                  </ChartCard>
                </div>
              )}

              {/* ── Vitals Tab ────────────────────────────────────────── */}
              {tab === 'Vitals' && (
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                  {/* Heart Rate */}
                  <ChartCard
                    title="Heart Rate Trend (BPM)"
                    stats={
                      hrDaily.length
                        ? [
                            { label: 'Avg', value: `${Math.round(hrDaily.reduce((s, h) => s + h.avgBpm, 0) / hrDaily.length)}` },
                            { label: 'Min', value: `${Math.min(...hrDaily.map((h) => h.minBpm))}` },
                            { label: 'Max', value: `${Math.max(...hrDaily.map((h) => h.maxBpm))}` },
                          ]
                        : undefined
                    }
                  >
                    {hrChartData.length > 0 ? (
                      <ResponsiveContainer width="100%" height={200}>
                        <LineChart data={hrChartData}>
                          <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                          <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                          <YAxis tick={{ fontSize: 11 }} domain={['dataMin - 5', 'dataMax + 5']} />
                          <Tooltip />
                          <Line type="monotone" dataKey="max" stroke="#fca5a5" strokeWidth={1} dot={false} name="Max BPM" strokeDasharray="3 3" />
                          <Line type="monotone" dataKey="avg" stroke="#ef4444" strokeWidth={2} dot={false} name="Avg BPM" />
                          <Line type="monotone" dataKey="min" stroke="#fca5a5" strokeWidth={1} dot={false} name="Min BPM" strokeDasharray="3 3" />
                        </LineChart>
                      </ResponsiveContainer>
                    ) : (
                      <EmptyChart message="No heart rate data available" />
                    )}
                  </ChartCard>

                  {/* Weight Trend */}
                  <ChartCard
                    title="Weight Trend"
                    stats={
                      weights.length
                        ? [
                            { label: 'Latest', value: `${weights[weights.length - 1]!.weightKg.toFixed(1)} kg` },
                            { label: 'BMI', value: `${weights[weights.length - 1]!.bmi.toFixed(1)}` },
                          ]
                        : undefined
                    }
                  >
                    {weightChartData.length > 0 ? (
                      <ResponsiveContainer width="100%" height={200}>
                        <LineChart data={weightChartData}>
                          <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                          <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                          <YAxis tick={{ fontSize: 11 }} domain={['dataMin - 1', 'dataMax + 1']} unit=" kg" />
                          <Tooltip />
                          <Line type="monotone" dataKey="weight" stroke="#10b981" strokeWidth={2} dot={{ r: 2 }} name="Weight (kg)" />
                        </LineChart>
                      </ResponsiveContainer>
                    ) : (
                      <EmptyChart message="No weight data available" />
                    )}
                  </ChartCard>
                </div>
              )}

              {/* Data Overview Table */}
              {dataSummary && (
                <div className="bg-white rounded-xl border border-gray-200 overflow-hidden">
                  <div className="px-4 py-3 border-b border-gray-200 flex items-center gap-2">
                    <Database className="w-4 h-4 text-gray-500" />
                    <h3 className="text-sm font-semibold text-gray-700">User Data Overview</h3>
                  </div>
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="bg-gray-50 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                        <th className="px-4 py-2">Table</th>
                        <th className="px-4 py-2 text-right">Records</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-gray-100">
                      {dataRows.map((row) => (
                        <tr key={row.name} className="hover:bg-gray-50">
                          <td className="px-4 py-2 text-gray-700">{row.name}</td>
                          <td className="px-4 py-2 text-right font-mono text-gray-900">
                            {row.count.toLocaleString()}
                          </td>
                        </tr>
                      ))}
                      <tr className="bg-gray-50 font-semibold">
                        <td className="px-4 py-2 text-gray-700">Total</td>
                        <td className="px-4 py-2 text-right font-mono text-gray-900">
                          {dataRows.reduce((sum, r) => sum + r.count, 0).toLocaleString()}
                        </td>
                      </tr>
                    </tbody>
                  </table>
                </div>
              )}
            </>
          )}
        </>
      )}
    </div>
  );
}
