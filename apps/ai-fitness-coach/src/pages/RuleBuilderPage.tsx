import { useState, useEffect } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import {
  ArrowLeft,
  ArrowRight,
  Check,
  Save,
  X,
  Plus,
  AlertCircle,
} from 'lucide-react';
import { useCreateRule, useUpdateRule, useRule } from '@/hooks/useRules';
import type {
  RuleCategory,
  ActionType,
  ConditionOperator,
  CreateRuleDto,
  UpdateRuleDto,
} from '@/types/rule';

type RuleType = 'threshold' | 'validation' | 'feature_flag' | 'rate_limit' | 'content_filter';
type RuleScope = 'global' | 'service' | 'user_segment';

interface RuleFormData {
  name: string;
  description: string;
  category: RuleCategory;
  type: RuleType;
  scope: RuleScope;
  targetService: string;
  targetSegment: string;
  conditionField: string;
  conditionOperator: ConditionOperator;
  conditionValue: string;
  actionType: ActionType;
  actionTarget: string;
  actionValue: string;
  actionMessage: string;
  priority: number;
  isActive: boolean;
  effectiveFrom: string;
  effectiveUntil: string;
  tags: string[];
}

const CATEGORIES: { value: RuleCategory; label: string; description: string }[] = [
  { value: 'health_constraints', label: 'Health Constraints', description: 'User health limits and restrictions' },
  { value: 'safety_rules', label: 'Safety Rules', description: 'Workout safety and injury prevention' },
  { value: 'safety', label: 'Safety', description: 'General safety rules' },
  { value: 'personalization_rules', label: 'Personalization Rules', description: 'AI personalization and adaptation' },
  { value: 'personalization', label: 'Personalization', description: 'General personalization rules' },
  { value: 'nutrition_rules', label: 'Nutrition Rules', description: 'Dietary guidelines and nutrition advice' },
  { value: 'nutrition', label: 'Nutrition', description: 'General nutrition rules' },
  { value: 'wellness', label: 'Wellness', description: 'Wellness and recovery rules' },
  { value: 'engagement', label: 'Engagement', description: 'User engagement and motivation' },
];

const TYPES: { value: RuleType; label: string }[] = [
  { value: 'threshold', label: 'Threshold' },
  { value: 'validation', label: 'Validation' },
  { value: 'feature_flag', label: 'Feature Flag' },
  { value: 'rate_limit', label: 'Rate Limit' },
  { value: 'content_filter', label: 'Content Filter' },
];

const OPERATORS: { value: ConditionOperator; label: string }[] = [
  { value: 'eq', label: 'Equals (=)' },
  { value: 'ne', label: 'Not Equals (≠)' },
  { value: 'gt', label: 'Greater Than (>)' },
  { value: 'gte', label: 'Greater Than or Equal (≥)' },
  { value: 'lt', label: 'Less Than (<)' },
  { value: 'lte', label: 'Less Than or Equal (≤)' },
  { value: 'in', label: 'In (list)' },
  { value: 'contains', label: 'Contains' },
];

const ACTION_TYPES: { value: ActionType; label: string; description: string }[] = [
  { value: 'constraint', label: 'Constraint', description: 'Constrain a value within limits' },
  { value: 'warning', label: 'Warning', description: 'Show a warning to the user' },
  { value: 'override', label: 'Override', description: 'Override a field value' },
  { value: 'modify', label: 'Modify', description: 'Alter values before processing' },
  { value: 'block', label: 'Block', description: 'Block the action entirely' },
  { value: 'recommend', label: 'Recommend', description: 'Make a recommendation' },
  { value: 'notify', label: 'Notify', description: 'Send notification to admin' },
  { value: 'log', label: 'Log', description: 'Record for analytics only' },
];

const CONDITION_FIELDS = [
  'user.subscription_tier', 'user.fitness_level', 'user.age', 'user.daily_ai_conversations',
  'user.max_heart_rate_percentage', 'user.data_age_days', 'user.experience',
  'workout.duration_minutes', 'workout.intensity', 'workout.type',
  'message.content', 'response.content', 'request.rate_per_minute',
];

const STEPS = ['Basic Info', 'Scope', 'Condition', 'Action', 'Schedule', 'Review'];

/** Parse a string condition value into the appropriate JS type for the backend. */
function parseConditionValue(raw: string, operator: string): unknown {
  if (operator === 'in') {
    return raw.split(',').map((v) => {
      const trimmed = v.trim();
      const num = Number(trimmed);
      return isNaN(num) ? trimmed : num;
    });
  }
  const num = Number(raw);
  if (!isNaN(num) && raw.trim() !== '') return num;
  if (raw === 'true') return true;
  if (raw === 'false') return false;
  return raw;
}

/** Extract a tag prefix value, e.g., "type:threshold" → "threshold" */
function getTagValue(tags: string[], prefix: string): string {
  const tag = tags.find((t) => t.startsWith(prefix + ':'));
  return tag ? tag.slice(prefix.length + 1) : '';
}

export default function RuleBuilderPage() {
  const navigate = useNavigate();
  const { ruleId } = useParams();
  const isEditing = !!ruleId;
  const [currentStep, setCurrentStep] = useState(0);
  const [tagInput, setTagInput] = useState('');
  const [error, setError] = useState<string | null>(null);

  const createRule = useCreateRule();
  const updateRule = useUpdateRule();
  const { data: existingRule, isLoading: ruleLoading } = useRule(ruleId || '');
  const saving = createRule.isPending || updateRule.isPending;

  const [form, setForm] = useState<RuleFormData>({
    name: '',
    description: '',
    category: 'health_constraints',
    type: 'threshold',
    scope: 'global',
    targetService: '',
    targetSegment: '',
    conditionField: 'workout.duration_minutes',
    conditionOperator: 'gt',
    conditionValue: '',
    actionType: 'modify',
    actionTarget: '',
    actionValue: '',
    actionMessage: '',
    priority: 50,
    isActive: false,
    effectiveFrom: '',
    effectiveUntil: '',
    tags: [],
  });

  // Load existing rule data for edit mode
  useEffect(() => {
    if (!existingRule || !isEditing) return;
    const r = existingRule;
    setForm({
      name: r.name,
      description: r.description,
      category: r.category,
      type: (getTagValue(r.tags, 'type') || 'threshold') as RuleType,
      scope: (getTagValue(r.tags, 'scope') || 'global') as RuleScope,
      targetService: getTagValue(r.tags, 'target'),
      targetSegment: getTagValue(r.tags, 'segment'),
      conditionField: r.condition?.field || '',
      conditionOperator: (r.condition?.operator || 'eq') as ConditionOperator,
      conditionValue: r.condition?.value != null ? String(r.condition.value) : '',
      actionType: (r.action?.type || 'modify') as ActionType,
      actionTarget: r.action?.target || '',
      actionValue: r.action?.value != null ? String(r.action.value) : '',
      actionMessage: r.action?.message || '',
      priority: r.priority,
      isActive: r.isActive,
      effectiveFrom: r.effectiveFrom?.split('T')[0] || '',
      effectiveUntil: r.effectiveUntil?.split('T')[0] || '',
      tags: r.tags.filter((t) => !t.startsWith('type:') && !t.startsWith('scope:') && !t.startsWith('target:') && !t.startsWith('segment:')),
    });
  }, [existingRule, isEditing]);

  const updateForm = (updates: Partial<RuleFormData>) => {
    setForm((prev) => ({ ...prev, ...updates }));
  };

  const addTag = () => {
    if (tagInput.trim() && !form.tags.includes(tagInput.trim())) {
      updateForm({ tags: [...form.tags, tagInput.trim()] });
      setTagInput('');
    }
  };

  const removeTag = (tag: string) => {
    updateForm({ tags: form.tags.filter((t) => t !== tag) });
  };

  const canProceed = (): boolean => {
    switch (currentStep) {
      case 0: return !!form.name.trim() && !!form.description.trim();
      case 1: return form.scope === 'global' || !!form.targetService || !!form.targetSegment;
      case 2: return !!form.conditionField && !!form.conditionOperator && !!form.conditionValue;
      case 3: return !!form.actionType && !!form.actionTarget;
      case 4: return form.priority >= 1 && form.priority <= 100;
      default: return true;
    }
  };

  const handleSave = async () => {
    setError(null);

    // Build tags: include UI-only metadata as tags
    const allTags = [...form.tags];
    if (form.type) allTags.push(`type:${form.type}`);
    if (form.scope) allTags.push(`scope:${form.scope}`);
    if (form.targetService) allTags.push(`target:${form.targetService}`);
    if (form.targetSegment) allTags.push(`segment:${form.targetSegment}`);

    const dto: CreateRuleDto = {
      name: form.name,
      description: form.description,
      category: form.category,
      condition: {
        field: form.conditionField,
        operator: form.conditionOperator,
        value: parseConditionValue(form.conditionValue, form.conditionOperator),
      },
      action: {
        type: form.actionType,
        target: form.actionTarget,
        value: parseConditionValue(form.actionValue, 'eq'),
        message: form.actionMessage || undefined,
      },
      priority: form.priority,
      tags: allTags,
      effective_from: form.effectiveFrom || null,
      effective_until: form.effectiveUntil || null,
    };

    try {
      if (isEditing && ruleId) {
        const updateDto: UpdateRuleDto = { ...dto, change_notes: 'Updated via Rule Builder' };
        await updateRule.mutateAsync({ id: ruleId, data: updateDto });
      } else {
        const created = await createRule.mutateAsync(dto);
        // If user wants active immediately, toggle after creation
        if (form.isActive && created.status !== 'active') {
          const { rulesService } = await import('@/services/rules-service');
          await rulesService.toggleRule(created.id);
        }
      }
      navigate('/rules-engine');
    } catch (err: any) {
      const msg = err?.error?.message || err?.detail?.error?.message || err?.message || 'Failed to save rule';
      setError(msg);
    }
  };

  if (isEditing && ruleLoading) {
    return (
      <div className="flex items-center justify-center py-12">
        <svg className="animate-spin h-8 w-8 text-primary-600" viewBox="0 0 24 24">
          <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
          <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
        </svg>
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex items-center gap-4">
        <button onClick={() => navigate('/rules-engine')} className="p-2 rounded-lg hover:bg-gray-100">
          <ArrowLeft className="w-5 h-5 text-gray-500" />
        </button>
        <div>
          <h1 className="text-2xl font-bold text-gray-900">
            {isEditing ? 'Edit Rule' : 'Create New Rule'}
          </h1>
          <p className="mt-1 text-sm text-gray-500">
            Step {currentStep + 1} of {STEPS.length}: {STEPS[currentStep]}
          </p>
        </div>
      </div>

      {/* Error display */}
      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg text-sm flex items-center gap-2">
          <AlertCircle className="w-4 h-4 flex-shrink-0" />
          {error}
        </div>
      )}

      {/* Step indicator */}
      <div className="card">
        <div className="flex items-center justify-between">
          {STEPS.map((step, i) => (
            <div key={step} className="flex items-center">
              <button
                onClick={() => i < currentStep && setCurrentStep(i)}
                className={`flex items-center gap-2 ${i <= currentStep ? 'cursor-pointer' : 'cursor-default'}`}
              >
                <div className={`w-8 h-8 rounded-full flex items-center justify-center text-sm font-medium transition-colors ${
                  i < currentStep ? 'bg-green-500 text-white'
                  : i === currentStep ? 'bg-primary-600 text-white'
                  : 'bg-gray-200 text-gray-500'
                }`}>
                  {i < currentStep ? <Check className="w-4 h-4" /> : i + 1}
                </div>
                <span className={`text-sm hidden sm:block ${
                  i === currentStep ? 'font-medium text-gray-900' : 'text-gray-500'
                }`}>
                  {step}
                </span>
              </button>
              {i < STEPS.length - 1 && (
                <div className={`w-8 sm:w-16 h-0.5 mx-2 ${
                  i < currentStep ? 'bg-green-500' : 'bg-gray-200'
                }`} />
              )}
            </div>
          ))}
        </div>
      </div>

      {/* Step content */}
      <div className="card">
        {/* Step 1: Basic Info */}
        {currentStep === 0 && (
          <div className="space-y-6">
            <div>
              <label className="label">Rule Name *</label>
              <input
                type="text"
                value={form.name}
                onChange={(e) => updateForm({ name: e.target.value })}
                placeholder="e.g., Maximum Workout Duration"
                className="input"
              />
            </div>
            <div>
              <label className="label">Description *</label>
              <textarea
                value={form.description}
                onChange={(e) => updateForm({ description: e.target.value })}
                placeholder="Describe what this rule does and why it exists..."
                className="input"
                rows={3}
              />
            </div>
            <div>
              <label className="label">Category *</label>
              <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 mt-2">
                {CATEGORIES.map((cat) => (
                  <button
                    key={cat.value}
                    onClick={() => updateForm({ category: cat.value })}
                    className={`p-3 rounded-lg border-2 text-left transition-colors ${
                      form.category === cat.value
                        ? 'border-primary-600 bg-primary-50'
                        : 'border-gray-200 hover:border-gray-300'
                    }`}
                  >
                    <p className="font-medium text-sm">{cat.label}</p>
                    <p className="text-xs text-gray-500 mt-1">{cat.description}</p>
                  </button>
                ))}
              </div>
            </div>
            <div>
              <label className="label">Rule Type *</label>
              <select
                value={form.type}
                onChange={(e) => updateForm({ type: e.target.value as RuleType })}
                className="input"
              >
                {TYPES.map((t) => (
                  <option key={t.value} value={t.value}>{t.label}</option>
                ))}
              </select>
            </div>
          </div>
        )}

        {/* Step 2: Scope */}
        {currentStep === 1 && (
          <div className="space-y-6">
            <div>
              <label className="label">Rule Scope *</label>
              <div className="grid grid-cols-3 gap-4 mt-2">
                {[
                  { value: 'global' as const, label: 'Global', desc: 'Applies to all users and services' },
                  { value: 'service' as const, label: 'Service', desc: 'Applies to a specific backend service' },
                  { value: 'user_segment' as const, label: 'User Segment', desc: 'Applies to specific user groups' },
                ].map((s) => (
                  <button
                    key={s.value}
                    onClick={() => updateForm({ scope: s.value })}
                    className={`p-4 rounded-lg border-2 text-left transition-colors ${
                      form.scope === s.value
                        ? 'border-primary-600 bg-primary-50'
                        : 'border-gray-200 hover:border-gray-300'
                    }`}
                  >
                    <p className="font-medium">{s.label}</p>
                    <p className="text-xs text-gray-500 mt-1">{s.desc}</p>
                  </button>
                ))}
              </div>
            </div>
            {form.scope === 'service' && (
              <div>
                <label className="label">Target Service *</label>
                <select
                  value={form.targetService}
                  onChange={(e) => updateForm({ targetService: e.target.value })}
                  className="input"
                >
                  <option value="">Select a service...</option>
                  <option value="ai-service">AI Service</option>
                  <option value="workout-service">Workout Service</option>
                  <option value="nutrition-service">Nutrition Service</option>
                  <option value="user-service">User Service</option>
                  <option value="analytics-service">Analytics Service</option>
                </select>
              </div>
            )}
            {form.scope === 'user_segment' && (
              <div>
                <label className="label">Target Segment *</label>
                <select
                  value={form.targetSegment}
                  onChange={(e) => updateForm({ targetSegment: e.target.value })}
                  className="input"
                >
                  <option value="">Select a segment...</option>
                  <option value="free">Free Tier Users</option>
                  <option value="premium">Premium Users</option>
                  <option value="enterprise">Enterprise Users</option>
                  <option value="beginner">Beginners</option>
                  <option value="intermediate">Intermediate</option>
                  <option value="advanced">Advanced</option>
                </select>
              </div>
            )}
          </div>
        )}

        {/* Step 3: Condition */}
        {currentStep === 2 && (
          <div className="space-y-6">
            <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
              <p className="text-sm text-blue-700 flex items-center gap-2">
                <AlertCircle className="w-4 h-4" />
                Define when this rule should trigger: IF [field] [operator] [value]
              </p>
            </div>
            <div>
              <label className="label">Field *</label>
              <select
                value={form.conditionField}
                onChange={(e) => updateForm({ conditionField: e.target.value })}
                className="input"
              >
                {CONDITION_FIELDS.map((f) => (
                  <option key={f} value={f}>{f}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="label">Operator *</label>
              <select
                value={form.conditionOperator}
                onChange={(e) => updateForm({ conditionOperator: e.target.value as ConditionOperator })}
                className="input"
              >
                {OPERATORS.map((op) => (
                  <option key={op.value} value={op.value}>{op.label}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="label">Value *</label>
              <input
                type="text"
                value={form.conditionValue}
                onChange={(e) => updateForm({ conditionValue: e.target.value })}
                placeholder="e.g., 180, premium, true"
                className="input"
              />
              <p className="text-xs text-gray-500 mt-1">
                For "in" operator, separate values with commas. For numeric comparisons, enter a number.
              </p>
            </div>
            <div className="bg-gray-50 rounded-lg p-4">
              <p className="text-sm font-medium text-gray-700">Preview:</p>
              <code className="text-sm text-gray-600 mt-1 block">
                IF <span className="text-primary-600">{form.conditionField}</span>
                {' '}<span className="text-orange-600">{OPERATORS.find(o => o.value === form.conditionOperator)?.label}</span>
                {' '}<span className="text-green-600">{form.conditionValue || '...'}</span>
              </code>
            </div>
          </div>
        )}

        {/* Step 4: Action */}
        {currentStep === 3 && (
          <div className="space-y-6">
            <div>
              <label className="label">Action Type *</label>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mt-2">
                {ACTION_TYPES.map((a) => (
                  <button
                    key={a.value}
                    onClick={() => updateForm({ actionType: a.value })}
                    className={`p-3 rounded-lg border-2 text-left transition-colors ${
                      form.actionType === a.value
                        ? 'border-primary-600 bg-primary-50'
                        : 'border-gray-200 hover:border-gray-300'
                    }`}
                  >
                    <p className="font-medium text-sm">{a.label}</p>
                    <p className="text-xs text-gray-500 mt-1">{a.description}</p>
                  </button>
                ))}
              </div>
            </div>
            <div>
              <label className="label">Action Target *</label>
              <input
                type="text"
                value={form.actionTarget}
                onChange={(e) => updateForm({ actionTarget: e.target.value })}
                placeholder="e.g., workout.duration_minutes, response, user.subscription"
                className="input"
              />
              <p className="text-xs text-gray-500 mt-1">
                The field or resource this action applies to.
              </p>
            </div>
            <div>
              <label className="label">Action Value</label>
              <input
                type="text"
                value={form.actionValue}
                onChange={(e) => updateForm({ actionValue: e.target.value })}
                placeholder="e.g., 180, true, blocked"
                className="input"
              />
              <p className="text-xs text-gray-500 mt-1">
                The value to apply (number, text, or boolean).
              </p>
            </div>
            <div>
              <label className="label">Message (optional)</label>
              <textarea
                value={form.actionMessage}
                onChange={(e) => updateForm({ actionMessage: e.target.value })}
                placeholder="e.g., Workout duration exceeds safe limit"
                className="input"
                rows={2}
              />
              <p className="text-xs text-gray-500 mt-1">
                Human-readable message for warnings, notifications, or block reasons.
              </p>
            </div>
          </div>
        )}

        {/* Step 5: Priority & Schedule */}
        {currentStep === 4 && (
          <div className="space-y-6">
            <div>
              <label className="label">Priority (1-100) *</label>
              <input
                type="number"
                value={form.priority}
                onChange={(e) => updateForm({ priority: parseInt(e.target.value) || 0 })}
                min={1}
                max={100}
                className="input w-32"
              />
              <p className="text-xs text-gray-500 mt-1">Lower number = higher priority. Rules with lower priority execute first.</p>
            </div>
            <div className="flex items-center gap-3">
              <input
                type="checkbox"
                id="isActive"
                checked={form.isActive}
                onChange={(e) => updateForm({ isActive: e.target.checked })}
                className="h-4 w-4 text-primary-600 rounded border-gray-300"
              />
              <label htmlFor="isActive" className="text-sm font-medium text-gray-700">
                Activate rule immediately after creation
              </label>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="label">Effective From (optional)</label>
                <input
                  type="date"
                  value={form.effectiveFrom}
                  onChange={(e) => updateForm({ effectiveFrom: e.target.value })}
                  className="input"
                />
              </div>
              <div>
                <label className="label">Effective Until (optional)</label>
                <input
                  type="date"
                  value={form.effectiveUntil}
                  onChange={(e) => updateForm({ effectiveUntil: e.target.value })}
                  className="input"
                />
              </div>
            </div>
            <div>
              <label className="label">Tags</label>
              <div className="flex gap-2">
                <input
                  type="text"
                  value={tagInput}
                  onChange={(e) => setTagInput(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && (e.preventDefault(), addTag())}
                  placeholder="Add a tag..."
                  className="input flex-1"
                />
                <button onClick={addTag} className="btn-secondary">
                  <Plus className="w-4 h-4" />
                </button>
              </div>
              {form.tags.length > 0 && (
                <div className="flex flex-wrap gap-2 mt-2">
                  {form.tags.map((tag) => (
                    <span key={tag} className="badge badge-info flex items-center gap-1">
                      {tag}
                      <button onClick={() => removeTag(tag)}>
                        <X className="w-3 h-3" />
                      </button>
                    </span>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}

        {/* Step 6: Review */}
        {currentStep === 5 && (
          <div className="space-y-6">
            <h3 className="text-lg font-semibold text-gray-900">Review Rule Configuration</h3>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-6">
              <div className="space-y-4">
                <div>
                  <p className="text-xs font-medium text-gray-500 uppercase">Name</p>
                  <p className="text-sm text-gray-900 mt-1">{form.name}</p>
                </div>
                <div>
                  <p className="text-xs font-medium text-gray-500 uppercase">Description</p>
                  <p className="text-sm text-gray-900 mt-1">{form.description}</p>
                </div>
                <div>
                  <p className="text-xs font-medium text-gray-500 uppercase">Category</p>
                  <span className="badge badge-info capitalize mt-1">{form.category.replace(/_/g, ' ')}</span>
                </div>
                <div>
                  <p className="text-xs font-medium text-gray-500 uppercase">Type</p>
                  <p className="text-sm text-gray-900 mt-1 capitalize">{form.type.replace(/_/g, ' ')}</p>
                </div>
              </div>

              <div className="space-y-4">
                <div>
                  <p className="text-xs font-medium text-gray-500 uppercase">Scope</p>
                  <p className="text-sm text-gray-900 mt-1 capitalize">{form.scope.replace(/_/g, ' ')}
                    {form.targetService && ` → ${form.targetService}`}
                    {form.targetSegment && ` → ${form.targetSegment}`}
                  </p>
                </div>
                <div>
                  <p className="text-xs font-medium text-gray-500 uppercase">Condition</p>
                  <code className="text-sm bg-gray-100 px-2 py-1 rounded mt-1 block">
                    IF {form.conditionField} {form.conditionOperator} {form.conditionValue}
                  </code>
                </div>
                <div>
                  <p className="text-xs font-medium text-gray-500 uppercase">Action</p>
                  <p className="text-sm text-gray-900 mt-1 capitalize">{form.actionType}</p>
                  <code className="text-xs bg-gray-100 px-2 py-1 rounded mt-1 block">
                    {form.actionTarget} = {form.actionValue}
                  </code>
                  {form.actionMessage && (
                    <p className="text-xs text-gray-500 mt-1">Message: {form.actionMessage}</p>
                  )}
                </div>
                <div>
                  <p className="text-xs font-medium text-gray-500 uppercase">Priority</p>
                  <p className="text-sm text-gray-900 mt-1">{form.priority}</p>
                </div>
                <div>
                  <p className="text-xs font-medium text-gray-500 uppercase">Status</p>
                  <span className={`badge mt-1 ${form.isActive ? 'badge-success' : 'badge-warning'}`}>
                    {form.isActive ? 'Active' : 'Inactive'}
                  </span>
                </div>
              </div>
            </div>

            {form.tags.length > 0 && (
              <div>
                <p className="text-xs font-medium text-gray-500 uppercase">Tags</p>
                <div className="flex flex-wrap gap-2 mt-1">
                  {form.tags.map((tag) => (
                    <span key={tag} className="badge badge-info">{tag}</span>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </div>

      {/* Navigation buttons */}
      <div className="flex items-center justify-between">
        <button
          onClick={() => currentStep === 0 ? navigate('/rules-engine') : setCurrentStep((s) => s - 1)}
          className="btn-secondary"
        >
          <ArrowLeft className="w-4 h-4 mr-2" />
          {currentStep === 0 ? 'Cancel' : 'Back'}
        </button>

        <div className="flex gap-3">
          {currentStep === STEPS.length - 1 ? (
            <>
              <button
                onClick={() => { updateForm({ isActive: false }); handleSave(); }}
                className="btn-secondary"
                disabled={saving}
              >
                <Save className="w-4 h-4 mr-2" />
                Save as Draft
              </button>
              <button
                onClick={handleSave}
                className="btn-primary"
                disabled={saving}
              >
                {saving ? 'Saving...' : (
                  <>
                    <Check className="w-4 h-4 mr-2" />
                    {form.isActive ? 'Save & Activate' : 'Save Rule'}
                  </>
                )}
              </button>
            </>
          ) : (
            <button
              onClick={() => setCurrentStep((s) => s + 1)}
              disabled={!canProceed()}
              className="btn-primary"
            >
              Next
              <ArrowRight className="w-4 h-4 ml-2" />
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
