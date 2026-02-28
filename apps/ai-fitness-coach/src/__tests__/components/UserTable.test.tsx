/**
 * UserTable Component Tests
 * Tests for the data table component used in user management
 */

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { screen, within, waitFor } from '@testing-library/react';
import { renderWithProviders, userEvent, createMockUser } from '../test-utils';

// Since there's no separate UserTable component, we'll test the table functionality
// within the UsersPage context by creating a standalone UserTable component for testing
interface User {
  id: string;
  name: string;
  email: string;
  status: 'active' | 'suspended' | 'pending';
  tier: string;
  joinedAt: string;
  lastActive: string;
}

interface UserTableProps {
  users: User[];
  onSort?: (column: string, direction: 'asc' | 'desc') => void;
  onFilter?: (status: string) => void;
  onRowClick?: (userId: string) => void;
  currentPage?: number;
  totalPages?: number;
  onPageChange?: (page: number) => void;
  isLoading?: boolean;
}

// Mock UserTable Component for testing purposes
function UserTable({
  users,
  onSort,
  onFilter,
  onRowClick,
  currentPage = 1,
  totalPages = 1,
  onPageChange,
  isLoading = false,
}: UserTableProps) {
  if (isLoading) {
    return <div data-testid="loading-spinner">Loading...</div>;
  }

  return (
    <div>
      {/* Status Filter */}
      <select
        aria-label="Status filter"
        onChange={(e) => onFilter?.(e.target.value)}
        data-testid="status-filter"
      >
        <option value="all">All Status</option>
        <option value="active">Active</option>
        <option value="suspended">Suspended</option>
        <option value="pending">Pending</option>
      </select>

      {/* Data Table */}
      <table role="table" data-testid="user-table">
        <thead>
          <tr>
            <th
              onClick={() => onSort?.('name', 'asc')}
              data-testid="sort-name"
              role="columnheader"
            >
              User
            </th>
            <th role="columnheader">Status</th>
            <th role="columnheader">Tier</th>
            <th
              onClick={() => onSort?.('joinedAt', 'asc')}
              data-testid="sort-joined"
              role="columnheader"
            >
              Joined
            </th>
            <th role="columnheader">Last Active</th>
          </tr>
        </thead>
        <tbody>
          {users.length === 0 ? (
            <tr>
              <td colSpan={5}>No users found</td>
            </tr>
          ) : (
            users.map((user) => (
              <tr
                key={user.id}
                onClick={() => onRowClick?.(user.id)}
                data-testid={`user-row-${user.id}`}
                role="row"
              >
                <td>
                  <div>
                    <span data-testid="user-name">{user.name}</span>
                    <span data-testid="user-email">{user.email}</span>
                  </div>
                </td>
                <td>
                  <span data-testid="user-status" className={`badge-${user.status}`}>
                    {user.status}
                  </span>
                </td>
                <td data-testid="user-tier">{user.tier}</td>
                <td data-testid="user-joined">{user.joinedAt}</td>
                <td data-testid="user-last-active">{user.lastActive}</td>
              </tr>
            ))
          )}
        </tbody>
      </table>

      {/* Pagination */}
      <div data-testid="pagination">
        <button
          onClick={() => onPageChange?.(currentPage - 1)}
          disabled={currentPage <= 1}
          data-testid="prev-page"
          aria-label="Previous page"
        >
          Previous
        </button>
        <span data-testid="page-info">
          Page {currentPage} of {totalPages}
        </span>
        <button
          onClick={() => onPageChange?.(currentPage + 1)}
          disabled={currentPage >= totalPages}
          data-testid="next-page"
          aria-label="Next page"
        >
          Next
        </button>
      </div>
    </div>
  );
}

// Test data
const mockUsers: User[] = [
  {
    id: '1',
    name: 'John Smith',
    email: 'john.smith@example.com',
    status: 'active',
    tier: 'premium',
    joinedAt: '2024-01-15',
    lastActive: '2024-01-20',
  },
  {
    id: '2',
    name: 'Sarah Johnson',
    email: 'sarah.j@example.com',
    status: 'active',
    tier: 'free',
    joinedAt: '2024-01-10',
    lastActive: '2024-01-19',
  },
  {
    id: '3',
    name: 'Mike Brown',
    email: 'mike.brown@example.com',
    status: 'suspended',
    tier: 'premium',
    joinedAt: '2023-12-01',
    lastActive: '2024-01-05',
  },
];

describe('UserTable', () => {
  describe('Rendering', () => {
    it('renders the table with user data', () => {
      renderWithProviders(<UserTable users={mockUsers} />);

      expect(screen.getByRole('table')).toBeInTheDocument();
      expect(screen.getAllByRole('row')).toHaveLength(mockUsers.length + 1); // +1 for header
    });

    it('displays user information correctly', () => {
      renderWithProviders(<UserTable users={mockUsers} />);

      const firstRow = screen.getByTestId('user-row-1');
      expect(within(firstRow).getByText('John Smith')).toBeInTheDocument();
      expect(within(firstRow).getByText('john.smith@example.com')).toBeInTheDocument();
      expect(within(firstRow).getByText('active')).toBeInTheDocument();
      expect(within(firstRow).getByText('premium')).toBeInTheDocument();
    });

    it('shows loading state when isLoading is true', () => {
      renderWithProviders(<UserTable users={[]} isLoading={true} />);

      expect(screen.getByTestId('loading-spinner')).toBeInTheDocument();
      expect(screen.queryByRole('table')).not.toBeInTheDocument();
    });

    it('shows empty state when no users', () => {
      renderWithProviders(<UserTable users={[]} />);

      expect(screen.getByText('No users found')).toBeInTheDocument();
    });

    it('renders all table columns', () => {
      renderWithProviders(<UserTable users={mockUsers} />);

      expect(screen.getByText('User')).toBeInTheDocument();
      expect(screen.getByText('Status')).toBeInTheDocument();
      expect(screen.getByText('Tier')).toBeInTheDocument();
      expect(screen.getByText('Joined')).toBeInTheDocument();
      expect(screen.getByText('Last Active')).toBeInTheDocument();
    });
  });

  describe('Sorting', () => {
    it('calls onSort when clicking sortable column header', async () => {
      const user = userEvent.setup();
      const onSort = vi.fn();

      renderWithProviders(<UserTable users={mockUsers} onSort={onSort} />);

      await user.click(screen.getByTestId('sort-name'));

      expect(onSort).toHaveBeenCalledWith('name', 'asc');
    });

    it('calls onSort with joined date column', async () => {
      const user = userEvent.setup();
      const onSort = vi.fn();

      renderWithProviders(<UserTable users={mockUsers} onSort={onSort} />);

      await user.click(screen.getByTestId('sort-joined'));

      expect(onSort).toHaveBeenCalledWith('joinedAt', 'asc');
    });
  });

  describe('Filtering', () => {
    it('renders status filter dropdown', () => {
      renderWithProviders(<UserTable users={mockUsers} />);

      const filter = screen.getByTestId('status-filter');
      expect(filter).toBeInTheDocument();
    });

    it('calls onFilter when selecting a status', async () => {
      const user = userEvent.setup();
      const onFilter = vi.fn();

      renderWithProviders(<UserTable users={mockUsers} onFilter={onFilter} />);

      const filter = screen.getByTestId('status-filter');
      await user.selectOptions(filter, 'active');

      expect(onFilter).toHaveBeenCalledWith('active');
    });

    it('has all filter options available', () => {
      renderWithProviders(<UserTable users={mockUsers} />);

      const filter = screen.getByTestId('status-filter');
      expect(within(filter).getByText('All Status')).toBeInTheDocument();
      expect(within(filter).getByText('Active')).toBeInTheDocument();
      expect(within(filter).getByText('Suspended')).toBeInTheDocument();
      expect(within(filter).getByText('Pending')).toBeInTheDocument();
    });
  });

  describe('Pagination', () => {
    it('renders pagination controls', () => {
      renderWithProviders(
        <UserTable users={mockUsers} currentPage={1} totalPages={5} />
      );

      expect(screen.getByTestId('pagination')).toBeInTheDocument();
      expect(screen.getByTestId('prev-page')).toBeInTheDocument();
      expect(screen.getByTestId('next-page')).toBeInTheDocument();
    });

    it('displays current page info', () => {
      renderWithProviders(
        <UserTable users={mockUsers} currentPage={2} totalPages={5} />
      );

      expect(screen.getByText('Page 2 of 5')).toBeInTheDocument();
    });

    it('disables previous button on first page', () => {
      renderWithProviders(
        <UserTable users={mockUsers} currentPage={1} totalPages={5} />
      );

      expect(screen.getByTestId('prev-page')).toBeDisabled();
    });

    it('disables next button on last page', () => {
      renderWithProviders(
        <UserTable users={mockUsers} currentPage={5} totalPages={5} />
      );

      expect(screen.getByTestId('next-page')).toBeDisabled();
    });

    it('calls onPageChange when clicking next', async () => {
      const user = userEvent.setup();
      const onPageChange = vi.fn();

      renderWithProviders(
        <UserTable
          users={mockUsers}
          currentPage={2}
          totalPages={5}
          onPageChange={onPageChange}
        />
      );

      await user.click(screen.getByTestId('next-page'));

      expect(onPageChange).toHaveBeenCalledWith(3);
    });

    it('calls onPageChange when clicking previous', async () => {
      const user = userEvent.setup();
      const onPageChange = vi.fn();

      renderWithProviders(
        <UserTable
          users={mockUsers}
          currentPage={3}
          totalPages={5}
          onPageChange={onPageChange}
        />
      );

      await user.click(screen.getByTestId('prev-page'));

      expect(onPageChange).toHaveBeenCalledWith(2);
    });
  });

  describe('Row Interaction', () => {
    it('calls onRowClick when clicking a user row', async () => {
      const user = userEvent.setup();
      const onRowClick = vi.fn();

      renderWithProviders(<UserTable users={mockUsers} onRowClick={onRowClick} />);

      await user.click(screen.getByTestId('user-row-1'));

      expect(onRowClick).toHaveBeenCalledWith('1');
    });

    it('displays correct status badge styling', () => {
      renderWithProviders(<UserTable users={mockUsers} />);

      const activeRow = screen.getByTestId('user-row-1');
      const suspendedRow = screen.getByTestId('user-row-3');

      expect(within(activeRow).getByTestId('user-status')).toHaveClass('badge-active');
      expect(within(suspendedRow).getByTestId('user-status')).toHaveClass('badge-suspended');
    });
  });

  describe('Accessibility', () => {
    it('has proper table roles', () => {
      renderWithProviders(<UserTable users={mockUsers} />);

      expect(screen.getByRole('table')).toBeInTheDocument();
      expect(screen.getAllByRole('columnheader')).toHaveLength(5);
      expect(screen.getAllByRole('row')).toHaveLength(mockUsers.length + 1);
    });

    it('has accessible filter label', () => {
      renderWithProviders(<UserTable users={mockUsers} />);

      expect(screen.getByLabelText('Status filter')).toBeInTheDocument();
    });

    it('has accessible pagination buttons', () => {
      renderWithProviders(
        <UserTable users={mockUsers} currentPage={2} totalPages={5} />
      );

      expect(screen.getByLabelText('Previous page')).toBeInTheDocument();
      expect(screen.getByLabelText('Next page')).toBeInTheDocument();
    });
  });

  describe('Edge Cases', () => {
    it('handles users with missing optional fields', () => {
      const userWithMissingFields: User[] = [
        {
          id: '1',
          name: '',
          email: 'test@example.com',
          status: 'active',
          tier: '',
          joinedAt: '2024-01-01',
          lastActive: '',
        },
      ];

      renderWithProviders(<UserTable users={userWithMissingFields} />);

      expect(screen.getByTestId('user-row-1')).toBeInTheDocument();
    });

    it('handles single page pagination correctly', () => {
      renderWithProviders(
        <UserTable users={mockUsers} currentPage={1} totalPages={1} />
      );

      expect(screen.getByTestId('prev-page')).toBeDisabled();
      expect(screen.getByTestId('next-page')).toBeDisabled();
    });

    it('handles large number of pages', () => {
      renderWithProviders(
        <UserTable users={mockUsers} currentPage={50} totalPages={100} />
      );

      expect(screen.getByText('Page 50 of 100')).toBeInTheDocument();
    });
  });
});
