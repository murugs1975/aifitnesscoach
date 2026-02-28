import { useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import {
  ArrowLeft,
  Play,
  XCircle,
  Clock,
  Plus,
  Trash2,
  Zap,
  AlertCircle,
  Loader2,
} from 'lucide-react';
import { useRule, useTestRule } from '@/hooks/useRules';

interface TestField {
  key: string;
  value: string;
}

export default function RuleTestPage() {
  const { ruleId } = useParams();
  const navigate = useNavigate();
  const [fields, setFields] = useState<TestField[]>([
    { key: 'workout.duration_minutes', value: '200' },
  ]);
  const [results, setResults] = useState<any[]>([]);

  const { data: rule, isLoading: ruleLoading } = useRule(ruleId || '');
  const testRule = useTestRule();

  const addField = () => {
    setFields([...fields, { key: '', value: '' }]);
  };

  const removeField = (index: number) => {
    setFields(fields.filter((_, i) => i !== index));
  };

  const updateField = (index: number, updates: Partial<TestField>) => {
    setFields(fields.map((f, i) => (i === index ? { ...f, ...updates } : f)));
  };

  const runTest = async () => {
    if (!ruleId) return;

    // Build test_data object from fields
    const testData: Record<string, unknown> = {};
    for (const field of fields) {
      if (!field.key.trim()) continue;
      const num = Number(field.value);
      const parsed = !isNaN(num) && field.value.trim() !== '' ? num
        : field.value === 'true' ? true
        : field.value === 'false' ? false
        : field.value;

      // Support dotted paths: "workout.duration_minutes" → { workout: { duration_minutes: 200 } }
      const parts = field.key.split('.');
      let target: any = testData;
      for (let i = 0; i < parts.length - 1; i++) {
        const key = parts[i]!;
        if (!target[key] || typeof target[key] !== 'object') {
          target[key] = {};
        }
        target = target[key];
      }
      target[parts[parts.length - 1]!] = parsed;
    }

    try {
      const result = await testRule.mutateAsync({
        id: ruleId,
        testData: { test_data: testData },
      });
      setResults([result, ...results]);
    } catch (err: any) {
      setResults([{
        matched: false,
        rule_name: rule?.name || ruleId,
        evaluation_time_ms: 0,
        errors: [err?.error?.message || err?.message || 'Test failed'],
      }, ...results]);
    }
  };

  if (ruleLoading) {
    return (
      <div className="flex items-center justify-center py-12">
        <Loader2 className="w-8 h-8 animate-spin text-primary-600" />
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex items-center gap-4">
        <button onClick={() => navigate(`/rules-engine`)} className="p-2 rounded-lg hover:bg-gray-100">
          <ArrowLeft className="w-5 h-5 text-gray-500" />
        </button>
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Test Rule</h1>
          <p className="mt-1 text-sm text-gray-500">
            {rule?.name || 'Loading...'} ({ruleId})
          </p>
        </div>
      </div>

      {/* Rule summary */}
      {rule && (
        <div className="card bg-gray-50">
          <h3 className="text-sm font-medium text-gray-500 uppercase mb-2">Rule Condition</h3>
          <code className="text-sm bg-white px-3 py-2 rounded border border-gray-200 block">
            IF <span className="text-primary-600">{rule.condition?.field}</span>
            {' '}<span className="text-orange-600">{rule.condition?.operator}</span>
            {' '}<span className="text-green-600">{String(rule.condition?.value)}</span>
            {' → '}<span className="text-purple-600">{rule.action?.type}</span>
          </code>
        </div>
      )}

      {/* Test input */}
      <div className="card">
        <div className="flex items-center justify-between mb-4">
          <h3 className="font-semibold text-gray-900">Simulated Data</h3>
          <button onClick={addField} className="btn-secondary text-sm">
            <Plus className="w-4 h-4 mr-1" />
            Add Field
          </button>
        </div>

        <div className="space-y-3">
          {fields.map((field, i) => (
            <div key={i} className="flex gap-3 items-start">
              <div className="flex-1">
                <input
                  type="text"
                  value={field.key}
                  onChange={(e) => updateField(i, { key: e.target.value })}
                  placeholder="Field path (e.g., workout.duration_minutes)"
                  className="input text-sm font-mono"
                />
              </div>
              <div className="flex-1">
                <input
                  type="text"
                  value={field.value}
                  onChange={(e) => updateField(i, { value: e.target.value })}
                  placeholder="Value"
                  className="input text-sm"
                />
              </div>
              <button
                onClick={() => removeField(i)}
                className="p-2 rounded-lg hover:bg-red-50 text-red-400"
                disabled={fields.length === 1}
              >
                <Trash2 className="w-4 h-4" />
              </button>
            </div>
          ))}
        </div>

        <div className="mt-6">
          <button
            onClick={runTest}
            disabled={testRule.isPending || fields.some((f) => !f.key.trim())}
            className="btn-primary"
          >
            {testRule.isPending ? (
              <span className="flex items-center gap-2">
                <Loader2 className="animate-spin h-4 w-4" />
                Running Test...
              </span>
            ) : (
              <>
                <Play className="w-4 h-4 mr-2" />
                Run Test
              </>
            )}
          </button>
        </div>
      </div>

      {/* Results */}
      {results.length > 0 && (
        <div className="space-y-4">
          <h3 className="font-semibold text-gray-900">Test Results</h3>
          {results.map((result, i) => (
            <div
              key={i}
              className={`card border-l-4 ${
                result.matched ? 'border-l-green-500' : 'border-l-gray-300'
              }`}
            >
              <div className="flex items-center justify-between mb-4">
                <div className="flex items-center gap-3">
                  {result.matched ? (
                    <div className="flex items-center gap-2 text-green-600">
                      <Zap className="w-5 h-5" />
                      <span className="font-medium">Rule Triggered</span>
                    </div>
                  ) : (
                    <div className="flex items-center gap-2 text-gray-500">
                      <XCircle className="w-5 h-5" />
                      <span className="font-medium">Rule Not Triggered</span>
                    </div>
                  )}
                  <span className="text-xs text-gray-400">Run #{results.length - i}</span>
                </div>
                <div className="flex items-center gap-1 text-xs text-gray-500">
                  <Clock className="w-3 h-3" />
                  {result.evaluation_time_ms?.toFixed(1) || 0}ms
                </div>
              </div>

              {result.errors && result.errors.length > 0 && (
                <div className="bg-red-50 border border-red-200 text-red-700 px-3 py-2 rounded-lg text-sm mb-3 flex items-center gap-2">
                  <AlertCircle className="w-4 h-4" />
                  {result.errors.join(', ')}
                </div>
              )}

              <div className="grid grid-cols-3 gap-4 text-sm">
                <div>
                  <p className="text-gray-500">Condition Match</p>
                  <p className={`font-medium ${result.matched ? 'text-green-600' : 'text-red-600'}`}>
                    {result.matched ? 'Yes' : 'No'}
                  </p>
                </div>
                <div>
                  <p className="text-gray-500">Action</p>
                  <p className="font-medium text-gray-900">
                    {result.action_to_apply ? result.action_to_apply.type || 'Applied' : 'None'}
                  </p>
                </div>
                <div>
                  <p className="text-gray-500">Execution Time</p>
                  <p className="font-medium text-gray-900">{result.evaluation_time_ms?.toFixed(1) || 0}ms</p>
                </div>
              </div>

              {result.action_to_apply && (
                <div className="mt-3 pt-3 border-t border-gray-100">
                  <p className="text-xs text-gray-500 mb-1">Action Details</p>
                  <code className="text-xs bg-gray-50 p-2 rounded block whitespace-pre-wrap">
                    {JSON.stringify(result.action_to_apply, null, 2)}
                  </code>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
