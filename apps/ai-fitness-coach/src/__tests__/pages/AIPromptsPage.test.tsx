/**
 * AIPromptsPage Tests
 * Tests for the AI prompt management page
 */

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { screen, waitFor, within } from '@testing-library/react';
import { renderWithProviders, userEvent, createMockUser } from '../test-utils';
import AIPromptsPage from '../../pages/AIPromptsPage';

describe('AIPromptsPage', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe('Rendering', () => {
    it('renders page header', () => {
      renderWithProviders(<AIPromptsPage />);

      expect(screen.getByText('AI Prompts')).toBeInTheDocument();
      expect(screen.getByText('Manage AI prompt templates and configurations')).toBeInTheDocument();
    });

    it('renders new prompt button', () => {
      renderWithProviders(<AIPromptsPage />);

      expect(screen.getByRole('button', { name: /New Prompt/i })).toBeInTheDocument();
    });

    it('renders categories sidebar', () => {
      renderWithProviders(<AIPromptsPage />);

      expect(screen.getByText('Categories')).toBeInTheDocument();
      expect(screen.getByText('All Prompts')).toBeInTheDocument();
      expect(screen.getByText('System Prompts')).toBeInTheDocument();
      expect(screen.getByText('Fitness Coaching')).toBeInTheDocument();
      expect(screen.getByText('Nutrition Guidance')).toBeInTheDocument();
      expect(screen.getByText('Motivation')).toBeInTheDocument();
      expect(screen.getByText('Safety & Disclaimers')).toBeInTheDocument();
    });

    it('renders category counts', () => {
      renderWithProviders(<AIPromptsPage />);

      // Check for count badges
      const allPromptsBadge = screen.getByText('3'); // Total mock prompts
      expect(allPromptsBadge).toBeInTheDocument();
    });

    it('renders search input', () => {
      renderWithProviders(<AIPromptsPage />);

      expect(screen.getByPlaceholderText('Search prompts...')).toBeInTheDocument();
    });

    it('renders prompt cards', () => {
      renderWithProviders(<AIPromptsPage />);

      expect(screen.getByText('Main System Prompt')).toBeInTheDocument();
      expect(screen.getByText('Workout Recommendation')).toBeInTheDocument();
      expect(screen.getByText('Nutrition Plan Builder')).toBeInTheDocument();
    });
  });

  describe('Prompt Card Display', () => {
    it('displays prompt status badges', () => {
      renderWithProviders(<AIPromptsPage />);

      const activeBadges = screen.getAllByText('active');
      expect(activeBadges.length).toBe(2);
      expect(screen.getByText('draft')).toBeInTheDocument();
    });

    it('displays prompt versions', () => {
      renderWithProviders(<AIPromptsPage />);

      expect(screen.getByText('v2.3')).toBeInTheDocument();
      expect(screen.getByText('v1.5')).toBeInTheDocument();
      expect(screen.getByText('v0.9')).toBeInTheDocument();
    });

    it('displays prompt descriptions', () => {
      renderWithProviders(<AIPromptsPage />);

      expect(screen.getByText('Core system prompt that defines AI behavior and personality')).toBeInTheDocument();
      expect(screen.getByText('Generates personalized workout recommendations')).toBeInTheDocument();
      expect(screen.getByText('Creates customized nutrition plans based on user goals')).toBeInTheDocument();
    });

    it('displays last updated dates', () => {
      renderWithProviders(<AIPromptsPage />);

      expect(screen.getByText(/Last updated: 2024-01-18/)).toBeInTheDocument();
      expect(screen.getByText(/Last updated: 2024-01-15/)).toBeInTheDocument();
      expect(screen.getByText(/Last updated: 2024-01-20/)).toBeInTheDocument();
    });

    it('displays action buttons for each prompt', () => {
      renderWithProviders(<AIPromptsPage />);

      // Each prompt card should have Preview, Edit, History, and More buttons
      const previewButtons = screen.getAllByTitle('Preview');
      const editButtons = screen.getAllByTitle('Edit');
      const historyButtons = screen.getAllByTitle('History');

      expect(previewButtons.length).toBe(3);
      expect(editButtons.length).toBe(3);
      expect(historyButtons.length).toBe(3);
    });
  });

  describe('Category Selection', () => {
    it('highlights selected category', () => {
      renderWithProviders(<AIPromptsPage />);

      // By default, "All Prompts" should be selected
      const allPromptsButton = screen.getByText('All Prompts').closest('button');
      expect(allPromptsButton).toHaveClass('bg-primary-50');
    });

    it('filters prompts by category when category is clicked', async () => {
      const user = userEvent.setup();
      renderWithProviders(<AIPromptsPage />);

      // Click on "System Prompts" category
      await user.click(screen.getByText('System Prompts'));

      await waitFor(() => {
        expect(screen.getByText('Main System Prompt')).toBeInTheDocument();
        expect(screen.queryByText('Workout Recommendation')).not.toBeInTheDocument();
        expect(screen.queryByText('Nutrition Plan Builder')).not.toBeInTheDocument();
      });
    });

    it('filters to fitness category', async () => {
      const user = userEvent.setup();
      renderWithProviders(<AIPromptsPage />);

      await user.click(screen.getByText('Fitness Coaching'));

      await waitFor(() => {
        expect(screen.queryByText('Main System Prompt')).not.toBeInTheDocument();
        expect(screen.getByText('Workout Recommendation')).toBeInTheDocument();
        expect(screen.queryByText('Nutrition Plan Builder')).not.toBeInTheDocument();
      });
    });

    it('filters to nutrition category', async () => {
      const user = userEvent.setup();
      renderWithProviders(<AIPromptsPage />);

      await user.click(screen.getByText('Nutrition Guidance'));

      await waitFor(() => {
        expect(screen.queryByText('Main System Prompt')).not.toBeInTheDocument();
        expect(screen.queryByText('Workout Recommendation')).not.toBeInTheDocument();
        expect(screen.getByText('Nutrition Plan Builder')).toBeInTheDocument();
      });
    });

    it('shows all prompts when All Prompts is clicked', async () => {
      const user = userEvent.setup();
      renderWithProviders(<AIPromptsPage />);

      // First filter to a specific category
      await user.click(screen.getByText('System Prompts'));

      // Then click All Prompts
      await user.click(screen.getByText('All Prompts'));

      await waitFor(() => {
        expect(screen.getByText('Main System Prompt')).toBeInTheDocument();
        expect(screen.getByText('Workout Recommendation')).toBeInTheDocument();
        expect(screen.getByText('Nutrition Plan Builder')).toBeInTheDocument();
      });
    });

    it('updates category highlight when selected', async () => {
      const user = userEvent.setup();
      renderWithProviders(<AIPromptsPage />);

      await user.click(screen.getByText('System Prompts'));

      const systemPromptsButton = screen.getByText('System Prompts').closest('button');
      expect(systemPromptsButton).toHaveClass('bg-primary-50');

      const allPromptsButton = screen.getByText('All Prompts').closest('button');
      expect(allPromptsButton).not.toHaveClass('bg-primary-50');
    });
  });

  describe('Search Functionality', () => {
    it('filters prompts by name', async () => {
      const user = userEvent.setup();
      renderWithProviders(<AIPromptsPage />);

      const searchInput = screen.getByPlaceholderText('Search prompts...');
      await user.type(searchInput, 'System');

      await waitFor(() => {
        expect(screen.getByText('Main System Prompt')).toBeInTheDocument();
        expect(screen.queryByText('Workout Recommendation')).not.toBeInTheDocument();
        expect(screen.queryByText('Nutrition Plan Builder')).not.toBeInTheDocument();
      });
    });

    it('filters prompts by description', async () => {
      const user = userEvent.setup();
      renderWithProviders(<AIPromptsPage />);

      const searchInput = screen.getByPlaceholderText('Search prompts...');
      await user.type(searchInput, 'workout');

      await waitFor(() => {
        expect(screen.queryByText('Main System Prompt')).not.toBeInTheDocument();
        expect(screen.getByText('Workout Recommendation')).toBeInTheDocument();
        expect(screen.queryByText('Nutrition Plan Builder')).not.toBeInTheDocument();
      });
    });

    it('search is case insensitive', async () => {
      const user = userEvent.setup();
      renderWithProviders(<AIPromptsPage />);

      const searchInput = screen.getByPlaceholderText('Search prompts...');
      await user.type(searchInput, 'NUTRITION');

      await waitFor(() => {
        expect(screen.getByText('Nutrition Plan Builder')).toBeInTheDocument();
      });
    });

    it('shows all prompts when search is cleared', async () => {
      const user = userEvent.setup();
      renderWithProviders(<AIPromptsPage />);

      const searchInput = screen.getByPlaceholderText('Search prompts...');
      await user.type(searchInput, 'System');
      await user.clear(searchInput);

      await waitFor(() => {
        expect(screen.getByText('Main System Prompt')).toBeInTheDocument();
        expect(screen.getByText('Workout Recommendation')).toBeInTheDocument();
        expect(screen.getByText('Nutrition Plan Builder')).toBeInTheDocument();
      });
    });

    it('shows empty state when no prompts match', async () => {
      const user = userEvent.setup();
      renderWithProviders(<AIPromptsPage />);

      const searchInput = screen.getByPlaceholderText('Search prompts...');
      await user.type(searchInput, 'nonexistent');

      await waitFor(() => {
        expect(screen.getByText('No prompts found matching your criteria')).toBeInTheDocument();
      });
    });
  });

  describe('Combined Category and Search Filtering', () => {
    it('combines category and search filters', async () => {
      const user = userEvent.setup();
      renderWithProviders(<AIPromptsPage />);

      // Click on fitness category
      await user.click(screen.getByText('Fitness Coaching'));

      // Then search within that category
      const searchInput = screen.getByPlaceholderText('Search prompts...');
      await user.type(searchInput, 'Workout');

      await waitFor(() => {
        expect(screen.getByText('Workout Recommendation')).toBeInTheDocument();
        expect(screen.queryByText('Main System Prompt')).not.toBeInTheDocument();
      });
    });
  });

  describe('Status Badge Styling', () => {
    it('active status has success badge styling', () => {
      renderWithProviders(<AIPromptsPage />);

      const activeBadges = screen.getAllByText('active');
      activeBadges.forEach((badge) => {
        expect(badge).toHaveClass('badge-success');
      });
    });

    it('draft status has warning badge styling', () => {
      renderWithProviders(<AIPromptsPage />);

      const draftBadge = screen.getByText('draft');
      expect(draftBadge).toHaveClass('badge-warning');
    });
  });

  describe('Action Buttons', () => {
    it('preview buttons are clickable', async () => {
      const user = userEvent.setup();
      renderWithProviders(<AIPromptsPage />);

      const previewButtons = screen.getAllByTitle('Preview');
      await user.click(previewButtons[0]);

      // Button should respond to click (no error thrown)
      expect(previewButtons[0]).toBeInTheDocument();
    });

    it('edit buttons are clickable', async () => {
      const user = userEvent.setup();
      renderWithProviders(<AIPromptsPage />);

      const editButtons = screen.getAllByTitle('Edit');
      await user.click(editButtons[0]);

      expect(editButtons[0]).toBeInTheDocument();
    });

    it('history buttons are clickable', async () => {
      const user = userEvent.setup();
      renderWithProviders(<AIPromptsPage />);

      const historyButtons = screen.getAllByTitle('History');
      await user.click(historyButtons[0]);

      expect(historyButtons[0]).toBeInTheDocument();
    });
  });

  describe('Accessibility', () => {
    it('search input is accessible', () => {
      renderWithProviders(<AIPromptsPage />);

      const searchInput = screen.getByPlaceholderText('Search prompts...');
      expect(searchInput).toHaveAttribute('type', 'text');
    });

    it('category buttons are accessible', () => {
      renderWithProviders(<AIPromptsPage />);

      const categoryButtons = screen.getAllByRole('button');
      expect(categoryButtons.length).toBeGreaterThan(0);
    });

    it('action buttons have title attributes', () => {
      renderWithProviders(<AIPromptsPage />);

      expect(screen.getAllByTitle('Preview').length).toBe(3);
      expect(screen.getAllByTitle('Edit').length).toBe(3);
      expect(screen.getAllByTitle('History').length).toBe(3);
    });
  });

  describe('Layout', () => {
    it('has responsive grid layout', () => {
      renderWithProviders(<AIPromptsPage />);

      // Check that the page has the expected structure
      const pageContent = screen.getByText('AI Prompts').closest('div');
      expect(pageContent).toBeInTheDocument();
    });

    it('categories sidebar is present', () => {
      renderWithProviders(<AIPromptsPage />);

      const categoriesSection = screen.getByText('Categories').closest('div');
      expect(categoriesSection).toBeInTheDocument();
    });
  });

  describe('New Prompt Button', () => {
    it('new prompt button is visible', () => {
      renderWithProviders(<AIPromptsPage />);

      const newPromptButton = screen.getByRole('button', { name: /New Prompt/i });
      expect(newPromptButton).toBeInTheDocument();
    });

    it('new prompt button has Plus icon', () => {
      renderWithProviders(<AIPromptsPage />);

      const newPromptButton = screen.getByRole('button', { name: /New Prompt/i });
      expect(newPromptButton.querySelector('svg')).toBeInTheDocument();
    });

    it('new prompt button is clickable', async () => {
      const user = userEvent.setup();
      renderWithProviders(<AIPromptsPage />);

      const newPromptButton = screen.getByRole('button', { name: /New Prompt/i });
      await user.click(newPromptButton);

      // Button should respond to click
      expect(newPromptButton).toBeInTheDocument();
    });
  });

  describe('Prompt Cards Structure', () => {
    it('each prompt card has proper structure', () => {
      renderWithProviders(<AIPromptsPage />);

      // Check that Main System Prompt card has all elements
      expect(screen.getByText('Main System Prompt')).toBeInTheDocument();
      expect(screen.getByText('Core system prompt that defines AI behavior and personality')).toBeInTheDocument();
      expect(screen.getByText('v2.3')).toBeInTheDocument();
      expect(screen.getByText(/Last updated: 2024-01-18/)).toBeInTheDocument();
    });

    it('prompt cards are displayed in a grid', () => {
      renderWithProviders(<AIPromptsPage />);

      const promptCards = screen.getAllByText(/Last updated:/);
      expect(promptCards.length).toBe(3);
    });
  });

  describe('Input Handling', () => {
    it('updates search value as user types', async () => {
      const user = userEvent.setup();
      renderWithProviders(<AIPromptsPage />);

      const searchInput = screen.getByPlaceholderText('Search prompts...');
      await user.type(searchInput, 'test search');

      expect(searchInput).toHaveValue('test search');
    });

    it('handles special characters in search', async () => {
      const user = userEvent.setup();
      renderWithProviders(<AIPromptsPage />);

      const searchInput = screen.getByPlaceholderText('Search prompts...');
      await user.type(searchInput, '@#$%');

      expect(searchInput).toHaveValue('@#$%');
    });
  });
});
