import { useState } from 'react';
import {
  Search,
  Plus,
  Edit,
  Eye,
  History,
  Trash2,
  Loader2,
  AlertTriangle,
  X,
  Save,
  ChevronDown,
  ChevronRight,
  Tag,
  Copy,
} from 'lucide-react';
import {
  usePrompts,
  useCreatePrompt,
  useUpdatePrompt,
  useDeletePrompt,
  usePromptHistory,
} from '@/hooks/usePrompts';
import type { AIPrompt, CreatePromptParams, UpdatePromptParams, PromptVersionEntry } from '@/services/prompts-service';

const CATEGORIES = [
  { id: 'system', name: 'System' },
  { id: 'fitness', name: 'Fitness Coaching' },
  { id: 'nutrition', name: 'Nutrition' },
  { id: 'motivation', name: 'Motivation' },
  { id: 'safety', name: 'Safety & Disclaimers' },
  { id: 'general', name: 'General' },
];

const STATUS_OPTIONS = [
  { id: 'draft', name: 'Draft' },
  { id: 'active', name: 'Active' },
  { id: 'inactive', name: 'Inactive' },
];

function formatDate(dateStr: string | null): string {
  if (!dateStr) return 'N/A';
  const date = new Date(dateStr);
  const diff = Date.now() - date.getTime();
  const hours = Math.floor(diff / 3600000);
  if (hours < 1) return 'Just now';
  if (hours < 24) return `${hours}h ago`;
  const days = Math.floor(hours / 24);
  if (days < 7) return `${days}d ago`;
  return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
}

function statusBadgeClass(status: string): string {
  switch (status) {
    case 'active': return 'badge-success';
    case 'draft': return 'badge-warning';
    case 'inactive': return 'bg-gray-100 text-gray-600';
    default: return 'badge-warning';
  }
}

/* ------------------------------------------------------------------ */
/*  Version History Panel                                              */
/* ------------------------------------------------------------------ */
function HistoryPanel({ promptId, onClose }: { promptId: string; onClose: () => void }) {
  const { data, isLoading } = usePromptHistory(promptId);

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black bg-opacity-50">
      <div className="card w-full max-w-2xl max-h-[80vh] flex flex-col">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold text-gray-900">Version History</h2>
          <button onClick={onClose} className="p-1 rounded hover:bg-gray-100">
            <X className="w-5 h-5 text-gray-400" />
          </button>
        </div>

        {isLoading && (
          <div className="flex items-center justify-center py-8">
            <Loader2 className="w-6 h-6 animate-spin text-primary-600" />
          </div>
        )}

        {data && (
          <div className="overflow-y-auto flex-1 space-y-3">
            <p className="text-sm text-gray-500">
              Current version: <strong>v{data.current_version}</strong>
            </p>
            {data.history.length === 0 && (
              <p className="text-sm text-gray-400 py-4 text-center">No version history yet.</p>
            )}
            {data.history.map((entry: PromptVersionEntry) => (
              <VersionEntry key={entry.version} entry={entry} />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

function VersionEntry({ entry }: { entry: PromptVersionEntry }) {
  const [expanded, setExpanded] = useState(false);

  return (
    <div className="border border-gray-200 rounded-lg p-3">
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full flex items-center justify-between text-left"
      >
        <div className="flex items-center gap-2">
          {expanded ? <ChevronDown className="w-4 h-4 text-gray-400" /> : <ChevronRight className="w-4 h-4 text-gray-400" />}
          <span className="font-medium text-sm text-gray-800">v{entry.version}</span>
          {entry.change_notes && (
            <span className="text-xs text-gray-500 truncate max-w-[200px]">{entry.change_notes}</span>
          )}
        </div>
        <span className="text-xs text-gray-400">{formatDate(entry.updated_at)}</span>
      </button>
      {expanded && (
        <div className="mt-3 bg-gray-50 rounded p-3">
          <pre className="text-xs text-gray-700 whitespace-pre-wrap break-words max-h-48 overflow-y-auto">
            {entry.content}
          </pre>
        </div>
      )}
    </div>
  );
}

/* ------------------------------------------------------------------ */
/*  Preview Modal                                                      */
/* ------------------------------------------------------------------ */
function PreviewModal({ prompt, onClose }: { prompt: AIPrompt; onClose: () => void }) {
  const [copied, setCopied] = useState(false);

  const handleCopy = () => {
    navigator.clipboard.writeText(prompt.content);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black bg-opacity-50">
      <div className="card w-full max-w-3xl max-h-[85vh] flex flex-col">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h2 className="text-lg font-semibold text-gray-900">{prompt.name}</h2>
            <div className="flex items-center gap-2 mt-1">
              <span className={`badge ${statusBadgeClass(prompt.status)}`}>{prompt.status}</span>
              <span className="text-xs text-gray-400">v{prompt.version}</span>
              <span className="text-xs text-gray-400">|</span>
              <span className="text-xs text-gray-400 capitalize">{prompt.category}</span>
            </div>
          </div>
          <button onClick={onClose} className="p-1 rounded hover:bg-gray-100">
            <X className="w-5 h-5 text-gray-400" />
          </button>
        </div>

        {prompt.description && (
          <p className="text-sm text-gray-600 mb-3">{prompt.description}</p>
        )}

        <div className="flex-1 overflow-y-auto bg-gray-50 border border-gray-200 rounded-lg p-4 mb-4">
          <pre className="text-sm text-gray-800 whitespace-pre-wrap break-words font-mono leading-relaxed">
            {prompt.content}
          </pre>
        </div>

        {prompt.variables && prompt.variables.length > 0 && (
          <div className="mb-4">
            <h4 className="text-sm font-medium text-gray-700 mb-2">Variables</h4>
            <div className="flex flex-wrap gap-2">
              {prompt.variables.map((v, i) => (
                <span key={i} className="text-xs bg-blue-50 text-blue-700 px-2 py-1 rounded font-mono">
                  {'{{'}{v.name}{'}}'}
                </span>
              ))}
            </div>
          </div>
        )}

        {prompt.tags && prompt.tags.length > 0 && (
          <div className="flex items-center gap-2 mb-4">
            <Tag className="w-3.5 h-3.5 text-gray-400" />
            <div className="flex gap-1">
              {prompt.tags.map((tag) => (
                <span key={tag} className="text-xs bg-gray-100 text-gray-500 px-2 py-0.5 rounded">{tag}</span>
              ))}
            </div>
          </div>
        )}

        <div className="flex justify-between items-center text-xs text-gray-400">
          <span>Updated {formatDate(prompt.updated_at)}</span>
          <button
            onClick={handleCopy}
            className="flex items-center gap-1 text-primary-600 hover:text-primary-800"
          >
            <Copy className="w-3.5 h-3.5" />
            {copied ? 'Copied!' : 'Copy prompt'}
          </button>
        </div>
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------ */
/*  Create / Edit Modal                                                */
/* ------------------------------------------------------------------ */
function PromptFormModal({
  prompt,
  onClose,
}: {
  prompt: AIPrompt | null; // null = create mode
  onClose: () => void;
}) {
  const isEdit = !!prompt;
  const createMutation = useCreatePrompt();
  const updateMutation = useUpdatePrompt();

  const [name, setName] = useState(prompt?.name ?? '');
  const [description, setDescription] = useState(prompt?.description ?? '');
  const [content, setContent] = useState(prompt?.content ?? '');
  const [category, setCategory] = useState(prompt?.category ?? 'general');
  const [status, setStatus] = useState(prompt?.status ?? 'draft');
  const [tagsStr, setTagsStr] = useState(prompt?.tags?.join(', ') ?? '');
  const [changeNotes, setChangeNotes] = useState('');
  const [formError, setFormError] = useState<string | null>(null);

  const isPending = createMutation.isPending || updateMutation.isPending;

  const handleSubmit = async () => {
    if (!name.trim()) {
      setFormError('Prompt name is required');
      return;
    }
    if (!content.trim()) {
      setFormError('Prompt content is required');
      return;
    }
    setFormError(null);

    const tags = tagsStr
      .split(',')
      .map((t) => t.trim())
      .filter(Boolean);

    try {
      if (isEdit) {
        const data: UpdatePromptParams = {
          name: name.trim(),
          description: description.trim(),
          content: content.trim(),
          category,
          status,
          tags,
          change_notes: changeNotes.trim() || undefined,
        };
        await updateMutation.mutateAsync({ id: prompt!.id, data });
      } else {
        const data: CreatePromptParams = {
          name: name.trim(),
          description: description.trim(),
          content: content.trim(),
          category,
          status,
          tags,
        };
        await createMutation.mutateAsync(data);
      }
      onClose();
    } catch (err: any) {
      setFormError(err?.detail?.error?.message || err?.message || 'Failed to save prompt');
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black bg-opacity-50">
      <div className="card w-full max-w-2xl max-h-[90vh] flex flex-col">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold text-gray-900">
            {isEdit ? 'Edit Prompt' : 'Create New Prompt'}
          </h2>
          <button onClick={onClose} className="p-1 rounded hover:bg-gray-100">
            <X className="w-5 h-5 text-gray-400" />
          </button>
        </div>

        {formError && (
          <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg text-sm mb-4">
            {formError}
          </div>
        )}

        <div className="flex-1 overflow-y-auto space-y-4 pr-1">
          {/* Name */}
          <div>
            <label className="label">Prompt Name *</label>
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g., Fitness Coaching System Prompt"
              className="input"
            />
          </div>

          {/* Description */}
          <div>
            <label className="label">Description</label>
            <input
              type="text"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Brief description of what this prompt does"
              className="input"
            />
          </div>

          {/* Category & Status */}
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="label">Category</label>
              <select
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                className="input"
              >
                {CATEGORIES.map((cat) => (
                  <option key={cat.id} value={cat.id}>{cat.name}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="label">Status</label>
              <select
                value={status}
                onChange={(e) => setStatus(e.target.value)}
                className="input"
              >
                {STATUS_OPTIONS.map((s) => (
                  <option key={s.id} value={s.id}>{s.name}</option>
                ))}
              </select>
            </div>
          </div>

          {/* Content */}
          <div>
            <label className="label">Prompt Content *</label>
            <textarea
              value={content}
              onChange={(e) => setContent(e.target.value)}
              placeholder="Enter the prompt template content...&#10;&#10;Use {{variable_name}} for dynamic variables."
              rows={12}
              className="input font-mono text-sm"
            />
            <p className="text-xs text-gray-400 mt-1">
              {content.length} characters
            </p>
          </div>

          {/* Tags */}
          <div>
            <label className="label">Tags (comma-separated)</label>
            <input
              type="text"
              value={tagsStr}
              onChange={(e) => setTagsStr(e.target.value)}
              placeholder="e.g., coaching, beginner, system"
              className="input"
            />
          </div>

          {/* Change notes — only in edit mode */}
          {isEdit && (
            <div>
              <label className="label">Change Notes</label>
              <input
                type="text"
                value={changeNotes}
                onChange={(e) => setChangeNotes(e.target.value)}
                placeholder="Describe what changed in this version"
                className="input"
              />
            </div>
          )}
        </div>

        <div className="flex justify-end gap-3 mt-6 pt-4 border-t border-gray-100">
          <button className="btn-secondary" onClick={onClose}>
            Cancel
          </button>
          <button
            className="btn-primary"
            onClick={handleSubmit}
            disabled={isPending}
          >
            {isPending ? (
              <span className="flex items-center gap-2">
                <Loader2 className="animate-spin w-4 h-4" />
                Saving...
              </span>
            ) : (
              <>
                <Save className="w-4 h-4 mr-2" />
                {isEdit ? 'Save Changes' : 'Create Prompt'}
              </>
            )}
          </button>
        </div>
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------ */
/*  Main Page                                                          */
/* ------------------------------------------------------------------ */
export default function AIPromptsPage() {
  const [selectedCategory, setSelectedCategory] = useState('all');
  const [searchQuery, setSearchQuery] = useState('');

  // Modal state
  const [showFormModal, setShowFormModal] = useState(false);
  const [editingPrompt, setEditingPrompt] = useState<AIPrompt | null>(null);
  const [previewPrompt, setPreviewPrompt] = useState<AIPrompt | null>(null);
  const [historyPromptId, setHistoryPromptId] = useState<string | null>(null);
  const [showDeleteConfirm, setShowDeleteConfirm] = useState<AIPrompt | null>(null);

  const { data, isLoading, error } = usePrompts({
    category: selectedCategory !== 'all' ? selectedCategory : undefined,
    search: searchQuery || undefined,
  });
  const deleteMutation = useDeletePrompt();

  const prompts: AIPrompt[] = data?.data ?? [];
  const totalCount = data?.total ?? 0;

  const handleCreate = () => {
    setEditingPrompt(null);
    setShowFormModal(true);
  };

  const handleEdit = (prompt: AIPrompt) => {
    setEditingPrompt(prompt);
    setShowFormModal(true);
  };

  const handleDelete = async () => {
    if (!showDeleteConfirm) return;
    try {
      await deleteMutation.mutateAsync(showDeleteConfirm.id);
      setShowDeleteConfirm(null);
    } catch {
      // Error handled by React Query
    }
  };

  // Compute category counts from current prompts list
  const getCategoryCount = (catId: string) =>
    prompts.filter((p) => p.category === catId).length;

  return (
    <div className="space-y-6">
      {/* Page header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">AI Prompts</h1>
          <p className="mt-1 text-sm text-gray-500">
            Manage AI prompt templates and configurations
          </p>
        </div>
        <button className="btn-primary" onClick={handleCreate}>
          <Plus className="w-4 h-4 mr-2" />
          New Prompt
        </button>
      </div>

      <div className="flex flex-col lg:flex-row gap-6">
        {/* Categories sidebar */}
        <div className="lg:w-64 flex-shrink-0">
          <div className="card">
            <h3 className="font-semibold text-gray-900 mb-3">Categories</h3>
            <nav className="space-y-1">
              <button
                onClick={() => setSelectedCategory('all')}
                className={`w-full flex items-center justify-between px-3 py-2 rounded-lg text-sm transition-colors ${
                  selectedCategory === 'all'
                    ? 'bg-primary-50 text-primary-700'
                    : 'text-gray-600 hover:bg-gray-100'
                }`}
              >
                <span>All Prompts</span>
                <span className="text-xs bg-gray-200 px-2 py-0.5 rounded-full">
                  {totalCount}
                </span>
              </button>
              {CATEGORIES.map((cat) => (
                <button
                  key={cat.id}
                  onClick={() => setSelectedCategory(cat.id)}
                  className={`w-full flex items-center justify-between px-3 py-2 rounded-lg text-sm transition-colors ${
                    selectedCategory === cat.id
                      ? 'bg-primary-50 text-primary-700'
                      : 'text-gray-600 hover:bg-gray-100'
                  }`}
                >
                  <span>{cat.name}</span>
                  <span className="text-xs bg-gray-200 px-2 py-0.5 rounded-full">
                    {selectedCategory === 'all' ? getCategoryCount(cat.id) : ''}
                  </span>
                </button>
              ))}
            </nav>
          </div>

          {/* Stats */}
          <div className="card mt-4">
            <h3 className="font-semibold text-gray-900 mb-3">Overview</h3>
            <div className="space-y-2 text-sm">
              <div className="flex justify-between">
                <span className="text-gray-500">Total Prompts</span>
                <span className="font-medium">{totalCount}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-500">Active</span>
                <span className="font-medium text-green-600">
                  {prompts.filter((p) => p.status === 'active').length}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-500">Draft</span>
                <span className="font-medium text-yellow-600">
                  {prompts.filter((p) => p.status === 'draft').length}
                </span>
              </div>
            </div>
          </div>
        </div>

        {/* Prompts list */}
        <div className="flex-1 space-y-4">
          {/* Search */}
          <div className="relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
            <input
              type="text"
              placeholder="Search prompts..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="input pl-10"
            />
          </div>

          {/* Loading state */}
          {isLoading && (
            <div className="flex items-center justify-center py-12">
              <Loader2 className="w-8 h-8 animate-spin text-primary-600" />
            </div>
          )}

          {/* Error state */}
          {error && !isLoading && (
            <div className="card text-center py-12">
              <AlertTriangle className="w-12 h-12 text-red-400 mx-auto mb-4" />
              <p className="text-gray-500">Failed to load prompts. Please try again later.</p>
            </div>
          )}

          {/* Prompts grid */}
          {!isLoading && !error && (
            <>
              <div className="grid gap-4">
                {prompts.map((prompt) => (
                  <div key={prompt.id} className="card hover:shadow-md transition-shadow">
                    <div className="flex items-start justify-between">
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-3 flex-wrap">
                          <h3 className="font-semibold text-gray-900">{prompt.name}</h3>
                          <span className={`badge ${statusBadgeClass(prompt.status)}`}>
                            {prompt.status}
                          </span>
                          <span className="text-xs text-gray-400">v{prompt.version}</span>
                          <span className="text-xs text-gray-400 capitalize bg-gray-100 px-2 py-0.5 rounded">
                            {prompt.category}
                          </span>
                        </div>
                        {prompt.description && (
                          <p className="mt-1 text-sm text-gray-500 line-clamp-2">{prompt.description}</p>
                        )}
                        {prompt.content && (
                          <p className="mt-2 text-xs text-gray-400 font-mono truncate max-w-lg">
                            {prompt.content.slice(0, 120)}{prompt.content.length > 120 ? '...' : ''}
                          </p>
                        )}
                        <div className="flex items-center gap-4 mt-2 flex-wrap">
                          {prompt.tags && prompt.tags.length > 0 && (
                            <div className="flex gap-1">
                              {prompt.tags.slice(0, 4).map((tag) => (
                                <span key={tag} className="text-xs bg-gray-100 text-gray-500 px-2 py-0.5 rounded">{tag}</span>
                              ))}
                              {prompt.tags.length > 4 && (
                                <span className="text-xs text-gray-400">+{prompt.tags.length - 4}</span>
                              )}
                            </div>
                          )}
                          <span className="text-xs text-gray-400">
                            Updated {formatDate(prompt.updated_at)}
                          </span>
                        </div>
                      </div>
                      <div className="flex items-center gap-1 ml-4 flex-shrink-0">
                        <button
                          onClick={() => setPreviewPrompt(prompt)}
                          className="p-2 rounded-lg hover:bg-gray-100"
                          title="Preview"
                        >
                          <Eye className="w-4 h-4 text-gray-400" />
                        </button>
                        <button
                          onClick={() => handleEdit(prompt)}
                          className="p-2 rounded-lg hover:bg-gray-100"
                          title="Edit"
                        >
                          <Edit className="w-4 h-4 text-gray-400" />
                        </button>
                        <button
                          onClick={() => setHistoryPromptId(prompt.id)}
                          className="p-2 rounded-lg hover:bg-gray-100"
                          title="Version History"
                        >
                          <History className="w-4 h-4 text-gray-400" />
                        </button>
                        <button
                          onClick={() => setShowDeleteConfirm(prompt)}
                          className="p-2 rounded-lg hover:bg-red-50"
                          title="Delete"
                        >
                          <Trash2 className="w-4 h-4 text-red-400" />
                        </button>
                      </div>
                    </div>
                  </div>
                ))}
              </div>

              {prompts.length === 0 && (
                <div className="card text-center py-12">
                  <p className="text-gray-500">No prompts found</p>
                  <button className="btn-primary mt-4" onClick={handleCreate}>
                    <Plus className="w-4 h-4 mr-2" />
                    Create your first prompt
                  </button>
                </div>
              )}
            </>
          )}
        </div>
      </div>

      {/* Create / Edit Modal */}
      {showFormModal && (
        <PromptFormModal
          prompt={editingPrompt}
          onClose={() => {
            setShowFormModal(false);
            setEditingPrompt(null);
          }}
        />
      )}

      {/* Preview Modal */}
      {previewPrompt && (
        <PreviewModal
          prompt={previewPrompt}
          onClose={() => setPreviewPrompt(null)}
        />
      )}

      {/* History Modal */}
      {historyPromptId && (
        <HistoryPanel
          promptId={historyPromptId}
          onClose={() => setHistoryPromptId(null)}
        />
      )}

      {/* Delete Confirmation */}
      {showDeleteConfirm && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black bg-opacity-50">
          <div className="bg-white rounded-xl shadow-xl max-w-md w-full mx-4 p-6">
            <h3 className="text-lg font-semibold text-gray-900">Delete Prompt</h3>
            <p className="mt-2 text-sm text-gray-500">
              Are you sure you want to delete <strong>{showDeleteConfirm.name}</strong>? This will permanently remove the prompt and all its version history.
            </p>
            <div className="mt-6 flex gap-3 justify-end">
              <button onClick={() => setShowDeleteConfirm(null)} className="btn-secondary">Cancel</button>
              <button
                onClick={handleDelete}
                disabled={deleteMutation.isPending}
                className="btn-danger"
              >
                {deleteMutation.isPending ? 'Deleting...' : 'Delete Prompt'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
