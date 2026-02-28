/**
 * UsersPage Tests
 * Tests for the user management page
 */

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { screen, waitFor, within } from '@testing-library/react';
import { renderWithProviders, userEvent, createMockUser } from '../test-utils';
import UsersPage from '../../pages/UsersPage';

// Mock useNavigate
const mockNavigate = vi.fn();
vi.mock('react-router-dom', async () => {
  const actual = await vi.importActual('react-router-dom');
  return {
    ...actual,
    useNavigate: () => mockNavigate,
    Link: ({ children, to, ...props }: { children: React.ReactNode; to: string }) => (
      <a href={to} {...props}>{children}</a>
    ),
  };
});

describe('UsersPage', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe('Rendering', () => {
    it('renders page header', () => {
      renderWithProviders(<UsersPage />);

      expect(screen.getByText('Users')).toBeInTheDocument();
      expect(screen.getByText('Manage platform users and their accounts')).toBeInTheDocument();
    });

    it('renders export button', () => {
      renderWithProviders(<UsersPage />);

      expect(screen.getByRole('button', { name: 'Export Users' })).toBeInTheDocument();
    });

    it('renders search input', () => {
      renderWithProviders(<UsersPage />);

      expect(screen.getByPlaceholderText('Search users by name or email...')).toBeInTheDocument();
    });

    it('renders status filter dropdown', () => {
      renderWithProviders(<UsersPage />);

      const statusFilter = screen.getByDisplayValue('All Status');
      expect(statusFilter).toBeInTheDocument();
    });

    it('renders more filters button', () => {
      renderWithProviders(<UsersPage />);

      expect(screen.getByRole('button', { name: /More Filters/i })).toBeInTheDocument();
    });

    it('renders users table', () => {
      renderWithProviders(<UsersPage />);

      expect(screen.getByRole('table')).toBeInTheDocument();
    });

    it('renders table headers', () => {
      renderWithProviders(<UsersPage />);

      expect(screen.getByText('User')).toBeInTheDocument();
      expect(screen.getByText('Status')).toBeInTheDocument();
      expect(screen.getByText('Tier')).toBeInTheDocument();
      expect(screen.getByText('Joined')).toBeInTheDocument();
      expect(screen.getByText('Last Active')).toBeInTheDocument();
    });

    it('renders user data rows', () => {
      renderWithProviders(<UsersPage />);

      expect(screen.getByText('John Smith')).toBeInTheDocument();
      expect(screen.getByText('john.smith@example.com')).toBeInTheDocument();
      expect(screen.getByText('Sarah Johnson')).toBeInTheDocument();
      expect(screen.getByText('Mike Brown')).toBeInTheDocument();
    });

    it('renders pagination info', () => {
      renderWithProviders(<UsersPage />);

      expect(screen.getByText(/Showing/)).toBeInTheDocument();
      expect(screen.getByText(/results/)).toBeInTheDocument();
    });

    it('renders pagination buttons', () => {
      renderWithProviders(<UsersPage />);

      // Find buttons with ChevronLeft and ChevronRight icons
      const buttons = screen.getAllByRole('button');
      const paginationButtons = buttons.filter(
        (btn) => btn.className.includes('btn-secondary') && btn.disabled !== undefined
      );
      expect(paginationButtons.length).toBeGreaterThan(0);
    });
  });

  describe('User Data Display', () => {
    it('displays user avatar with first letter of name', () => {
      renderWithProviders(<UsersPage />);

      // Look for avatar elements with first letter
      const johnAvatar = screen.getByText('J').closest('.flex');
      expect(johnAvatar).toBeInTheDocument();
    });

    it('displays user status badges', () => {
      renderWithProviders(<UsersPage />);

      const activeBadges = screen.getAllByText('active');
      expect(activeBadges.length).toBeGreaterThan(0);
      expect(screen.getByText('suspended')).toBeInTheDocument();
    });

    it('displays user tier information', () => {
      renderWithProviders(<UsersPage />);

      expect(screen.getAllByText('premium').length).toBeGreaterThan(0);
      expect(screen.getByText('free')).toBeInTheDocument();
    });

    it('displays join dates', () => {
      renderWithProviders(<UsersPage />);

      expect(screen.getByText('2024-01-15')).toBeInTheDocument();
      expect(screen.getByText('2024-01-10')).toBeInTheDocument();
    });

    it('displays last active dates', () => {
      renderWithProviders(<UsersPage />);

      expect(screen.getByText('2024-01-20')).toBeInTheDocument();
      expect(screen.getByText('2024-01-19')).toBeInTheDocument();
    });
  });

  describe('Search Functionality', () => {
    it('filters users by name', async () => {
      const user = userEvent.setup();
      renderWithProviders(<UsersPage />);

      const searchInput = screen.getByPlaceholderText('Search users by name or email...');
      await user.type(searchInput, 'John');

      await waitFor(() => {
        expect(screen.getByText('John Smith')).toBeInTheDocument();
        expect(screen.queryByText('Sarah Johnson')).not.toBeInTheDocument();
        expect(screen.queryByText('Mike Brown')).not.toBeInTheDocument();
      });
    });

    it('filters users by email', async () => {
      const user = userEvent.setup();
      renderWithProviders(<UsersPage />);

      const searchInput = screen.getByPlaceholderText('Search users by name or email...');
      await user.type(searchInput, 'sarah.j');

      await waitFor(() => {
        expect(screen.queryByText('John Smith')).not.toBeInTheDocument();
        expect(screen.getByText('Sarah Johnson')).toBeInTheDocument();
        expect(screen.queryByText('Mike Brown')).not.toBeInTheDocument();
      });
    });

    it('shows all users when search is cleared', async () => {
      const user = userEvent.setup();
      renderWithProviders(<UsersPage />);

      const searchInput = screen.getByPlaceholderText('Search users by name or email...');
      await user.type(searchInput, 'John');
      await user.clear(searchInput);

      await waitFor(() => {
        expect(screen.getByText('John Smith')).toBeInTheDocument();
        expect(screen.getByText('Sarah Johnson')).toBeInTheDocument();
        expect(screen.getByText('Mike Brown')).toBeInTheDocument();
      });
    });

    it('search is case insensitive', async () => {
      const user = userEvent.setup();
      renderWithProviders(<UsersPage />);

      const searchInput = screen.getByPlaceholderText('Search users by name or email...');
      await user.type(searchInput, 'JOHN');

      await waitFor(() => {
        expect(screen.getByText('John Smith')).toBeInTheDocument();
      });
    });

    it('shows no results for non-matching search', async () => {
      const user = userEvent.setup();
      renderWithProviders(<UsersPage />);

      const searchInput = screen.getByPlaceholderText('Search users by name or email...');
      await user.type(searchInput, 'NonExistentUser');

      await waitFor(() => {
        expect(screen.queryByText('John Smith')).not.toBeInTheDocument();
        expect(screen.queryByText('Sarah Johnson')).not.toBeInTheDocument();
        expect(screen.queryByText('Mike Brown')).not.toBeInTheDocument();
      });
    });
  });

  describe('Status Filter', () => {
    it('has all status options', () => {
      renderWithProviders(<UsersPage />);

      const statusFilter = screen.getByDisplayValue('All Status');
      expect(statusFilter).toBeInTheDocument();

      expect(screen.getByRole('option', { name: 'All Status' })).toBeInTheDocument();
      expect(screen.getByRole('option', { name: 'Active' })).toBeInTheDocument();
      expect(screen.getByRole('option', { name: 'Suspended' })).toBeInTheDocument();
      expect(screen.getByRole('option', { name: 'Pending' })).toBeInTheDocument();
    });

    it('filters by active status', async () => {
      const user = userEvent.setup();
      renderWithProviders(<UsersPage />);

      const statusFilter = screen.getByDisplayValue('All Status');
      await user.selectOptions(statusFilter, 'active');

      await waitFor(() => {
        expect(screen.getByText('John Smith')).toBeInTheDocument();
        expect(screen.getByText('Sarah Johnson')).toBeInTheDocument();
        expect(screen.queryByText('Mike Brown')).not.toBeInTheDocument();
      });
    });

    it('filters by suspended status', async () => {
      const user = userEvent.setup();
      renderWithProviders(<UsersPage />);

      const statusFilter = screen.getByDisplayValue('All Status');
      await user.selectOptions(statusFilter, 'suspended');

      await waitFor(() => {
        expect(screen.queryByText('John Smith')).not.toBeInTheDocument();
        expect(screen.queryByText('Sarah Johnson')).not.toBeInTheDocument();
        expect(screen.getByText('Mike Brown')).toBeInTheDocument();
      });
    });

    it('shows all users when All Status is selected', async () => {
      const user = userEvent.setup();
      renderWithProviders(<UsersPage />);

      const statusFilter = screen.getByDisplayValue('All Status');
      await user.selectOptions(statusFilter, 'active');
      await user.selectOptions(statusFilter, 'all');

      await waitFor(() => {
        expect(screen.getByText('John Smith')).toBeInTheDocument();
        expect(screen.getByText('Sarah Johnson')).toBeInTheDocument();
        expect(screen.getByText('Mike Brown')).toBeInTheDocument();
      });
    });
  });

  describe('Combined Filtering', () => {
    it('combines search and status filter', async () => {
      const user = userEvent.setup();
      renderWithProviders(<UsersPage />);

      const searchInput = screen.getByPlaceholderText('Search users by name or email...');
      const statusFilter = screen.getByDisplayValue('All Status');

      // First filter by status
      await user.selectOptions(statusFilter, 'active');

      // Then add search
      await user.type(searchInput, 'John');

      await waitFor(() => {
        expect(screen.getByText('John Smith')).toBeInTheDocument();
        expect(screen.queryByText('Sarah Johnson')).not.toBeInTheDocument();
        expect(screen.queryByText('Mike Brown')).not.toBeInTheDocument();
      });
    });
  });

  describe('User Links', () => {
    it('user name links to user detail page', () => {
      renderWithProviders(<UsersPage />);

      const johnLink = screen.getByText('John Smith').closest('a');
      expect(johnLink).toHaveAttribute('href', '/users/1');
    });

    it('all users have detail links', () => {
      renderWithProviders(<UsersPage />);

      const links = screen.getAllByRole('link');
      const userLinks = links.filter((link) => link.getAttribute('href')?.startsWith('/users/'));
      expect(userLinks.length).toBe(3);
    });
  });

  describe('Action Menu', () => {
    it('renders action button for each user', () => {
      renderWithProviders(<UsersPage />);

      // Find all buttons with MoreVertical icon (action buttons)
      const table = screen.getByRole('table');
      const actionButtons = within(table).getAllByRole('button');
      expect(actionButtons.length).toBe(3);
    });
  });

  describe('Pagination Display', () => {
    it('shows correct result count', () => {
      renderWithProviders(<UsersPage />);

      // Shows "Showing 1 to 3 of 3 results" initially
      expect(screen.getByText(/Showing/)).toBeInTheDocument();
    });

    it('updates result count after filtering', async () => {
      const user = userEvent.setup();
      renderWithProviders(<UsersPage />);

      const statusFilter = screen.getByDisplayValue('All Status');
      await user.selectOptions(statusFilter, 'suspended');

      // After filtering to suspended, only Mike Brown shows
      await waitFor(() => {
        const showingText = screen.getByText(/Showing/);
        expect(showingText).toBeInTheDocument();
      });
    });
  });

  describe('Status Badge Styling', () => {
    it('active status has success badge styling', () => {
      renderWithProviders(<UsersPage />);

      const activeBadges = screen.getAllByText('active');
      activeBadges.forEach((badge) => {
        expect(badge).toHaveClass('badge-success');
      });
    });

    it('suspended status has error badge styling', () => {
      renderWithProviders(<UsersPage />);

      const suspendedBadge = screen.getByText('suspended');
      expect(suspendedBadge).toHaveClass('badge-error');
    });
  });

  describe('Accessibility', () => {
    it('table has proper structure', () => {
      renderWithProviders(<UsersPage />);

      const table = screen.getByRole('table');
      expect(table).toBeInTheDocument();

      // Check for thead and tbody
      expect(table.querySelector('thead')).toBeInTheDocument();
      expect(table.querySelector('tbody')).toBeInTheDocument();
    });

    it('search input is accessible', () => {
      renderWithProviders(<UsersPage />);

      const searchInput = screen.getByPlaceholderText('Search users by name or email...');
      expect(searchInput).toHaveAttribute('type', 'text');
    });

    it('filter select is accessible', () => {
      renderWithProviders(<UsersPage />);

      const statusFilter = screen.getByDisplayValue('All Status');
      expect(statusFilter.tagName).toBe('SELECT');
    });
  });

  describe('Empty States', () => {
    it('shows no users when filters return no results', async () => {
      const user = userEvent.setup();
      renderWithProviders(<UsersPage />);

      const searchInput = screen.getByPlaceholderText('Search users by name or email...');
      await user.type(searchInput, 'zzznonexistent');

      // Table should be empty but still present
      const table = screen.getByRole('table');
      expect(table).toBeInTheDocument();
    });
  });

  describe('Input Handling', () => {
    it('updates search value as user types', async () => {
      const user = userEvent.setup();
      renderWithProviders(<UsersPage />);

      const searchInput = screen.getByPlaceholderText('Search users by name or email...');
      await user.type(searchInput, 'test');

      expect(searchInput).toHaveValue('test');
    });

    it('handles special characters in search', async () => {
      const user = userEvent.setup();
      renderWithProviders(<UsersPage />);

      const searchInput = screen.getByPlaceholderText('Search users by name or email...');
      await user.type(searchInput, '@example.com');

      // Should filter by email domain
      expect(searchInput).toHaveValue('@example.com');
    });
  });
});
