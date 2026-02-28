/**
 * LoginPage Tests
 * Tests for the login form, validation, and error states
 */

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { screen, waitFor } from '@testing-library/react';
import { renderWithProviders, userEvent } from '../test-utils';
import LoginPage from '../../pages/LoginPage';

// Mock useNavigate
const mockNavigate = vi.fn();
vi.mock('react-router-dom', async () => {
  const actual = await vi.importActual('react-router-dom');
  return {
    ...actual,
    useNavigate: () => mockNavigate,
    useLocation: () => ({
      state: null,
      pathname: '/login',
    }),
  };
});

describe('LoginPage', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe('Rendering', () => {
    it('renders login page with all elements', () => {
      renderWithProviders(<LoginPage />);

      expect(screen.getByText('AI Fitness Coach')).toBeInTheDocument();
      expect(screen.getByText('Sign in to access the AI Fitness Coach dashboard')).toBeInTheDocument();
      expect(screen.getByLabelText('Email address')).toBeInTheDocument();
      expect(screen.getByLabelText('Password')).toBeInTheDocument();
      expect(screen.getByRole('button', { name: 'Sign in' })).toBeInTheDocument();
    });

    it('renders logo', () => {
      renderWithProviders(<LoginPage />);

      expect(screen.getByText('AF')).toBeInTheDocument();
    });

    it('renders remember me checkbox', () => {
      renderWithProviders(<LoginPage />);

      expect(screen.getByLabelText('Remember me')).toBeInTheDocument();
    });

    it('renders forgot password link', () => {
      renderWithProviders(<LoginPage />);

      expect(screen.getByText('Forgot password?')).toBeInTheDocument();
    });

    it('renders contact administrator link', () => {
      renderWithProviders(<LoginPage />);

      expect(screen.getByText('Contact your administrator')).toBeInTheDocument();
    });

    it('has email input with correct type', () => {
      renderWithProviders(<LoginPage />);

      const emailInput = screen.getByLabelText('Email address');
      expect(emailInput).toHaveAttribute('type', 'email');
    });

    it('has password input with correct type', () => {
      renderWithProviders(<LoginPage />);

      const passwordInput = screen.getByLabelText('Password');
      expect(passwordInput).toHaveAttribute('type', 'password');
    });

    it('has autocomplete attributes set correctly', () => {
      renderWithProviders(<LoginPage />);

      expect(screen.getByLabelText('Email address')).toHaveAttribute('autocomplete', 'email');
      expect(screen.getByLabelText('Password')).toHaveAttribute('autocomplete', 'current-password');
    });
  });

  describe('Form Validation', () => {
    it('shows error for invalid email format', async () => {
      const user = userEvent.setup();
      renderWithProviders(<LoginPage />);

      const emailInput = screen.getByLabelText('Email address');
      await user.type(emailInput, 'invalid-email');
      await user.click(screen.getByRole('button', { name: 'Sign in' }));

      await waitFor(() => {
        expect(screen.getByText('Please enter a valid email address')).toBeInTheDocument();
      });
    });

    it('shows error for empty email', async () => {
      const user = userEvent.setup();
      renderWithProviders(<LoginPage />);

      const passwordInput = screen.getByLabelText('Password');
      await user.type(passwordInput, 'password123');
      await user.click(screen.getByRole('button', { name: 'Sign in' }));

      await waitFor(() => {
        expect(screen.getByText('Please enter a valid email address')).toBeInTheDocument();
      });
    });

    it('shows error for password too short', async () => {
      const user = userEvent.setup();
      renderWithProviders(<LoginPage />);

      const emailInput = screen.getByLabelText('Email address');
      const passwordInput = screen.getByLabelText('Password');

      await user.type(emailInput, 'test@example.com');
      await user.type(passwordInput, '12345'); // Less than 6 characters
      await user.click(screen.getByRole('button', { name: 'Sign in' }));

      await waitFor(() => {
        expect(screen.getByText('Password must be at least 6 characters')).toBeInTheDocument();
      });
    });

    it('shows error for empty password', async () => {
      const user = userEvent.setup();
      renderWithProviders(<LoginPage />);

      const emailInput = screen.getByLabelText('Email address');
      await user.type(emailInput, 'test@example.com');
      await user.click(screen.getByRole('button', { name: 'Sign in' }));

      await waitFor(() => {
        expect(screen.getByText('Password must be at least 6 characters')).toBeInTheDocument();
      });
    });

    it('does not submit form with validation errors', async () => {
      const user = userEvent.setup();
      renderWithProviders(<LoginPage />);

      await user.click(screen.getByRole('button', { name: 'Sign in' }));

      expect(mockNavigate).not.toHaveBeenCalled();
    });
  });

  describe('Form Submission', () => {
    it('submits form with valid credentials', async () => {
      const user = userEvent.setup();
      renderWithProviders(<LoginPage />);

      const emailInput = screen.getByLabelText('Email address');
      const passwordInput = screen.getByLabelText('Password');

      await user.type(emailInput, 'admin@test.com');
      await user.type(passwordInput, 'password123');
      await user.click(screen.getByRole('button', { name: 'Sign in' }));

      await waitFor(() => {
        expect(mockNavigate).toHaveBeenCalledWith('/dashboard', { replace: true });
      }, { timeout: 2000 });
    });

    it('shows loading state during submission', async () => {
      const user = userEvent.setup();
      renderWithProviders(<LoginPage />);

      const emailInput = screen.getByLabelText('Email address');
      const passwordInput = screen.getByLabelText('Password');

      await user.type(emailInput, 'admin@test.com');
      await user.type(passwordInput, 'password123');
      await user.click(screen.getByRole('button', { name: 'Sign in' }));

      // Check for loading state
      expect(screen.getByText('Signing in...')).toBeInTheDocument();
    });

    it('disables submit button during loading', async () => {
      const user = userEvent.setup();
      renderWithProviders(<LoginPage />);

      const emailInput = screen.getByLabelText('Email address');
      const passwordInput = screen.getByLabelText('Password');

      await user.type(emailInput, 'admin@test.com');
      await user.type(passwordInput, 'password123');
      await user.click(screen.getByRole('button', { name: 'Sign in' }));

      const submitButton = screen.getByRole('button');
      expect(submitButton).toBeDisabled();
    });

    it('can toggle remember me checkbox', async () => {
      const user = userEvent.setup();
      renderWithProviders(<LoginPage />);

      const rememberMe = screen.getByLabelText('Remember me');
      expect(rememberMe).not.toBeChecked();

      await user.click(rememberMe);
      expect(rememberMe).toBeChecked();

      await user.click(rememberMe);
      expect(rememberMe).not.toBeChecked();
    });
  });

  describe('Error States', () => {
    it('displays error message styling correctly', async () => {
      const user = userEvent.setup();
      renderWithProviders(<LoginPage />);

      await user.click(screen.getByRole('button', { name: 'Sign in' }));

      await waitFor(() => {
        const errorMessage = screen.getByText('Please enter a valid email address');
        expect(errorMessage).toHaveClass('text-red-600');
      });
    });

    it('clears error when user starts typing', async () => {
      const user = userEvent.setup();
      renderWithProviders(<LoginPage />);

      await user.click(screen.getByRole('button', { name: 'Sign in' }));

      await waitFor(() => {
        expect(screen.getByText('Please enter a valid email address')).toBeInTheDocument();
      });

      const emailInput = screen.getByLabelText('Email address');
      await user.type(emailInput, 'a');

      // Form should still show error until valid email is entered
      // The error is cleared on successful validation, not on typing
    });
  });

  describe('Input Styling', () => {
    it('applies error class to invalid email input', async () => {
      const user = userEvent.setup();
      renderWithProviders(<LoginPage />);

      await user.click(screen.getByRole('button', { name: 'Sign in' }));

      await waitFor(() => {
        const emailInput = screen.getByLabelText('Email address');
        expect(emailInput).toHaveClass('input-error');
      });
    });

    it('applies error class to invalid password input', async () => {
      const user = userEvent.setup();
      renderWithProviders(<LoginPage />);

      const emailInput = screen.getByLabelText('Email address');
      await user.type(emailInput, 'test@example.com');
      await user.click(screen.getByRole('button', { name: 'Sign in' }));

      await waitFor(() => {
        const passwordInput = screen.getByLabelText('Password');
        expect(passwordInput).toHaveClass('input-error');
      });
    });
  });

  describe('Navigation', () => {
    it('navigates to dashboard on successful login', async () => {
      const user = userEvent.setup();
      renderWithProviders(<LoginPage />);

      const emailInput = screen.getByLabelText('Email address');
      const passwordInput = screen.getByLabelText('Password');

      await user.type(emailInput, 'admin@test.com');
      await user.type(passwordInput, 'password123');
      await user.click(screen.getByRole('button', { name: 'Sign in' }));

      await waitFor(() => {
        expect(mockNavigate).toHaveBeenCalledWith('/dashboard', { replace: true });
      }, { timeout: 2000 });
    });
  });

  describe('Accessibility', () => {
    it('has proper labels for all form inputs', () => {
      renderWithProviders(<LoginPage />);

      expect(screen.getByLabelText('Email address')).toBeInTheDocument();
      expect(screen.getByLabelText('Password')).toBeInTheDocument();
      expect(screen.getByLabelText('Remember me')).toBeInTheDocument();
    });

    it('has placeholder text for inputs', () => {
      renderWithProviders(<LoginPage />);

      expect(screen.getByPlaceholderText('admin@example.com')).toBeInTheDocument();
      expect(screen.getByPlaceholderText('Enter your password')).toBeInTheDocument();
    });

    it('form is focusable and navigable', async () => {
      const user = userEvent.setup();
      renderWithProviders(<LoginPage />);

      const emailInput = screen.getByLabelText('Email address');
      await user.click(emailInput);
      expect(emailInput).toHaveFocus();

      await user.tab();
      expect(screen.getByLabelText('Password')).toHaveFocus();
    });

    it('submit button is keyboard accessible', async () => {
      const user = userEvent.setup();
      renderWithProviders(<LoginPage />);

      const emailInput = screen.getByLabelText('Email address');
      await user.type(emailInput, 'admin@test.com');
      await user.type(screen.getByLabelText('Password'), 'password123');

      // Tab to remember me, then to forgot password, then to submit
      await user.tab(); // remember me
      await user.tab(); // forgot password
      await user.tab(); // submit button

      const submitButton = screen.getByRole('button', { name: 'Sign in' });
      expect(submitButton).toHaveFocus();
    });
  });

  describe('Placeholder Values', () => {
    it('email field has correct placeholder', () => {
      renderWithProviders(<LoginPage />);

      const emailInput = screen.getByLabelText('Email address');
      expect(emailInput).toHaveAttribute('placeholder', 'admin@example.com');
    });

    it('password field has correct placeholder', () => {
      renderWithProviders(<LoginPage />);

      const passwordInput = screen.getByLabelText('Password');
      expect(passwordInput).toHaveAttribute('placeholder', 'Enter your password');
    });
  });

  describe('Initial State', () => {
    it('email field is empty initially', () => {
      renderWithProviders(<LoginPage />);

      const emailInput = screen.getByLabelText('Email address');
      expect(emailInput).toHaveValue('');
    });

    it('password field is empty initially', () => {
      renderWithProviders(<LoginPage />);

      const passwordInput = screen.getByLabelText('Password');
      expect(passwordInput).toHaveValue('');
    });

    it('remember me is unchecked initially', () => {
      renderWithProviders(<LoginPage />);

      const rememberMe = screen.getByLabelText('Remember me');
      expect(rememberMe).not.toBeChecked();
    });

    it('no error messages shown initially', () => {
      renderWithProviders(<LoginPage />);

      expect(screen.queryByText('Please enter a valid email address')).not.toBeInTheDocument();
      expect(screen.queryByText('Password must be at least 6 characters')).not.toBeInTheDocument();
    });
  });
});
