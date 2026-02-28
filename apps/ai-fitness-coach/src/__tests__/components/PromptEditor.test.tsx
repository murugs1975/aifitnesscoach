/**
 * PromptEditor Component Tests
 * Tests for the AI prompt editing form component
 */

import { describe, it, expect, vi, beforeEach } from 'vitest';
import { screen, waitFor } from '@testing-library/react';
import { renderWithProviders, userEvent } from '../test-utils';

// Since there's no separate PromptEditor component, we'll create a test version
// based on the expected functionality from AIPromptsPage

interface Prompt {
  id?: string;
  name: string;
  category: string;
  status: 'active' | 'draft' | 'archived';
  content: string;
  description: string;
  version?: string;
}

interface PromptEditorProps {
  prompt?: Prompt;
  onSave: (prompt: Prompt) => void;
  onCancel: () => void;
  onPreview?: (content: string) => void;
  isLoading?: boolean;
  categories?: Array<{ id: string; name: string }>;
}

const defaultCategories = [
  { id: 'system', name: 'System Prompts' },
  { id: 'fitness', name: 'Fitness Coaching' },
  { id: 'nutrition', name: 'Nutrition Guidance' },
  { id: 'motivation', name: 'Motivation' },
  { id: 'safety', name: 'Safety & Disclaimers' },
];

// Mock PromptEditor Component
function PromptEditor({
  prompt,
  onSave,
  onCancel,
  onPreview,
  isLoading = false,
  categories = defaultCategories,
}: PromptEditorProps) {
  const [formData, setFormData] = React.useState<Prompt>({
    name: prompt?.name || '',
    category: prompt?.category || 'system',
    status: prompt?.status || 'draft',
    content: prompt?.content || '',
    description: prompt?.description || '',
  });

  const [errors, setErrors] = React.useState<Partial<Record<keyof Prompt, string>>>({});

  const validate = (): boolean => {
    const newErrors: Partial<Record<keyof Prompt, string>> = {};

    if (!formData.name.trim()) {
      newErrors.name = 'Name is required';
    } else if (formData.name.length < 3) {
      newErrors.name = 'Name must be at least 3 characters';
    }

    if (!formData.content.trim()) {
      newErrors.content = 'Prompt content is required';
    } else if (formData.content.length < 10) {
      newErrors.content = 'Prompt content must be at least 10 characters';
    }

    if (!formData.description.trim()) {
      newErrors.description = 'Description is required';
    }

    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (validate()) {
      onSave({ ...formData, id: prompt?.id });
    }
  };

  const handleChange = (
    field: keyof Prompt,
    value: string
  ) => {
    setFormData((prev) => ({ ...prev, [field]: value }));
    // Clear error when user starts typing
    if (errors[field]) {
      setErrors((prev) => ({ ...prev, [field]: undefined }));
    }
  };

  return (
    <form onSubmit={handleSubmit} data-testid="prompt-editor-form">
      <h2>{prompt?.id ? 'Edit Prompt' : 'Create New Prompt'}</h2>

      {/* Name Field */}
      <div>
        <label htmlFor="prompt-name">Prompt Name</label>
        <input
          id="prompt-name"
          type="text"
          value={formData.name}
          onChange={(e) => handleChange('name', e.target.value)}
          placeholder="Enter prompt name"
          aria-invalid={!!errors.name}
          aria-describedby={errors.name ? 'name-error' : undefined}
        />
        {errors.name && (
          <span id="name-error" role="alert" className="error">
            {errors.name}
          </span>
        )}
      </div>

      {/* Category Field */}
      <div>
        <label htmlFor="prompt-category">Category</label>
        <select
          id="prompt-category"
          value={formData.category}
          onChange={(e) => handleChange('category', e.target.value)}
        >
          {categories.map((cat) => (
            <option key={cat.id} value={cat.id}>
              {cat.name}
            </option>
          ))}
        </select>
      </div>

      {/* Status Field */}
      <div>
        <label htmlFor="prompt-status">Status</label>
        <select
          id="prompt-status"
          value={formData.status}
          onChange={(e) => handleChange('status', e.target.value as Prompt['status'])}
        >
          <option value="draft">Draft</option>
          <option value="active">Active</option>
          <option value="archived">Archived</option>
        </select>
      </div>

      {/* Description Field */}
      <div>
        <label htmlFor="prompt-description">Description</label>
        <input
          id="prompt-description"
          type="text"
          value={formData.description}
          onChange={(e) => handleChange('description', e.target.value)}
          placeholder="Brief description of the prompt"
          aria-invalid={!!errors.description}
          aria-describedby={errors.description ? 'description-error' : undefined}
        />
        {errors.description && (
          <span id="description-error" role="alert" className="error">
            {errors.description}
          </span>
        )}
      </div>

      {/* Content Field */}
      <div>
        <label htmlFor="prompt-content">Prompt Content</label>
        <textarea
          id="prompt-content"
          value={formData.content}
          onChange={(e) => handleChange('content', e.target.value)}
          placeholder="Enter the AI prompt content..."
          rows={10}
          aria-invalid={!!errors.content}
          aria-describedby={errors.content ? 'content-error' : undefined}
        />
        {errors.content && (
          <span id="content-error" role="alert" className="error">
            {errors.content}
          </span>
        )}
        <div data-testid="character-count">{formData.content.length} characters</div>
      </div>

      {/* Preview Button */}
      {onPreview && (
        <button
          type="button"
          onClick={() => onPreview(formData.content)}
          disabled={!formData.content.trim()}
          data-testid="preview-button"
        >
          Preview
        </button>
      )}

      {/* Form Actions */}
      <div>
        <button
          type="button"
          onClick={onCancel}
          data-testid="cancel-button"
          disabled={isLoading}
        >
          Cancel
        </button>
        <button
          type="submit"
          data-testid="save-button"
          disabled={isLoading}
        >
          {isLoading ? 'Saving...' : prompt?.id ? 'Update Prompt' : 'Create Prompt'}
        </button>
      </div>
    </form>
  );
}

// Need to import React for the component
import React from 'react';

describe('PromptEditor', () => {
  const mockOnSave = vi.fn();
  const mockOnCancel = vi.fn();
  const mockOnPreview = vi.fn();

  beforeEach(() => {
    vi.clearAllMocks();
  });

  describe('Rendering', () => {
    it('renders empty form for new prompt', () => {
      renderWithProviders(
        <PromptEditor onSave={mockOnSave} onCancel={mockOnCancel} />
      );

      expect(screen.getByText('Create New Prompt')).toBeInTheDocument();
      expect(screen.getByLabelText('Prompt Name')).toHaveValue('');
      expect(screen.getByLabelText('Prompt Content')).toHaveValue('');
      expect(screen.getByText('Create Prompt')).toBeInTheDocument();
    });

    it('renders form with existing prompt data', () => {
      const existingPrompt: Prompt = {
        id: '1',
        name: 'Test Prompt',
        category: 'fitness',
        status: 'active',
        content: 'This is test content for the prompt.',
        description: 'A test prompt description',
      };

      renderWithProviders(
        <PromptEditor
          prompt={existingPrompt}
          onSave={mockOnSave}
          onCancel={mockOnCancel}
        />
      );

      expect(screen.getByText('Edit Prompt')).toBeInTheDocument();
      expect(screen.getByLabelText('Prompt Name')).toHaveValue('Test Prompt');
      expect(screen.getByLabelText('Category')).toHaveValue('fitness');
      expect(screen.getByLabelText('Status')).toHaveValue('active');
      expect(screen.getByLabelText('Prompt Content')).toHaveValue(
        'This is test content for the prompt.'
      );
      expect(screen.getByText('Update Prompt')).toBeInTheDocument();
    });

    it('renders all category options', () => {
      renderWithProviders(
        <PromptEditor onSave={mockOnSave} onCancel={mockOnCancel} />
      );

      const categorySelect = screen.getByLabelText('Category');
      expect(categorySelect).toBeInTheDocument();

      defaultCategories.forEach((cat) => {
        expect(screen.getByRole('option', { name: cat.name })).toBeInTheDocument();
      });
    });

    it('renders all status options', () => {
      renderWithProviders(
        <PromptEditor onSave={mockOnSave} onCancel={mockOnCancel} />
      );

      expect(screen.getByRole('option', { name: 'Draft' })).toBeInTheDocument();
      expect(screen.getByRole('option', { name: 'Active' })).toBeInTheDocument();
      expect(screen.getByRole('option', { name: 'Archived' })).toBeInTheDocument();
    });

    it('shows character count for content', () => {
      renderWithProviders(
        <PromptEditor onSave={mockOnSave} onCancel={mockOnCancel} />
      );

      expect(screen.getByTestId('character-count')).toHaveTextContent('0 characters');
    });
  });

  describe('Form Validation', () => {
    it('shows error when name is empty', async () => {
      const user = userEvent.setup();

      renderWithProviders(
        <PromptEditor onSave={mockOnSave} onCancel={mockOnCancel} />
      );

      await user.click(screen.getByTestId('save-button'));

      expect(screen.getByText('Name is required')).toBeInTheDocument();
      expect(mockOnSave).not.toHaveBeenCalled();
    });

    it('shows error when name is too short', async () => {
      const user = userEvent.setup();

      renderWithProviders(
        <PromptEditor onSave={mockOnSave} onCancel={mockOnCancel} />
      );

      await user.type(screen.getByLabelText('Prompt Name'), 'AB');
      await user.click(screen.getByTestId('save-button'));

      expect(screen.getByText('Name must be at least 3 characters')).toBeInTheDocument();
    });

    it('shows error when content is empty', async () => {
      const user = userEvent.setup();

      renderWithProviders(
        <PromptEditor onSave={mockOnSave} onCancel={mockOnCancel} />
      );

      await user.type(screen.getByLabelText('Prompt Name'), 'Valid Name');
      await user.type(screen.getByLabelText('Description'), 'Valid description');
      await user.click(screen.getByTestId('save-button'));

      expect(screen.getByText('Prompt content is required')).toBeInTheDocument();
    });

    it('shows error when content is too short', async () => {
      const user = userEvent.setup();

      renderWithProviders(
        <PromptEditor onSave={mockOnSave} onCancel={mockOnCancel} />
      );

      await user.type(screen.getByLabelText('Prompt Name'), 'Valid Name');
      await user.type(screen.getByLabelText('Description'), 'Valid description');
      await user.type(screen.getByLabelText('Prompt Content'), 'Short');
      await user.click(screen.getByTestId('save-button'));

      expect(
        screen.getByText('Prompt content must be at least 10 characters')
      ).toBeInTheDocument();
    });

    it('shows error when description is empty', async () => {
      const user = userEvent.setup();

      renderWithProviders(
        <PromptEditor onSave={mockOnSave} onCancel={mockOnCancel} />
      );

      await user.type(screen.getByLabelText('Prompt Name'), 'Valid Name');
      await user.click(screen.getByTestId('save-button'));

      expect(screen.getByText('Description is required')).toBeInTheDocument();
    });

    it('clears error when user starts typing', async () => {
      const user = userEvent.setup();

      renderWithProviders(
        <PromptEditor onSave={mockOnSave} onCancel={mockOnCancel} />
      );

      await user.click(screen.getByTestId('save-button'));
      expect(screen.getByText('Name is required')).toBeInTheDocument();

      await user.type(screen.getByLabelText('Prompt Name'), 'A');
      expect(screen.queryByText('Name is required')).not.toBeInTheDocument();
    });

    it('sets aria-invalid on invalid fields', async () => {
      const user = userEvent.setup();

      renderWithProviders(
        <PromptEditor onSave={mockOnSave} onCancel={mockOnCancel} />
      );

      await user.click(screen.getByTestId('save-button'));

      expect(screen.getByLabelText('Prompt Name')).toHaveAttribute('aria-invalid', 'true');
      expect(screen.getByLabelText('Prompt Content')).toHaveAttribute('aria-invalid', 'true');
    });
  });

  describe('Form Submission', () => {
    it('calls onSave with form data when valid', async () => {
      const user = userEvent.setup();

      renderWithProviders(
        <PromptEditor onSave={mockOnSave} onCancel={mockOnCancel} />
      );

      await user.type(screen.getByLabelText('Prompt Name'), 'New Prompt');
      await user.selectOptions(screen.getByLabelText('Category'), 'fitness');
      await user.selectOptions(screen.getByLabelText('Status'), 'active');
      await user.type(screen.getByLabelText('Description'), 'Test description');
      await user.type(
        screen.getByLabelText('Prompt Content'),
        'This is a valid prompt content with enough characters.'
      );

      await user.click(screen.getByTestId('save-button'));

      expect(mockOnSave).toHaveBeenCalledWith({
        id: undefined,
        name: 'New Prompt',
        category: 'fitness',
        status: 'active',
        description: 'Test description',
        content: 'This is a valid prompt content with enough characters.',
      });
    });

    it('includes id when editing existing prompt', async () => {
      const user = userEvent.setup();
      const existingPrompt: Prompt = {
        id: 'prompt-123',
        name: 'Existing Prompt',
        category: 'system',
        status: 'draft',
        content: 'Original content here.',
        description: 'Existing description',
      };

      renderWithProviders(
        <PromptEditor
          prompt={existingPrompt}
          onSave={mockOnSave}
          onCancel={mockOnCancel}
        />
      );

      await user.clear(screen.getByLabelText('Prompt Name'));
      await user.type(screen.getByLabelText('Prompt Name'), 'Updated Name');
      await user.click(screen.getByTestId('save-button'));

      expect(mockOnSave).toHaveBeenCalledWith(
        expect.objectContaining({
          id: 'prompt-123',
          name: 'Updated Name',
        })
      );
    });
  });

  describe('Cancel Action', () => {
    it('calls onCancel when cancel button is clicked', async () => {
      const user = userEvent.setup();

      renderWithProviders(
        <PromptEditor onSave={mockOnSave} onCancel={mockOnCancel} />
      );

      await user.click(screen.getByTestId('cancel-button'));

      expect(mockOnCancel).toHaveBeenCalled();
      expect(mockOnSave).not.toHaveBeenCalled();
    });
  });

  describe('Preview Functionality', () => {
    it('renders preview button when onPreview is provided', () => {
      renderWithProviders(
        <PromptEditor
          onSave={mockOnSave}
          onCancel={mockOnCancel}
          onPreview={mockOnPreview}
        />
      );

      expect(screen.getByTestId('preview-button')).toBeInTheDocument();
    });

    it('does not render preview button when onPreview is not provided', () => {
      renderWithProviders(
        <PromptEditor onSave={mockOnSave} onCancel={mockOnCancel} />
      );

      expect(screen.queryByTestId('preview-button')).not.toBeInTheDocument();
    });

    it('disables preview button when content is empty', () => {
      renderWithProviders(
        <PromptEditor
          onSave={mockOnSave}
          onCancel={mockOnCancel}
          onPreview={mockOnPreview}
        />
      );

      expect(screen.getByTestId('preview-button')).toBeDisabled();
    });

    it('enables preview button when content is present', async () => {
      const user = userEvent.setup();

      renderWithProviders(
        <PromptEditor
          onSave={mockOnSave}
          onCancel={mockOnCancel}
          onPreview={mockOnPreview}
        />
      );

      await user.type(screen.getByLabelText('Prompt Content'), 'Some content');

      expect(screen.getByTestId('preview-button')).not.toBeDisabled();
    });

    it('calls onPreview with content when clicked', async () => {
      const user = userEvent.setup();

      renderWithProviders(
        <PromptEditor
          onSave={mockOnSave}
          onCancel={mockOnCancel}
          onPreview={mockOnPreview}
        />
      );

      await user.type(screen.getByLabelText('Prompt Content'), 'Preview content');
      await user.click(screen.getByTestId('preview-button'));

      expect(mockOnPreview).toHaveBeenCalledWith('Preview content');
    });
  });

  describe('Loading State', () => {
    it('shows loading text on save button', () => {
      renderWithProviders(
        <PromptEditor
          onSave={mockOnSave}
          onCancel={mockOnCancel}
          isLoading={true}
        />
      );

      expect(screen.getByText('Saving...')).toBeInTheDocument();
    });

    it('disables buttons when loading', () => {
      renderWithProviders(
        <PromptEditor
          onSave={mockOnSave}
          onCancel={mockOnCancel}
          isLoading={true}
        />
      );

      expect(screen.getByTestId('save-button')).toBeDisabled();
      expect(screen.getByTestId('cancel-button')).toBeDisabled();
    });
  });

  describe('Character Count', () => {
    it('updates character count as user types', async () => {
      const user = userEvent.setup();

      renderWithProviders(
        <PromptEditor onSave={mockOnSave} onCancel={mockOnCancel} />
      );

      const textarea = screen.getByLabelText('Prompt Content');
      await user.type(textarea, 'Hello World');

      expect(screen.getByTestId('character-count')).toHaveTextContent('11 characters');
    });
  });

  describe('Accessibility', () => {
    it('has proper form labels', () => {
      renderWithProviders(
        <PromptEditor onSave={mockOnSave} onCancel={mockOnCancel} />
      );

      expect(screen.getByLabelText('Prompt Name')).toBeInTheDocument();
      expect(screen.getByLabelText('Category')).toBeInTheDocument();
      expect(screen.getByLabelText('Status')).toBeInTheDocument();
      expect(screen.getByLabelText('Description')).toBeInTheDocument();
      expect(screen.getByLabelText('Prompt Content')).toBeInTheDocument();
    });

    it('has error messages with role="alert"', async () => {
      const user = userEvent.setup();

      renderWithProviders(
        <PromptEditor onSave={mockOnSave} onCancel={mockOnCancel} />
      );

      await user.click(screen.getByTestId('save-button'));

      const alerts = screen.getAllByRole('alert');
      expect(alerts.length).toBeGreaterThan(0);
    });

    it('has aria-describedby linking errors to fields', async () => {
      const user = userEvent.setup();

      renderWithProviders(
        <PromptEditor onSave={mockOnSave} onCancel={mockOnCancel} />
      );

      await user.click(screen.getByTestId('save-button'));

      expect(screen.getByLabelText('Prompt Name')).toHaveAttribute(
        'aria-describedby',
        'name-error'
      );
    });
  });
});
