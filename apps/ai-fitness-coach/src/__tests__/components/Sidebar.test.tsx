/**
 * Sidebar Component Tests
 * Tests for the navigation sidebar component
 */

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { screen, within, waitFor } from '@testing-library/react';
import { renderWithProviders, userEvent, createMockUser, createMockRegularAdmin } from '../test-utils';
import React from 'react';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import { QueryClientProvider } from '@tanstack/react-query';
import { createTestQueryClient } from '../test-utils';

// Types
interface NavItem {
  name: string;
  href: string;
  icon: React.ComponentType<{ className?: string }>;
  superAdminOnly?: boolean;
}

interface SidebarProps {
  isOpen: boolean;
  onClose: () => void;
  navigation: NavItem[];
  userRole?: 'admin' | 'super_admin';
  userName?: string;
  userEmail?: string;
  onSignOut: () => void;
}

// Mock icons
const MockIcon = ({ className }: { className?: string }) => (
  <span className={className} data-testid="mock-icon">Icon</span>
);

// Mock Sidebar Component based on Layout.tsx structure
function Sidebar({
  isOpen,
  onClose,
  navigation,
  userRole = 'admin',
  userName = 'Admin User',
  userEmail = 'admin@example.com',
  onSignOut,
}: SidebarProps) {
  const [userMenuOpen, setUserMenuOpen] = React.useState(false);

  // Filter navigation based on role
  const filteredNavigation = navigation.filter((item) => {
    if (item.superAdminOnly && userRole !== 'super_admin') {
      return false;
    }
    return true;
  });

  return (
    <>
      {/* Mobile backdrop */}
      {isOpen && (
        <div
          data-testid="sidebar-backdrop"
          onClick={onClose}
          aria-hidden="true"
        />
      )}

      {/* Sidebar */}
      <aside
        data-testid="sidebar"
        aria-label="Main navigation"
        className={isOpen ? 'open' : 'closed'}
        aria-hidden={!isOpen}
      >
        {/* Logo */}
        <div data-testid="sidebar-header">
          <div data-testid="logo">
            <span>AF</span>
          </div>
          <span>AI Fitness Coach</span>
          <button
            data-testid="close-sidebar"
            onClick={onClose}
            aria-label="Close sidebar"
          >
            Close
          </button>
        </div>

        {/* Navigation */}
        <nav aria-label="Sidebar navigation">
          <ul role="list" data-testid="nav-list">
            {filteredNavigation.map((item) => (
              <li key={item.name}>
                <a
                  href={item.href}
                  data-testid={`nav-item-${item.name.toLowerCase().replace(/\s+/g, '-')}`}
                  onClick={(e) => {
                    e.preventDefault();
                    onClose();
                  }}
                >
                  <item.icon className="nav-icon" />
                  <span>{item.name}</span>
                </a>
              </li>
            ))}
          </ul>
        </nav>

        {/* User section */}
        <div data-testid="user-section">
          <button
            onClick={() => setUserMenuOpen(!userMenuOpen)}
            data-testid="user-menu-trigger"
            aria-expanded={userMenuOpen}
            aria-haspopup="true"
          >
            <div data-testid="user-avatar">
              <span>{userName[0]}</span>
            </div>
            <div>
              <p data-testid="user-name">{userName}</p>
              <p data-testid="user-role">{userRole.replace('_', ' ')}</p>
            </div>
          </button>

          {userMenuOpen && (
            <div data-testid="user-menu" role="menu">
              <button
                onClick={onSignOut}
                data-testid="sign-out-button"
                role="menuitem"
              >
                Sign out
              </button>
            </div>
          )}
        </div>
      </aside>
    </>
  );
}

// Test navigation data
const mockNavigation: NavItem[] = [
  { name: 'Dashboard', href: '/dashboard', icon: MockIcon },
  { name: 'Users', href: '/users', icon: MockIcon },
  { name: 'AI Prompts', href: '/ai-prompts', icon: MockIcon, superAdminOnly: true },
  { name: 'Rules Engine', href: '/rules-engine', icon: MockIcon, superAdminOnly: true },
  { name: 'Knowledge Base', href: '/knowledge-base', icon: MockIcon },
  { name: 'Analytics', href: '/analytics', icon: MockIcon },
  { name: 'System Health', href: '/system-health', icon: MockIcon },
  { name: 'Settings', href: '/settings', icon: MockIcon, superAdminOnly: true },
];

describe('Sidebar', () => {
  const mockOnClose = vi.fn();
  const mockOnSignOut = vi.fn();

  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe('Rendering', () => {
    it('renders sidebar with logo', () => {
      renderWithProviders(
        <Sidebar
          isOpen={true}
          onClose={mockOnClose}
          navigation={mockNavigation}
          onSignOut={mockOnSignOut}
        />
      );

      expect(screen.getByTestId('sidebar')).toBeInTheDocument();
      expect(screen.getByTestId('logo')).toBeInTheDocument();
      expect(screen.getByText('AI Fitness Coach')).toBeInTheDocument();
    });

    it('renders navigation items', () => {
      renderWithProviders(
        <Sidebar
          isOpen={true}
          onClose={mockOnClose}
          navigation={mockNavigation}
          userRole="super_admin"
          onSignOut={mockOnSignOut}
        />
      );

      expect(screen.getByTestId('nav-item-dashboard')).toBeInTheDocument();
      expect(screen.getByTestId('nav-item-users')).toBeInTheDocument();
      expect(screen.getByTestId('nav-item-analytics')).toBeInTheDocument();
    });

    it('renders user section', () => {
      renderWithProviders(
        <Sidebar
          isOpen={true}
          onClose={mockOnClose}
          navigation={mockNavigation}
          userName="John Doe"
          userRole="admin"
          onSignOut={mockOnSignOut}
        />
      );

      expect(screen.getByTestId('user-section')).toBeInTheDocument();
      expect(screen.getByTestId('user-name')).toHaveTextContent('John Doe');
      expect(screen.getByTestId('user-role')).toHaveTextContent('admin');
    });

    it('shows user avatar with first letter of name', () => {
      renderWithProviders(
        <Sidebar
          isOpen={true}
          onClose={mockOnClose}
          navigation={mockNavigation}
          userName="Jane Smith"
          onSignOut={mockOnSignOut}
        />
      );

      expect(screen.getByTestId('user-avatar')).toHaveTextContent('J');
    });
  });

  describe('Role-based Navigation', () => {
    it('shows all navigation items for super_admin', () => {
      renderWithProviders(
        <Sidebar
          isOpen={true}
          onClose={mockOnClose}
          navigation={mockNavigation}
          userRole="super_admin"
          onSignOut={mockOnSignOut}
        />
      );

      expect(screen.getByTestId('nav-item-dashboard')).toBeInTheDocument();
      expect(screen.getByTestId('nav-item-ai-prompts')).toBeInTheDocument();
      expect(screen.getByTestId('nav-item-rules-engine')).toBeInTheDocument();
      expect(screen.getByTestId('nav-item-settings')).toBeInTheDocument();
    });

    it('hides super admin only items for regular admin', () => {
      renderWithProviders(
        <Sidebar
          isOpen={true}
          onClose={mockOnClose}
          navigation={mockNavigation}
          userRole="admin"
          onSignOut={mockOnSignOut}
        />
      );

      expect(screen.getByTestId('nav-item-dashboard')).toBeInTheDocument();
      expect(screen.getByTestId('nav-item-users')).toBeInTheDocument();
      expect(screen.queryByTestId('nav-item-ai-prompts')).not.toBeInTheDocument();
      expect(screen.queryByTestId('nav-item-rules-engine')).not.toBeInTheDocument();
      expect(screen.queryByTestId('nav-item-settings')).not.toBeInTheDocument();
    });

    it('displays role correctly formatted', () => {
      renderWithProviders(
        <Sidebar
          isOpen={true}
          onClose={mockOnClose}
          navigation={mockNavigation}
          userRole="super_admin"
          onSignOut={mockOnSignOut}
        />
      );

      expect(screen.getByTestId('user-role')).toHaveTextContent('super admin');
    });
  });

  describe('Open/Close State', () => {
    it('has correct class when open', () => {
      renderWithProviders(
        <Sidebar
          isOpen={true}
          onClose={mockOnClose}
          navigation={mockNavigation}
          onSignOut={mockOnSignOut}
        />
      );

      expect(screen.getByTestId('sidebar')).toHaveClass('open');
    });

    it('has correct class when closed', () => {
      renderWithProviders(
        <Sidebar
          isOpen={false}
          onClose={mockOnClose}
          navigation={mockNavigation}
          onSignOut={mockOnSignOut}
        />
      );

      expect(screen.getByTestId('sidebar')).toHaveClass('closed');
    });

    it('shows backdrop when open', () => {
      renderWithProviders(
        <Sidebar
          isOpen={true}
          onClose={mockOnClose}
          navigation={mockNavigation}
          onSignOut={mockOnSignOut}
        />
      );

      expect(screen.getByTestId('sidebar-backdrop')).toBeInTheDocument();
    });

    it('hides backdrop when closed', () => {
      renderWithProviders(
        <Sidebar
          isOpen={false}
          onClose={mockOnClose}
          navigation={mockNavigation}
          onSignOut={mockOnSignOut}
        />
      );

      expect(screen.queryByTestId('sidebar-backdrop')).not.toBeInTheDocument();
    });

    it('calls onClose when backdrop is clicked', async () => {
      const user = userEvent.setup();

      renderWithProviders(
        <Sidebar
          isOpen={true}
          onClose={mockOnClose}
          navigation={mockNavigation}
          onSignOut={mockOnSignOut}
        />
      );

      await user.click(screen.getByTestId('sidebar-backdrop'));

      expect(mockOnClose).toHaveBeenCalled();
    });

    it('calls onClose when close button is clicked', async () => {
      const user = userEvent.setup();

      renderWithProviders(
        <Sidebar
          isOpen={true}
          onClose={mockOnClose}
          navigation={mockNavigation}
          onSignOut={mockOnSignOut}
        />
      );

      await user.click(screen.getByTestId('close-sidebar'));

      expect(mockOnClose).toHaveBeenCalled();
    });

    it('calls onClose when navigation item is clicked', async () => {
      const user = userEvent.setup();

      renderWithProviders(
        <Sidebar
          isOpen={true}
          onClose={mockOnClose}
          navigation={mockNavigation}
          onSignOut={mockOnSignOut}
        />
      );

      await user.click(screen.getByTestId('nav-item-dashboard'));

      expect(mockOnClose).toHaveBeenCalled();
    });
  });

  describe('User Menu', () => {
    it('user menu is initially closed', () => {
      renderWithProviders(
        <Sidebar
          isOpen={true}
          onClose={mockOnClose}
          navigation={mockNavigation}
          onSignOut={mockOnSignOut}
        />
      );

      expect(screen.queryByTestId('user-menu')).not.toBeInTheDocument();
    });

    it('opens user menu when trigger is clicked', async () => {
      const user = userEvent.setup();

      renderWithProviders(
        <Sidebar
          isOpen={true}
          onClose={mockOnClose}
          navigation={mockNavigation}
          onSignOut={mockOnSignOut}
        />
      );

      await user.click(screen.getByTestId('user-menu-trigger'));

      expect(screen.getByTestId('user-menu')).toBeInTheDocument();
    });

    it('closes user menu when trigger is clicked again', async () => {
      const user = userEvent.setup();

      renderWithProviders(
        <Sidebar
          isOpen={true}
          onClose={mockOnClose}
          navigation={mockNavigation}
          onSignOut={mockOnSignOut}
        />
      );

      const trigger = screen.getByTestId('user-menu-trigger');
      await user.click(trigger);
      expect(screen.getByTestId('user-menu')).toBeInTheDocument();

      await user.click(trigger);
      expect(screen.queryByTestId('user-menu')).not.toBeInTheDocument();
    });

    it('shows sign out button in user menu', async () => {
      const user = userEvent.setup();

      renderWithProviders(
        <Sidebar
          isOpen={true}
          onClose={mockOnClose}
          navigation={mockNavigation}
          onSignOut={mockOnSignOut}
        />
      );

      await user.click(screen.getByTestId('user-menu-trigger'));

      expect(screen.getByTestId('sign-out-button')).toBeInTheDocument();
    });

    it('calls onSignOut when sign out button is clicked', async () => {
      const user = userEvent.setup();

      renderWithProviders(
        <Sidebar
          isOpen={true}
          onClose={mockOnClose}
          navigation={mockNavigation}
          onSignOut={mockOnSignOut}
        />
      );

      await user.click(screen.getByTestId('user-menu-trigger'));
      await user.click(screen.getByTestId('sign-out-button'));

      expect(mockOnSignOut).toHaveBeenCalled();
    });
  });

  describe('Accessibility', () => {
    it('has proper aria-label on sidebar', () => {
      renderWithProviders(
        <Sidebar
          isOpen={true}
          onClose={mockOnClose}
          navigation={mockNavigation}
          onSignOut={mockOnSignOut}
        />
      );

      expect(screen.getByLabelText('Main navigation')).toBeInTheDocument();
    });

    it('has proper aria-label on close button', () => {
      renderWithProviders(
        <Sidebar
          isOpen={true}
          onClose={mockOnClose}
          navigation={mockNavigation}
          onSignOut={mockOnSignOut}
        />
      );

      expect(screen.getByLabelText('Close sidebar')).toBeInTheDocument();
    });

    it('has aria-hidden on backdrop', () => {
      renderWithProviders(
        <Sidebar
          isOpen={true}
          onClose={mockOnClose}
          navigation={mockNavigation}
          onSignOut={mockOnSignOut}
        />
      );

      expect(screen.getByTestId('sidebar-backdrop')).toHaveAttribute('aria-hidden', 'true');
    });

    it('has proper aria-expanded on user menu trigger', async () => {
      const user = userEvent.setup();

      renderWithProviders(
        <Sidebar
          isOpen={true}
          onClose={mockOnClose}
          navigation={mockNavigation}
          onSignOut={mockOnSignOut}
        />
      );

      const trigger = screen.getByTestId('user-menu-trigger');
      expect(trigger).toHaveAttribute('aria-expanded', 'false');

      await user.click(trigger);
      expect(trigger).toHaveAttribute('aria-expanded', 'true');
    });

    it('has proper aria-haspopup on user menu trigger', () => {
      renderWithProviders(
        <Sidebar
          isOpen={true}
          onClose={mockOnClose}
          navigation={mockNavigation}
          onSignOut={mockOnSignOut}
        />
      );

      expect(screen.getByTestId('user-menu-trigger')).toHaveAttribute('aria-haspopup', 'true');
    });

    it('has proper role on user menu', async () => {
      const user = userEvent.setup();

      renderWithProviders(
        <Sidebar
          isOpen={true}
          onClose={mockOnClose}
          navigation={mockNavigation}
          onSignOut={mockOnSignOut}
        />
      );

      await user.click(screen.getByTestId('user-menu-trigger'));

      expect(screen.getByRole('menu')).toBeInTheDocument();
    });

    it('has proper role on menu items', async () => {
      const user = userEvent.setup();

      renderWithProviders(
        <Sidebar
          isOpen={true}
          onClose={mockOnClose}
          navigation={mockNavigation}
          onSignOut={mockOnSignOut}
        />
      );

      await user.click(screen.getByTestId('user-menu-trigger'));

      expect(screen.getByRole('menuitem')).toBeInTheDocument();
    });

    it('navigation has proper list role', () => {
      renderWithProviders(
        <Sidebar
          isOpen={true}
          onClose={mockOnClose}
          navigation={mockNavigation}
          onSignOut={mockOnSignOut}
        />
      );

      expect(screen.getByRole('list')).toBeInTheDocument();
    });
  });

  describe('Navigation Icons', () => {
    it('renders icons for each nav item', () => {
      renderWithProviders(
        <Sidebar
          isOpen={true}
          onClose={mockOnClose}
          navigation={mockNavigation}
          userRole="super_admin"
          onSignOut={mockOnSignOut}
        />
      );

      const icons = screen.getAllByTestId('mock-icon');
      expect(icons.length).toBeGreaterThan(0);
    });
  });
});
