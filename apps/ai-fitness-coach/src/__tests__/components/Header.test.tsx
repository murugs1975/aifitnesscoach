/**
 * Header Component Tests
 * Tests for the header component with user menu
 */

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { screen, within, waitFor } from '@testing-library/react';
import { renderWithProviders, userEvent } from '../test-utils';
import React from 'react';

// Types
interface HeaderProps {
  onMenuClick: () => void;
  userName?: string;
  userEmail?: string;
  userPhotoURL?: string | null;
  onSignOut: () => void;
  notifications?: Array<{
    id: string;
    message: string;
    type: 'info' | 'warning' | 'error';
    read: boolean;
  }>;
  onNotificationClick?: (id: string) => void;
}

// Mock Header Component
function Header({
  onMenuClick,
  userName = 'Admin User',
  userEmail = 'admin@example.com',
  userPhotoURL = null,
  onSignOut,
  notifications = [],
  onNotificationClick,
}: HeaderProps) {
  const [userMenuOpen, setUserMenuOpen] = React.useState(false);
  const [notificationsOpen, setNotificationsOpen] = React.useState(false);

  const unreadCount = notifications.filter((n) => !n.read).length;

  return (
    <header data-testid="header" role="banner">
      <div className="header-content">
        {/* Mobile menu button */}
        <button
          data-testid="mobile-menu-button"
          onClick={onMenuClick}
          aria-label="Open menu"
        >
          <span>Menu</span>
        </button>

        {/* Spacer */}
        <div className="flex-1" />

        {/* Search (optional) */}
        <div data-testid="search-container">
          <label htmlFor="header-search" className="sr-only">
            Search
          </label>
          <input
            id="header-search"
            type="search"
            placeholder="Search..."
            data-testid="search-input"
          />
        </div>

        {/* Notifications */}
        <div className="relative">
          <button
            data-testid="notifications-button"
            onClick={() => setNotificationsOpen(!notificationsOpen)}
            aria-label={`Notifications${unreadCount > 0 ? `, ${unreadCount} unread` : ''}`}
            aria-expanded={notificationsOpen}
            aria-haspopup="true"
          >
            <span>Bell</span>
            {unreadCount > 0 && (
              <span data-testid="notification-badge" aria-hidden="true">
                {unreadCount}
              </span>
            )}
          </button>

          {notificationsOpen && (
            <div
              data-testid="notifications-dropdown"
              role="menu"
              aria-label="Notifications"
            >
              <div className="header">
                <h3>Notifications</h3>
              </div>
              {notifications.length === 0 ? (
                <p data-testid="no-notifications">No notifications</p>
              ) : (
                <ul role="list">
                  {notifications.map((notification) => (
                    <li
                      key={notification.id}
                      data-testid={`notification-${notification.id}`}
                      className={notification.read ? 'read' : 'unread'}
                      onClick={() => onNotificationClick?.(notification.id)}
                      role="menuitem"
                    >
                      <span className={`type-${notification.type}`}>
                        {notification.type}
                      </span>
                      <p>{notification.message}</p>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          )}
        </div>

        {/* User Menu */}
        <div className="relative">
          <button
            data-testid="user-menu-button"
            onClick={() => setUserMenuOpen(!userMenuOpen)}
            aria-expanded={userMenuOpen}
            aria-haspopup="true"
            aria-label="User menu"
          >
            {userPhotoURL ? (
              <img
                src={userPhotoURL}
                alt={userName}
                data-testid="user-avatar-image"
              />
            ) : (
              <div data-testid="user-avatar-placeholder">
                <span>{userName[0]}</span>
              </div>
            )}
          </button>

          {userMenuOpen && (
            <div data-testid="user-dropdown" role="menu">
              <div className="user-info">
                <p data-testid="dropdown-user-name">{userName}</p>
                <p data-testid="dropdown-user-email">{userEmail}</p>
              </div>
              <div role="separator" />
              <a
                href="/profile"
                role="menuitem"
                data-testid="profile-link"
              >
                Profile
              </a>
              <a
                href="/settings"
                role="menuitem"
                data-testid="settings-link"
              >
                Settings
              </a>
              <div role="separator" />
              <button
                onClick={onSignOut}
                role="menuitem"
                data-testid="sign-out-button"
              >
                Sign out
              </button>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}

describe('Header', () => {
  const mockOnMenuClick = vi.fn();
  const mockOnSignOut = vi.fn();
  const mockOnNotificationClick = vi.fn();

  const mockNotifications = [
    { id: '1', message: 'New user signed up', type: 'info' as const, read: false },
    { id: '2', message: 'System alert', type: 'warning' as const, read: false },
    { id: '3', message: 'Error occurred', type: 'error' as const, read: true },
  ];

  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe('Rendering', () => {
    it('renders header with all main elements', () => {
      renderWithProviders(
        <Header onMenuClick={mockOnMenuClick} onSignOut={mockOnSignOut} />
      );

      expect(screen.getByTestId('header')).toBeInTheDocument();
      expect(screen.getByTestId('mobile-menu-button')).toBeInTheDocument();
      expect(screen.getByTestId('notifications-button')).toBeInTheDocument();
      expect(screen.getByTestId('user-menu-button')).toBeInTheDocument();
    });

    it('renders search input', () => {
      renderWithProviders(
        <Header onMenuClick={mockOnMenuClick} onSignOut={mockOnSignOut} />
      );

      expect(screen.getByTestId('search-input')).toBeInTheDocument();
      expect(screen.getByPlaceholderText('Search...')).toBeInTheDocument();
    });

    it('renders user avatar placeholder when no photo', () => {
      renderWithProviders(
        <Header
          onMenuClick={mockOnMenuClick}
          onSignOut={mockOnSignOut}
          userName="John Doe"
        />
      );

      const placeholder = screen.getByTestId('user-avatar-placeholder');
      expect(placeholder).toBeInTheDocument();
      expect(placeholder).toHaveTextContent('J');
    });

    it('renders user avatar image when photo is provided', () => {
      renderWithProviders(
        <Header
          onMenuClick={mockOnMenuClick}
          onSignOut={mockOnSignOut}
          userName="John Doe"
          userPhotoURL="https://example.com/photo.jpg"
        />
      );

      const image = screen.getByTestId('user-avatar-image');
      expect(image).toBeInTheDocument();
      expect(image).toHaveAttribute('src', 'https://example.com/photo.jpg');
      expect(image).toHaveAttribute('alt', 'John Doe');
    });
  });

  describe('Mobile Menu', () => {
    it('calls onMenuClick when mobile menu button is clicked', async () => {
      const user = userEvent.setup();

      renderWithProviders(
        <Header onMenuClick={mockOnMenuClick} onSignOut={mockOnSignOut} />
      );

      await user.click(screen.getByTestId('mobile-menu-button'));

      expect(mockOnMenuClick).toHaveBeenCalled();
    });
  });

  describe('User Menu', () => {
    it('user menu is initially closed', () => {
      renderWithProviders(
        <Header onMenuClick={mockOnMenuClick} onSignOut={mockOnSignOut} />
      );

      expect(screen.queryByTestId('user-dropdown')).not.toBeInTheDocument();
    });

    it('opens user menu when button is clicked', async () => {
      const user = userEvent.setup();

      renderWithProviders(
        <Header onMenuClick={mockOnMenuClick} onSignOut={mockOnSignOut} />
      );

      await user.click(screen.getByTestId('user-menu-button'));

      expect(screen.getByTestId('user-dropdown')).toBeInTheDocument();
    });

    it('closes user menu when button is clicked again', async () => {
      const user = userEvent.setup();

      renderWithProviders(
        <Header onMenuClick={mockOnMenuClick} onSignOut={mockOnSignOut} />
      );

      const button = screen.getByTestId('user-menu-button');
      await user.click(button);
      expect(screen.getByTestId('user-dropdown')).toBeInTheDocument();

      await user.click(button);
      expect(screen.queryByTestId('user-dropdown')).not.toBeInTheDocument();
    });

    it('displays user name and email in dropdown', async () => {
      const user = userEvent.setup();

      renderWithProviders(
        <Header
          onMenuClick={mockOnMenuClick}
          onSignOut={mockOnSignOut}
          userName="Jane Smith"
          userEmail="jane@example.com"
        />
      );

      await user.click(screen.getByTestId('user-menu-button'));

      expect(screen.getByTestId('dropdown-user-name')).toHaveTextContent('Jane Smith');
      expect(screen.getByTestId('dropdown-user-email')).toHaveTextContent('jane@example.com');
    });

    it('shows profile and settings links', async () => {
      const user = userEvent.setup();

      renderWithProviders(
        <Header onMenuClick={mockOnMenuClick} onSignOut={mockOnSignOut} />
      );

      await user.click(screen.getByTestId('user-menu-button'));

      expect(screen.getByTestId('profile-link')).toBeInTheDocument();
      expect(screen.getByTestId('settings-link')).toBeInTheDocument();
    });

    it('calls onSignOut when sign out button is clicked', async () => {
      const user = userEvent.setup();

      renderWithProviders(
        <Header onMenuClick={mockOnMenuClick} onSignOut={mockOnSignOut} />
      );

      await user.click(screen.getByTestId('user-menu-button'));
      await user.click(screen.getByTestId('sign-out-button'));

      expect(mockOnSignOut).toHaveBeenCalled();
    });
  });

  describe('Notifications', () => {
    it('notifications dropdown is initially closed', () => {
      renderWithProviders(
        <Header
          onMenuClick={mockOnMenuClick}
          onSignOut={mockOnSignOut}
          notifications={mockNotifications}
        />
      );

      expect(screen.queryByTestId('notifications-dropdown')).not.toBeInTheDocument();
    });

    it('opens notifications dropdown when button is clicked', async () => {
      const user = userEvent.setup();

      renderWithProviders(
        <Header
          onMenuClick={mockOnMenuClick}
          onSignOut={mockOnSignOut}
          notifications={mockNotifications}
        />
      );

      await user.click(screen.getByTestId('notifications-button'));

      expect(screen.getByTestId('notifications-dropdown')).toBeInTheDocument();
    });

    it('shows notification badge with unread count', () => {
      renderWithProviders(
        <Header
          onMenuClick={mockOnMenuClick}
          onSignOut={mockOnSignOut}
          notifications={mockNotifications}
        />
      );

      const badge = screen.getByTestId('notification-badge');
      expect(badge).toBeInTheDocument();
      expect(badge).toHaveTextContent('2'); // 2 unread
    });

    it('hides notification badge when no unread notifications', () => {
      const allReadNotifications = mockNotifications.map((n) => ({ ...n, read: true }));

      renderWithProviders(
        <Header
          onMenuClick={mockOnMenuClick}
          onSignOut={mockOnSignOut}
          notifications={allReadNotifications}
        />
      );

      expect(screen.queryByTestId('notification-badge')).not.toBeInTheDocument();
    });

    it('shows empty state when no notifications', async () => {
      const user = userEvent.setup();

      renderWithProviders(
        <Header
          onMenuClick={mockOnMenuClick}
          onSignOut={mockOnSignOut}
          notifications={[]}
        />
      );

      await user.click(screen.getByTestId('notifications-button'));

      expect(screen.getByTestId('no-notifications')).toBeInTheDocument();
    });

    it('displays notification messages', async () => {
      const user = userEvent.setup();

      renderWithProviders(
        <Header
          onMenuClick={mockOnMenuClick}
          onSignOut={mockOnSignOut}
          notifications={mockNotifications}
        />
      );

      await user.click(screen.getByTestId('notifications-button'));

      expect(screen.getByText('New user signed up')).toBeInTheDocument();
      expect(screen.getByText('System alert')).toBeInTheDocument();
      expect(screen.getByText('Error occurred')).toBeInTheDocument();
    });

    it('calls onNotificationClick when notification is clicked', async () => {
      const user = userEvent.setup();

      renderWithProviders(
        <Header
          onMenuClick={mockOnMenuClick}
          onSignOut={mockOnSignOut}
          notifications={mockNotifications}
          onNotificationClick={mockOnNotificationClick}
        />
      );

      await user.click(screen.getByTestId('notifications-button'));
      await user.click(screen.getByTestId('notification-1'));

      expect(mockOnNotificationClick).toHaveBeenCalledWith('1');
    });

    it('shows different styles for read and unread notifications', async () => {
      const user = userEvent.setup();

      renderWithProviders(
        <Header
          onMenuClick={mockOnMenuClick}
          onSignOut={mockOnSignOut}
          notifications={mockNotifications}
        />
      );

      await user.click(screen.getByTestId('notifications-button'));

      expect(screen.getByTestId('notification-1')).toHaveClass('unread');
      expect(screen.getByTestId('notification-3')).toHaveClass('read');
    });
  });

  describe('Accessibility', () => {
    it('has proper role on header', () => {
      renderWithProviders(
        <Header onMenuClick={mockOnMenuClick} onSignOut={mockOnSignOut} />
      );

      expect(screen.getByRole('banner')).toBeInTheDocument();
    });

    it('has proper aria-label on mobile menu button', () => {
      renderWithProviders(
        <Header onMenuClick={mockOnMenuClick} onSignOut={mockOnSignOut} />
      );

      expect(screen.getByLabelText('Open menu')).toBeInTheDocument();
    });

    it('has proper aria-label on user menu button', () => {
      renderWithProviders(
        <Header onMenuClick={mockOnMenuClick} onSignOut={mockOnSignOut} />
      );

      expect(screen.getByLabelText('User menu')).toBeInTheDocument();
    });

    it('has proper aria-expanded on user menu button', async () => {
      const user = userEvent.setup();

      renderWithProviders(
        <Header onMenuClick={mockOnMenuClick} onSignOut={mockOnSignOut} />
      );

      const button = screen.getByTestId('user-menu-button');
      expect(button).toHaveAttribute('aria-expanded', 'false');

      await user.click(button);
      expect(button).toHaveAttribute('aria-expanded', 'true');
    });

    it('has proper aria-haspopup on menu buttons', () => {
      renderWithProviders(
        <Header onMenuClick={mockOnMenuClick} onSignOut={mockOnSignOut} />
      );

      expect(screen.getByTestId('user-menu-button')).toHaveAttribute('aria-haspopup', 'true');
      expect(screen.getByTestId('notifications-button')).toHaveAttribute('aria-haspopup', 'true');
    });

    it('includes unread count in notifications button aria-label', () => {
      renderWithProviders(
        <Header
          onMenuClick={mockOnMenuClick}
          onSignOut={mockOnSignOut}
          notifications={mockNotifications}
        />
      );

      expect(screen.getByLabelText('Notifications, 2 unread')).toBeInTheDocument();
    });

    it('notification badge is aria-hidden', () => {
      renderWithProviders(
        <Header
          onMenuClick={mockOnMenuClick}
          onSignOut={mockOnSignOut}
          notifications={mockNotifications}
        />
      );

      expect(screen.getByTestId('notification-badge')).toHaveAttribute('aria-hidden', 'true');
    });

    it('has proper role on dropdown menus', async () => {
      const user = userEvent.setup();

      renderWithProviders(
        <Header onMenuClick={mockOnMenuClick} onSignOut={mockOnSignOut} />
      );

      await user.click(screen.getByTestId('user-menu-button'));

      expect(screen.getByRole('menu')).toBeInTheDocument();
    });

    it('has proper role on menu items', async () => {
      const user = userEvent.setup();

      renderWithProviders(
        <Header onMenuClick={mockOnMenuClick} onSignOut={mockOnSignOut} />
      );

      await user.click(screen.getByTestId('user-menu-button'));

      const menuItems = screen.getAllByRole('menuitem');
      expect(menuItems.length).toBeGreaterThan(0);
    });

    it('has accessible search input with label', () => {
      renderWithProviders(
        <Header onMenuClick={mockOnMenuClick} onSignOut={mockOnSignOut} />
      );

      expect(screen.getByLabelText('Search')).toBeInTheDocument();
    });
  });

  describe('Search Functionality', () => {
    it('search input is focusable', async () => {
      const user = userEvent.setup();

      renderWithProviders(
        <Header onMenuClick={mockOnMenuClick} onSignOut={mockOnSignOut} />
      );

      const searchInput = screen.getByTestId('search-input');
      await user.click(searchInput);

      expect(searchInput).toHaveFocus();
    });

    it('accepts text input in search', async () => {
      const user = userEvent.setup();

      renderWithProviders(
        <Header onMenuClick={mockOnMenuClick} onSignOut={mockOnSignOut} />
      );

      const searchInput = screen.getByTestId('search-input');
      await user.type(searchInput, 'test search');

      expect(searchInput).toHaveValue('test search');
    });
  });
});
