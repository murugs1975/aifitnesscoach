/**
 * AnalyticsDashboard Component Tests
 * Tests for chart and analytics components
 */

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { screen, within, waitFor } from '@testing-library/react';
import { renderWithProviders, userEvent } from '../test-utils';
import React from 'react';

// Types for analytics data
interface StatCard {
  name: string;
  value: string | number;
  change: string;
  changeType: 'positive' | 'negative';
}

interface ChartData {
  date: string;
  value: number;
  [key: string]: string | number;
}

interface AnalyticsDashboardProps {
  stats: StatCard[];
  userGrowthData?: ChartData[];
  engagementData?: ChartData[];
  dateRange: string;
  onDateRangeChange: (range: string) => void;
  activeTab: string;
  onTabChange: (tab: string) => void;
  isLoading?: boolean;
  error?: Error | null;
}

// Mock AnalyticsDashboard Component
function AnalyticsDashboard({
  stats,
  userGrowthData = [],
  engagementData = [],
  dateRange,
  onDateRangeChange,
  activeTab,
  onTabChange,
  isLoading = false,
  error = null,
}: AnalyticsDashboardProps) {
  const tabs = [
    { id: 'users', name: 'Users' },
    { id: 'engagement', name: 'Engagement' },
    { id: 'ai', name: 'AI Performance' },
    { id: 'business', name: 'Business' },
  ];

  const dateRanges = [
    { id: '7d', name: 'Last 7 days' },
    { id: '30d', name: 'Last 30 days' },
    { id: '90d', name: 'Last 90 days' },
  ];

  if (error) {
    return (
      <div data-testid="error-state" role="alert">
        <h2>Error loading analytics</h2>
        <p>{error.message}</p>
        <button onClick={() => window.location.reload()}>Retry</button>
      </div>
    );
  }

  if (isLoading) {
    return (
      <div data-testid="loading-state" aria-busy="true">
        <div data-testid="loading-spinner">Loading analytics...</div>
      </div>
    );
  }

  return (
    <div data-testid="analytics-dashboard">
      {/* Header with date range selector */}
      <header>
        <h1>Analytics</h1>
        <div>
          <label htmlFor="date-range" className="sr-only">
            Date range
          </label>
          <select
            id="date-range"
            value={dateRange}
            onChange={(e) => onDateRangeChange(e.target.value)}
            data-testid="date-range-selector"
          >
            {dateRanges.map((range) => (
              <option key={range.id} value={range.id}>
                {range.name}
              </option>
            ))}
          </select>
          <button data-testid="export-button" aria-label="Export analytics data">
            Export
          </button>
        </div>
      </header>

      {/* Stats Grid */}
      <section aria-label="Key metrics" data-testid="stats-grid">
        {stats.map((stat) => (
          <article key={stat.name} data-testid={`stat-card-${stat.name.toLowerCase().replace(/\s+/g, '-')}`}>
            <h3>{stat.name}</h3>
            <div>
              <span data-testid="stat-value">{stat.value}</span>
              <span
                data-testid="stat-change"
                className={stat.changeType === 'positive' ? 'text-green' : 'text-red'}
              >
                {stat.change}
              </span>
            </div>
          </article>
        ))}
      </section>

      {/* Tab Navigation */}
      <nav aria-label="Analytics tabs" data-testid="tab-navigation">
        <div role="tablist">
          {tabs.map((tab) => (
            <button
              key={tab.id}
              role="tab"
              aria-selected={activeTab === tab.id}
              onClick={() => onTabChange(tab.id)}
              data-testid={`tab-${tab.id}`}
            >
              {tab.name}
            </button>
          ))}
        </div>
      </nav>

      {/* Charts Section */}
      <section aria-label="Charts" data-testid="charts-section">
        {/* User Growth Chart */}
        {activeTab === 'users' && (
          <div data-testid="user-growth-chart" role="img" aria-label="User growth over time">
            <h3>User Growth</h3>
            {userGrowthData.length > 0 ? (
              <div data-testid="chart-container">
                {/* Chart would be rendered here with recharts */}
                <div data-testid="chart-data-points">
                  {userGrowthData.map((point, index) => (
                    <div key={index} data-testid={`data-point-${index}`}>
                      {point.date}: {point.value}
                    </div>
                  ))}
                </div>
              </div>
            ) : (
              <p>No data available for the selected period</p>
            )}
          </div>
        )}

        {activeTab === 'engagement' && (
          <div data-testid="engagement-chart" role="img" aria-label="User engagement metrics">
            <h3>Daily Active Users</h3>
            {engagementData.length > 0 ? (
              <div data-testid="chart-container">
                {engagementData.map((point, index) => (
                  <div key={index} data-testid={`engagement-point-${index}`}>
                    {point.date}: {point.value}
                  </div>
                ))}
              </div>
            ) : (
              <p>No engagement data available</p>
            )}
          </div>
        )}

        {activeTab === 'ai' && (
          <div data-testid="ai-performance-chart">
            <h3>Response Times</h3>
            <p>AI performance metrics would be displayed here</p>
          </div>
        )}

        {activeTab === 'business' && (
          <div data-testid="business-chart">
            <h3>Revenue</h3>
            <p>Business metrics would be displayed here</p>
          </div>
        )}
      </section>

      {/* Detailed Metrics Table */}
      <section aria-label="Detailed metrics">
        <h2>Detailed Metrics</h2>
        <table data-testid="metrics-table">
          <thead>
            <tr>
              <th scope="col">Metric</th>
              <th scope="col">Current Period</th>
              <th scope="col">Previous Period</th>
              <th scope="col">Change</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td>New Users</td>
              <td>1,234</td>
              <td>1,100</td>
              <td className="text-green">+12.2%</td>
            </tr>
            <tr>
              <td>Session Duration</td>
              <td>8.5 min</td>
              <td>8.1 min</td>
              <td className="text-green">+4.9%</td>
            </tr>
          </tbody>
        </table>
      </section>
    </div>
  );
}

// Test data
const mockStats: StatCard[] = [
  { name: 'Total Users', value: '12,345', change: '+12.5%', changeType: 'positive' },
  { name: 'AI Conversations', value: '45,678', change: '+23.1%', changeType: 'positive' },
  { name: 'Avg Session Duration', value: '8.5 min', change: '+5.2%', changeType: 'positive' },
  { name: 'Conversion Rate', value: '3.2%', change: '-0.4%', changeType: 'negative' },
];

const mockUserGrowthData: ChartData[] = [
  { date: '2024-01-01', value: 11000 },
  { date: '2024-01-07', value: 11500 },
  { date: '2024-01-14', value: 12000 },
  { date: '2024-01-21', value: 12345 },
];

const mockEngagementData: ChartData[] = [
  { date: '2024-01-18', value: 5000 },
  { date: '2024-01-19', value: 5200 },
  { date: '2024-01-20', value: 4800 },
];

describe('AnalyticsDashboard', () => {
  const mockOnDateRangeChange = vi.fn();
  const mockOnTabChange = vi.fn();

  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe('Rendering', () => {
    it('renders the dashboard with all sections', () => {
      renderWithProviders(
        <AnalyticsDashboard
          stats={mockStats}
          dateRange="30d"
          onDateRangeChange={mockOnDateRangeChange}
          activeTab="users"
          onTabChange={mockOnTabChange}
        />
      );

      expect(screen.getByTestId('analytics-dashboard')).toBeInTheDocument();
      expect(screen.getByTestId('stats-grid')).toBeInTheDocument();
      expect(screen.getByTestId('tab-navigation')).toBeInTheDocument();
      expect(screen.getByTestId('charts-section')).toBeInTheDocument();
    });

    it('renders all stat cards', () => {
      renderWithProviders(
        <AnalyticsDashboard
          stats={mockStats}
          dateRange="30d"
          onDateRangeChange={mockOnDateRangeChange}
          activeTab="users"
          onTabChange={mockOnTabChange}
        />
      );

      expect(screen.getByTestId('stat-card-total-users')).toBeInTheDocument();
      expect(screen.getByTestId('stat-card-ai-conversations')).toBeInTheDocument();
      expect(screen.getByTestId('stat-card-avg-session-duration')).toBeInTheDocument();
      expect(screen.getByTestId('stat-card-conversion-rate')).toBeInTheDocument();
    });

    it('displays stat values correctly', () => {
      renderWithProviders(
        <AnalyticsDashboard
          stats={mockStats}
          dateRange="30d"
          onDateRangeChange={mockOnDateRangeChange}
          activeTab="users"
          onTabChange={mockOnTabChange}
        />
      );

      expect(screen.getByText('12,345')).toBeInTheDocument();
      expect(screen.getByText('45,678')).toBeInTheDocument();
      expect(screen.getByText('8.5 min')).toBeInTheDocument();
      expect(screen.getByText('3.2%')).toBeInTheDocument();
    });

    it('displays change percentages with correct styling', () => {
      renderWithProviders(
        <AnalyticsDashboard
          stats={mockStats}
          dateRange="30d"
          onDateRangeChange={mockOnDateRangeChange}
          activeTab="users"
          onTabChange={mockOnTabChange}
        />
      );

      const positiveChange = screen.getByText('+12.5%');
      const negativeChange = screen.getByText('-0.4%');

      expect(positiveChange).toHaveClass('text-green');
      expect(negativeChange).toHaveClass('text-red');
    });
  });

  describe('Date Range Selection', () => {
    it('renders date range selector with current value', () => {
      renderWithProviders(
        <AnalyticsDashboard
          stats={mockStats}
          dateRange="30d"
          onDateRangeChange={mockOnDateRangeChange}
          activeTab="users"
          onTabChange={mockOnTabChange}
        />
      );

      const selector = screen.getByTestId('date-range-selector');
      expect(selector).toHaveValue('30d');
    });

    it('calls onDateRangeChange when selection changes', async () => {
      const user = userEvent.setup();

      renderWithProviders(
        <AnalyticsDashboard
          stats={mockStats}
          dateRange="30d"
          onDateRangeChange={mockOnDateRangeChange}
          activeTab="users"
          onTabChange={mockOnTabChange}
        />
      );

      const selector = screen.getByTestId('date-range-selector');
      await user.selectOptions(selector, '7d');

      expect(mockOnDateRangeChange).toHaveBeenCalledWith('7d');
    });

    it('has all date range options', () => {
      renderWithProviders(
        <AnalyticsDashboard
          stats={mockStats}
          dateRange="30d"
          onDateRangeChange={mockOnDateRangeChange}
          activeTab="users"
          onTabChange={mockOnTabChange}
        />
      );

      expect(screen.getByRole('option', { name: 'Last 7 days' })).toBeInTheDocument();
      expect(screen.getByRole('option', { name: 'Last 30 days' })).toBeInTheDocument();
      expect(screen.getByRole('option', { name: 'Last 90 days' })).toBeInTheDocument();
    });
  });

  describe('Tab Navigation', () => {
    it('renders all tabs', () => {
      renderWithProviders(
        <AnalyticsDashboard
          stats={mockStats}
          dateRange="30d"
          onDateRangeChange={mockOnDateRangeChange}
          activeTab="users"
          onTabChange={mockOnTabChange}
        />
      );

      expect(screen.getByTestId('tab-users')).toBeInTheDocument();
      expect(screen.getByTestId('tab-engagement')).toBeInTheDocument();
      expect(screen.getByTestId('tab-ai')).toBeInTheDocument();
      expect(screen.getByTestId('tab-business')).toBeInTheDocument();
    });

    it('marks active tab with aria-selected', () => {
      renderWithProviders(
        <AnalyticsDashboard
          stats={mockStats}
          dateRange="30d"
          onDateRangeChange={mockOnDateRangeChange}
          activeTab="users"
          onTabChange={mockOnTabChange}
        />
      );

      expect(screen.getByTestId('tab-users')).toHaveAttribute('aria-selected', 'true');
      expect(screen.getByTestId('tab-engagement')).toHaveAttribute('aria-selected', 'false');
    });

    it('calls onTabChange when tab is clicked', async () => {
      const user = userEvent.setup();

      renderWithProviders(
        <AnalyticsDashboard
          stats={mockStats}
          dateRange="30d"
          onDateRangeChange={mockOnDateRangeChange}
          activeTab="users"
          onTabChange={mockOnTabChange}
        />
      );

      await user.click(screen.getByTestId('tab-engagement'));

      expect(mockOnTabChange).toHaveBeenCalledWith('engagement');
    });
  });

  describe('Charts Section', () => {
    it('shows user growth chart when users tab is active', () => {
      renderWithProviders(
        <AnalyticsDashboard
          stats={mockStats}
          userGrowthData={mockUserGrowthData}
          dateRange="30d"
          onDateRangeChange={mockOnDateRangeChange}
          activeTab="users"
          onTabChange={mockOnTabChange}
        />
      );

      expect(screen.getByTestId('user-growth-chart')).toBeInTheDocument();
      expect(screen.getByText('User Growth')).toBeInTheDocument();
    });

    it('shows engagement chart when engagement tab is active', () => {
      renderWithProviders(
        <AnalyticsDashboard
          stats={mockStats}
          engagementData={mockEngagementData}
          dateRange="30d"
          onDateRangeChange={mockOnDateRangeChange}
          activeTab="engagement"
          onTabChange={mockOnTabChange}
        />
      );

      expect(screen.getByTestId('engagement-chart')).toBeInTheDocument();
      expect(screen.getByText('Daily Active Users')).toBeInTheDocument();
    });

    it('shows AI performance when ai tab is active', () => {
      renderWithProviders(
        <AnalyticsDashboard
          stats={mockStats}
          dateRange="30d"
          onDateRangeChange={mockOnDateRangeChange}
          activeTab="ai"
          onTabChange={mockOnTabChange}
        />
      );

      expect(screen.getByTestId('ai-performance-chart')).toBeInTheDocument();
      expect(screen.getByText('Response Times')).toBeInTheDocument();
    });

    it('shows business chart when business tab is active', () => {
      renderWithProviders(
        <AnalyticsDashboard
          stats={mockStats}
          dateRange="30d"
          onDateRangeChange={mockOnDateRangeChange}
          activeTab="business"
          onTabChange={mockOnTabChange}
        />
      );

      expect(screen.getByTestId('business-chart')).toBeInTheDocument();
      expect(screen.getByText('Revenue')).toBeInTheDocument();
    });

    it('renders chart data points', () => {
      renderWithProviders(
        <AnalyticsDashboard
          stats={mockStats}
          userGrowthData={mockUserGrowthData}
          dateRange="30d"
          onDateRangeChange={mockOnDateRangeChange}
          activeTab="users"
          onTabChange={mockOnTabChange}
        />
      );

      expect(screen.getByTestId('data-point-0')).toBeInTheDocument();
      expect(screen.getByText(/2024-01-01: 11000/)).toBeInTheDocument();
    });

    it('shows empty state when no chart data', () => {
      renderWithProviders(
        <AnalyticsDashboard
          stats={mockStats}
          userGrowthData={[]}
          dateRange="30d"
          onDateRangeChange={mockOnDateRangeChange}
          activeTab="users"
          onTabChange={mockOnTabChange}
        />
      );

      expect(screen.getByText('No data available for the selected period')).toBeInTheDocument();
    });
  });

  describe('Loading State', () => {
    it('shows loading spinner when loading', () => {
      renderWithProviders(
        <AnalyticsDashboard
          stats={mockStats}
          dateRange="30d"
          onDateRangeChange={mockOnDateRangeChange}
          activeTab="users"
          onTabChange={mockOnTabChange}
          isLoading={true}
        />
      );

      expect(screen.getByTestId('loading-state')).toBeInTheDocument();
      expect(screen.getByTestId('loading-spinner')).toBeInTheDocument();
      expect(screen.queryByTestId('analytics-dashboard')).not.toBeInTheDocument();
    });

    it('has aria-busy attribute when loading', () => {
      renderWithProviders(
        <AnalyticsDashboard
          stats={mockStats}
          dateRange="30d"
          onDateRangeChange={mockOnDateRangeChange}
          activeTab="users"
          onTabChange={mockOnTabChange}
          isLoading={true}
        />
      );

      expect(screen.getByTestId('loading-state')).toHaveAttribute('aria-busy', 'true');
    });
  });

  describe('Error State', () => {
    it('shows error message when error occurs', () => {
      const error = new Error('Failed to load analytics data');

      renderWithProviders(
        <AnalyticsDashboard
          stats={mockStats}
          dateRange="30d"
          onDateRangeChange={mockOnDateRangeChange}
          activeTab="users"
          onTabChange={mockOnTabChange}
          error={error}
        />
      );

      expect(screen.getByTestId('error-state')).toBeInTheDocument();
      expect(screen.getByText('Failed to load analytics data')).toBeInTheDocument();
    });

    it('shows retry button on error', () => {
      const error = new Error('Network error');

      renderWithProviders(
        <AnalyticsDashboard
          stats={mockStats}
          dateRange="30d"
          onDateRangeChange={mockOnDateRangeChange}
          activeTab="users"
          onTabChange={mockOnTabChange}
          error={error}
        />
      );

      expect(screen.getByRole('button', { name: 'Retry' })).toBeInTheDocument();
    });

    it('has role="alert" for error state', () => {
      const error = new Error('Network error');

      renderWithProviders(
        <AnalyticsDashboard
          stats={mockStats}
          dateRange="30d"
          onDateRangeChange={mockOnDateRangeChange}
          activeTab="users"
          onTabChange={mockOnTabChange}
          error={error}
        />
      );

      expect(screen.getByRole('alert')).toBeInTheDocument();
    });
  });

  describe('Export Functionality', () => {
    it('renders export button', () => {
      renderWithProviders(
        <AnalyticsDashboard
          stats={mockStats}
          dateRange="30d"
          onDateRangeChange={mockOnDateRangeChange}
          activeTab="users"
          onTabChange={mockOnTabChange}
        />
      );

      expect(screen.getByTestId('export-button')).toBeInTheDocument();
    });

    it('has accessible label for export button', () => {
      renderWithProviders(
        <AnalyticsDashboard
          stats={mockStats}
          dateRange="30d"
          onDateRangeChange={mockOnDateRangeChange}
          activeTab="users"
          onTabChange={mockOnTabChange}
        />
      );

      expect(screen.getByLabelText('Export analytics data')).toBeInTheDocument();
    });
  });

  describe('Metrics Table', () => {
    it('renders detailed metrics table', () => {
      renderWithProviders(
        <AnalyticsDashboard
          stats={mockStats}
          dateRange="30d"
          onDateRangeChange={mockOnDateRangeChange}
          activeTab="users"
          onTabChange={mockOnTabChange}
        />
      );

      expect(screen.getByTestId('metrics-table')).toBeInTheDocument();
    });

    it('has proper table headers', () => {
      renderWithProviders(
        <AnalyticsDashboard
          stats={mockStats}
          dateRange="30d"
          onDateRangeChange={mockOnDateRangeChange}
          activeTab="users"
          onTabChange={mockOnTabChange}
        />
      );

      expect(screen.getByRole('columnheader', { name: 'Metric' })).toBeInTheDocument();
      expect(screen.getByRole('columnheader', { name: 'Current Period' })).toBeInTheDocument();
      expect(screen.getByRole('columnheader', { name: 'Previous Period' })).toBeInTheDocument();
      expect(screen.getByRole('columnheader', { name: 'Change' })).toBeInTheDocument();
    });
  });

  describe('Accessibility', () => {
    it('has proper ARIA labels on charts', () => {
      renderWithProviders(
        <AnalyticsDashboard
          stats={mockStats}
          userGrowthData={mockUserGrowthData}
          dateRange="30d"
          onDateRangeChange={mockOnDateRangeChange}
          activeTab="users"
          onTabChange={mockOnTabChange}
        />
      );

      expect(screen.getByRole('img', { name: 'User growth over time' })).toBeInTheDocument();
    });

    it('has proper tablist role for navigation', () => {
      renderWithProviders(
        <AnalyticsDashboard
          stats={mockStats}
          dateRange="30d"
          onDateRangeChange={mockOnDateRangeChange}
          activeTab="users"
          onTabChange={mockOnTabChange}
        />
      );

      expect(screen.getByRole('tablist')).toBeInTheDocument();
    });

    it('has proper tab roles', () => {
      renderWithProviders(
        <AnalyticsDashboard
          stats={mockStats}
          dateRange="30d"
          onDateRangeChange={mockOnDateRangeChange}
          activeTab="users"
          onTabChange={mockOnTabChange}
        />
      );

      const tabs = screen.getAllByRole('tab');
      expect(tabs.length).toBe(4);
    });

    it('has labeled sections', () => {
      renderWithProviders(
        <AnalyticsDashboard
          stats={mockStats}
          dateRange="30d"
          onDateRangeChange={mockOnDateRangeChange}
          activeTab="users"
          onTabChange={mockOnTabChange}
        />
      );

      expect(screen.getByLabelText('Key metrics')).toBeInTheDocument();
      expect(screen.getByLabelText('Analytics tabs')).toBeInTheDocument();
      expect(screen.getByLabelText('Charts')).toBeInTheDocument();
    });
  });
});
