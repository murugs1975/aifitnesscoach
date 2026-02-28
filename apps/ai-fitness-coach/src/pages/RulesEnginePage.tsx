import { useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Plus,
  ToggleLeft,
  ToggleRight,
  Edit,
  Trash2,
  Search,
  History,
  Play,
  Shield,
  Lock,
  Brain,
  Scale,
  Loader2,
  AlertTriangle,
} from 'lucide-react';
import { useRules, useToggleRule, useDeleteRule } from '@/hooks/useRules';
import type { RuleCategory, Rule } from '@/types/rule';

const categoryConfig: { value: string; label: string; icon: typeof Shield }[] = [
  { value: 'health_constraints', label: 'Health Constraints', icon: Shield },
  { value: 'safety_rules', label: 'Safety Rules', icon: Lock },
  { value: 'safety', label: 'Safety', icon: Lock },
  { value: 'personalization_rules', label: 'Personalization Rules', icon: Brain },
  { value: 'personalization', label: 'Personalization', icon: Brain },
  { value: 'nutrition_rules', label: 'Nutrition Rules', icon: Scale },
  { value: 'nutrition', label: 'Nutrition', icon: Scale },
  { value: 'wellness', label: 'Wellness', icon: Shield },
  { value: 'engagement', label: 'Engagement', icon: Brain },
];

function getCategoryColor(category: RuleCategory): string {
  const colors: Record<RuleCategory, string> = {
    health_constraints: 'bg-red-100 text-red-700',
    safety_rules: 'bg-yellow-100 text-yellow-700',
    personalization_rules: 'bg-indigo-100 text-indigo-700',
    nutrition_rules: 'bg-green-100 text-green-700',
    safety: 'bg-yellow-100 text-yellow-700',
    wellness: 'bg-teal-100 text-teal-700',
    nutrition: 'bg-green-100 text-green-700',
    personalization: 'bg-indigo-100 text-indigo-700',
    engagement: 'bg-purple-100 text-purple-700',
  };
  return colors[category] || 'bg-gray-100 text-gray-700';
}

function formatDate(date: string): string {
  return new Date(date).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
}

export default function RulesEnginePage() {
  const [selectedCategory, setSelectedCategory] = useState('all');
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState<'all' | 'active' | 'inactive'>('all');
  const [showDeleteConfirm, setShowDeleteConfirm] = useState<string | null>(null);

  const { data, isLoading, isError, error } = useRules({
    category: selectedCategory !== 'all' ? (selectedCategory as RuleCategory) : undefined,
    search: searchQuery || undefined,
    status: statusFilter !== 'all' ? statusFilter : undefined,
    limit: 200,
  });
  const toggleRule = useToggleRule();
  const deleteRule = useDeleteRule();

  const rules: Rule[] = data?.data ?? [];

  const activeCount = rules.filter((r) => r.isActive).length;
  const inactiveCount = rules.filter((r) => !r.isActive).length;

  const handleToggle = (ruleId: string) => {
    toggleRule.mutate(ruleId);
  };

  const handleDelete = (ruleId: string) => {
    deleteRule.mutate(ruleId, {
      onSuccess: () => {
        setShowDeleteConfirm(null);
      },
    });
  };

  return (
    <div className="space-y-6">
      {/* Page header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Rules Engine</h1>
          <p className="mt-1 text-sm text-gray-500">
            {activeCount} active, {inactiveCount} inactive — {rules.length} total rules
          </p>
        </div>
        <Link to="/rules-engine/create" className="btn-primary">
          <Plus className="w-4 h-4 mr-2" />
          Create Rule
        </Link>
      </div>

      {/* Search and filters */}
      <div className="card">
        <div className="flex flex-col sm:flex-row gap-4 mb-4">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-400" />
            <input
              type="text"
              placeholder="Search rules..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="input pl-10"
            />
          </div>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value as 'all' | 'active' | 'inactive')}
            className="input w-auto"
          >
            <option value="all">All Status</option>
            <option value="active">Active Only</option>
            <option value="inactive">Inactive Only</option>
          </select>
        </div>

        <div className="flex flex-wrap gap-2">
          <button
            onClick={() => setSelectedCategory('all')}
            className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
              selectedCategory === 'all'
                ? 'bg-primary-600 text-white'
                : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
            }`}
          >
            All ({rules.length})
          </button>
          {categoryConfig.map((cat) => {
            const count = rules.filter((r) => r.category === cat.value).length;
            return (
              <button
                key={cat.value}
                onClick={() => setSelectedCategory(cat.value)}
                className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors flex items-center gap-2 ${
                  selectedCategory === cat.value
                    ? 'bg-primary-600 text-white'
                    : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
                }`}
              >
                <cat.icon className="w-4 h-4" />
                {cat.label} ({count})
              </button>
            );
          })}
        </div>
      </div>

      {/* Loading state */}
      {isLoading && (
        <div className="flex items-center justify-center py-12">
          <Loader2 className="w-8 h-8 animate-spin text-primary-600" />
        </div>
      )}

      {/* Error state */}
      {isError && (
        <div className="card text-center py-12">
          <AlertTriangle className="w-12 h-12 text-red-400 mx-auto mb-3" />
          <p className="text-gray-900 font-medium">Failed to load rules</p>
          <p className="text-sm text-gray-500 mt-1">
            {error instanceof Error ? error.message : 'An unexpected error occurred'}
          </p>
        </div>
      )}

      {/* Rules list */}
      {!isLoading && !isError && (
        <div className="space-y-3">
          {rules.map((rule) => (
            <div
              key={rule.id}
              className={`card border-l-4 ${
                rule.isActive ? 'border-l-green-500' : 'border-l-gray-300'
              }`}
            >
              <div className="flex items-start justify-between">
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-3 flex-wrap">
                    <h3 className="font-semibold text-gray-900">{rule.name}</h3>
                    <span className={`text-xs font-medium px-2 py-0.5 rounded-full ${getCategoryColor(rule.category)}`}>
                      {rule.category.replace(/_/g, ' ')}
                    </span>
                    <span className="text-xs text-gray-400">
                      v{rule.version} · Priority {rule.priority}
                    </span>
                  </div>
                  <p className="text-sm text-gray-500 mt-1">{rule.description}</p>

                  <div className="mt-3 space-y-1">
                    <div className="flex items-start gap-2">
                      <span className="text-xs font-medium text-gray-500 w-16 flex-shrink-0">IF:</span>
                      <code className="text-sm bg-gray-100 px-2 py-0.5 rounded text-gray-700">
                        {rule.condition.field} {rule.condition.operator} {JSON.stringify(rule.condition.value)}
                      </code>
                    </div>
                    <div className="flex items-start gap-2">
                      <span className="text-xs font-medium text-gray-500 w-16 flex-shrink-0">THEN:</span>
                      <span className="text-sm text-gray-600 capitalize">{rule.action.type}</span>
                    </div>
                  </div>

                  {rule.tags && rule.tags.filter((t: string) => !t.startsWith('type:') && !t.startsWith('scope:') && !t.startsWith('target:') && !t.startsWith('segment:')).length > 0 && (
                    <div className="flex gap-1 mt-2">
                      {rule.tags.filter((t: string) => !t.startsWith('type:') && !t.startsWith('scope:') && !t.startsWith('target:') && !t.startsWith('segment:')).map((tag: string) => (
                        <span key={tag} className="text-xs bg-gray-100 text-gray-500 px-2 py-0.5 rounded">{tag}</span>
                      ))}
                    </div>
                  )}

                  <p className="text-xs text-gray-400 mt-2">Updated {formatDate(rule.updatedAt)}</p>
                </div>

                <div className="flex items-center gap-1 ml-4">
                  <button
                    onClick={() => handleToggle(rule.id)}
                    className={`p-2 rounded-lg transition-colors ${
                      rule.isActive ? 'text-green-600 hover:bg-green-50' : 'text-gray-400 hover:bg-gray-100'
                    }`}
                    title={rule.isActive ? 'Disable rule' : 'Enable rule'}
                  >
                    {rule.isActive ? <ToggleRight className="w-6 h-6" /> : <ToggleLeft className="w-6 h-6" />}
                  </button>
                  <Link to={`/rules-engine/${rule.id}/test`} className="p-2 rounded-lg hover:bg-gray-100" title="Test rule">
                    <Play className="w-4 h-4 text-gray-400" />
                  </Link>
                  <Link to={`/rules-engine/${rule.id}/history`} className="p-2 rounded-lg hover:bg-gray-100" title="Version history">
                    <History className="w-4 h-4 text-gray-400" />
                  </Link>
                  <Link to={`/rules-engine/${rule.id}/edit`} className="p-2 rounded-lg hover:bg-gray-100" title="Edit rule">
                    <Edit className="w-4 h-4 text-gray-400" />
                  </Link>
                  <button onClick={() => setShowDeleteConfirm(rule.id)} className="p-2 rounded-lg hover:bg-red-50" title="Delete rule">
                    <Trash2 className="w-4 h-4 text-red-400" />
                  </button>
                </div>
              </div>
            </div>
          ))}

          {rules.length === 0 && (
            <div className="card text-center py-12">
              <p className="text-gray-500">No rules match your filters</p>
              <Link to="/rules-engine/create" className="btn-primary mt-4 inline-flex">Create your first rule</Link>
            </div>
          )}
        </div>
      )}

      {/* Delete confirmation modal */}
      {showDeleteConfirm && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black bg-opacity-50">
          <div className="bg-white rounded-xl shadow-xl max-w-md w-full mx-4 p-6">
            <h3 className="text-lg font-semibold text-gray-900">Delete Rule</h3>
            <p className="mt-2 text-sm text-gray-500">
              Are you sure you want to delete this rule? This action will be logged in the audit trail.
            </p>
            <div className="mt-6 flex gap-3 justify-end">
              <button onClick={() => setShowDeleteConfirm(null)} className="btn-secondary">Cancel</button>
              <button
                onClick={() => handleDelete(showDeleteConfirm)}
                disabled={deleteRule.isPending}
                className="btn-danger"
              >
                {deleteRule.isPending ? 'Deleting...' : 'Delete Rule'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
