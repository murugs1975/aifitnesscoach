import { useState, useEffect, useRef } from 'react';
import {
  Save,
  Brain,
  Mic,
  Volume2,
  Loader2,
  CheckCircle,
  XCircle,
  Zap,
  Eye,
  EyeOff,
  Upload,
  FileCheck,
  Info,
  Shield,
  Cloud,
  Radio,
  BookOpen,
} from 'lucide-react';
import { useSettings, useUpdateSettings, useTestLLMConnection, useTestSTTConnection } from '@/hooks/useSettings';
import type { PlatformSettingItem } from '@/services/settings-service';

const SECTIONS = [
  { id: 'llm', name: 'LLM Configuration', icon: Brain },
  { id: 'stt', name: 'Speech-to-Text', icon: Mic },
  { id: 'tts', name: 'Text-to-Speech', icon: Volume2 },
  { id: 'voice_ai', name: 'Voice AI (Gemini Live)', icon: Radio },
  { id: 'knowledge_base', name: 'Knowledge Base', icon: BookOpen },
] as const;

type SectionId = (typeof SECTIONS)[number]['id'];

function settingsToMap(settings: PlatformSettingItem[]): Record<string, string> {
  const map: Record<string, string> = {};
  for (const s of settings) {
    map[s.key] = s.value;
  }
  return map;
}

// ---------------------------------------------------------------------------
// Shared UI components
// ---------------------------------------------------------------------------

function CredentialSourceBadge({ source }: { source: 'platform' | 'environment' | 'none' }) {
  if (source === 'platform') {
    return (
      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-700">
        <Shield className="w-3 h-3" /> Platform Settings
      </span>
    );
  }
  if (source === 'environment') {
    return (
      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium bg-blue-100 text-blue-700">
        <Cloud className="w-3 h-3" /> Environment / ADC
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium bg-gray-100 text-gray-500">
      Not configured
    </span>
  );
}

function EnvFallbackNote({ envVar, description }: { envVar: string; description: string }) {
  return (
    <div className="flex items-start gap-2 p-3 rounded-lg bg-blue-50 text-blue-700 text-xs">
      <Info className="w-3.5 h-3.5 mt-0.5 flex-shrink-0" />
      <span>
        <strong>Fallback:</strong> If not set here, services use the <code className="bg-blue-100 px-1 rounded">{envVar}</code> environment variable. {description}
      </span>
    </div>
  );
}

function SecretInput({
  value,
  onChange,
  placeholder,
}: {
  value: string;
  onChange: (v: string) => void;
  placeholder?: string;
}) {
  const [visible, setVisible] = useState(false);
  const isMasked = value.startsWith('****');

  return (
    <div className="relative">
      <input
        type={visible ? 'text' : 'password'}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
        className="input pr-10"
      />
      <button
        type="button"
        onClick={() => setVisible(!visible)}
        className="absolute right-2 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600"
      >
        {visible ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
      </button>
      {isMasked && (
        <p className="text-xs text-gray-400 mt-1">
          Key is stored. Enter a new value to replace it, or leave as-is to keep current key.
        </p>
      )}
    </div>
  );
}

function CredentialsFileInput({
  value,
  onChange,
}: {
  value: string;
  onChange: (v: string) => void;
}) {
  const fileInputRef = useRef<HTMLInputElement>(null);
  const isMasked = value.startsWith('****');
  const hasValue = !!value && value !== '';

  let projectHint = '';
  if (value && !isMasked) {
    try {
      const parsed = JSON.parse(value);
      if (parsed.project_id) projectHint = parsed.project_id;
    } catch { /* not valid JSON */ }
  }

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    if (!file.name.endsWith('.json')) {
      alert('Please select a JSON file');
      return;
    }
    const reader = new FileReader();
    reader.onload = (ev) => {
      const text = ev.target?.result as string;
      try {
        JSON.parse(text);
        onChange(text);
      } catch {
        alert('Invalid JSON file. Please select a valid service account JSON file.');
      }
    };
    reader.readAsText(file);
    e.target.value = '';
  };

  return (
    <div>
      <input
        ref={fileInputRef}
        type="file"
        accept=".json"
        onChange={handleFileSelect}
        className="hidden"
      />
      <button
        type="button"
        onClick={() => fileInputRef.current?.click()}
        className="w-full flex items-center gap-3 px-4 py-3 border-2 border-dashed border-gray-300 rounded-lg hover:border-primary-400 hover:bg-primary-50/50 transition-colors text-left"
      >
        {hasValue ? (
          <FileCheck className="w-5 h-5 text-green-600 flex-shrink-0" />
        ) : (
          <Upload className="w-5 h-5 text-gray-400 flex-shrink-0" />
        )}
        <div className="min-w-0">
          {hasValue ? (
            <>
              <p className="text-sm font-medium text-green-700">
                {isMasked ? 'Credentials file stored securely' : 'Credentials file loaded'}
              </p>
              <p className="text-xs text-gray-500 truncate">
                {isMasked
                  ? 'Click to upload a new file to replace it'
                  : projectHint
                    ? `Project: ${projectHint} — click to replace`
                    : 'Click to upload a different file'}
              </p>
            </>
          ) : (
            <>
              <p className="text-sm font-medium text-gray-700">Upload service account JSON file</p>
              <p className="text-xs text-gray-500">Select the .json key file downloaded from Google Cloud Console</p>
            </>
          )}
        </div>
      </button>
    </div>
  );
}

function TestResultDisplay({ mutation }: { mutation: { isSuccess: boolean; isError: boolean; data?: { success: boolean; message: string; details?: { response_preview?: string } }; error?: unknown } }) {
  if (mutation.isSuccess && mutation.data?.success) {
    return (
      <div className="mt-3 flex items-start gap-2 text-sm text-green-700 bg-green-50 p-3 rounded-lg">
        <CheckCircle className="w-4 h-4 mt-0.5 flex-shrink-0" />
        <div>
          <p className="font-medium">Connection successful</p>
          <p className="text-green-600">{mutation.data.message}</p>
          {mutation.data.details?.response_preview && (
            <p className="text-green-600 mt-1 text-xs font-mono">{mutation.data.details.response_preview}</p>
          )}
        </div>
      </div>
    );
  }
  if (mutation.isError || (mutation.isSuccess && !mutation.data?.success)) {
    return (
      <div className="mt-3 flex items-start gap-2 text-sm text-red-700 bg-red-50 p-3 rounded-lg">
        <XCircle className="w-4 h-4 mt-0.5 flex-shrink-0" />
        <div>
          <p className="font-medium">Connection failed</p>
          <p className="text-red-600">
            {mutation.isError
              ? (mutation.error as any)?.message || 'Unknown error'
              : mutation.data?.message || 'Connection test failed'}
          </p>
        </div>
      </div>
    );
  }
  return null;
}

// ---------------------------------------------------------------------------
// LLM Section
// ---------------------------------------------------------------------------

function LLMSection({
  values,
  onChange,
}: {
  values: Record<string, string>;
  onChange: (key: string, val: string) => void;
}) {
  const testLLM = useTestLLMConnection();
  const provider = values.provider || 'gemini';

  const apiKeyField = provider === 'gemini' ? 'gemini_api_key' : provider === 'openai' ? 'openai_api_key' : 'grok_api_key';
  const hasApiKey = !!(values[apiKeyField] && values[apiKeyField] !== '');
  const credSource = hasApiKey ? 'platform' as const : 'none' as const;

  const envVarName = provider === 'gemini' ? 'GEMINI_API_KEY' : provider === 'openai' ? 'OPENAI_API_KEY' : 'GROK_API_KEY';

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <label className="label mb-0">Credential Source</label>
        <CredentialSourceBadge source={credSource} />
      </div>

      <div>
        <label className="label">LLM Provider</label>
        <select
          value={provider}
          onChange={(e) => onChange('provider', e.target.value)}
          className="input"
        >
          <option value="gemini">Google Gemini</option>
          <option value="openai">OpenAI</option>
          <option value="grok">Grok (xAI)</option>
        </select>
      </div>

      {provider === 'gemini' && (
        <>
          <div>
            <label className="label">Gemini API Key</label>
            <SecretInput
              value={values.gemini_api_key || ''}
              onChange={(v) => onChange('gemini_api_key', v)}
              placeholder="Enter Gemini API key"
            />
          </div>
          <div>
            <label className="label">Gemini Model</label>
            <input
              type="text"
              value={values.gemini_model || 'gemini-1.5-flash'}
              onChange={(e) => onChange('gemini_model', e.target.value)}
              className="input"
              placeholder="gemini-1.5-flash"
            />
          </div>
        </>
      )}

      {provider === 'openai' && (
        <>
          <div>
            <label className="label">OpenAI API Key</label>
            <SecretInput
              value={values.openai_api_key || ''}
              onChange={(v) => onChange('openai_api_key', v)}
              placeholder="Enter OpenAI API key"
            />
          </div>
          <div>
            <label className="label">OpenAI Model</label>
            <input
              type="text"
              value={values.openai_model || 'gpt-4o-mini'}
              onChange={(e) => onChange('openai_model', e.target.value)}
              className="input"
              placeholder="gpt-4o-mini"
            />
          </div>
        </>
      )}

      {provider === 'grok' && (
        <>
          <div>
            <label className="label">Grok API Key</label>
            <SecretInput
              value={values.grok_api_key || ''}
              onChange={(v) => onChange('grok_api_key', v)}
              placeholder="Enter Grok API key"
            />
          </div>
          <div>
            <label className="label">Grok Model</label>
            <input
              type="text"
              value={values.grok_model || 'grok-3-mini'}
              onChange={(e) => onChange('grok_model', e.target.value)}
              className="input"
              placeholder="grok-3-mini"
            />
          </div>
        </>
      )}

      <EnvFallbackNote
        envVar={envVarName}
        description="In production, you can set this via your cloud provider's secret manager instead."
      />

      <div className="pt-4 border-t">
        <button
          onClick={() => testLLM.mutate()}
          disabled={testLLM.isPending}
          className="btn-secondary"
        >
          {testLLM.isPending ? (
            <Loader2 className="w-4 h-4 mr-2 animate-spin" />
          ) : (
            <Zap className="w-4 h-4 mr-2" />
          )}
          Test LLM Connection
        </button>
        <TestResultDisplay mutation={testLLM} />
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// STT Section
// ---------------------------------------------------------------------------

function STTSection({
  values,
  onChange,
}: {
  values: Record<string, string>;
  onChange: (key: string, val: string) => void;
}) {
  const testSTT = useTestSTTConnection();

  const hasUploadedCreds = !!(values.google_credentials_json && values.google_credentials_json !== '');
  const credSource = hasUploadedCreds ? 'platform' as const : 'none' as const;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <label className="label mb-0">Credential Source</label>
        <CredentialSourceBadge source={credSource} />
      </div>

      <div>
        <label className="label">Google Cloud Service Account</label>
        <CredentialsFileInput
          value={values.google_credentials_json || ''}
          onChange={(v) => {
            onChange('google_credentials_json', v);
            try {
              const parsed = JSON.parse(v);
              if (parsed.project_id) onChange('google_project_id', parsed.project_id);
            } catch { /* ignore */ }
          }}
        />
        <p className="text-xs text-gray-500 mt-2">
          Requires <strong>Cloud Speech-to-Text</strong> and <strong>Cloud Text-to-Speech</strong> APIs enabled.
          Service account needs <em>Cloud Speech Client</em> and <em>Cloud Text-to-Speech Client</em> roles.
        </p>
      </div>

      <EnvFallbackNote
        envVar="GOOGLE_APPLICATION_CREDENTIALS"
        description="On GCP (Cloud Run, GKE), credentials are auto-detected — no file upload needed."
      />

      <div>
        <label className="label">Google Cloud Project ID</label>
        <input
          type="text"
          value={values.google_project_id || ''}
          onChange={(e) => onChange('google_project_id', e.target.value)}
          className="input"
          placeholder="my-gcp-project-id"
        />
      </div>

      <div>
        <label className="label">STT Model</label>
        <select
          value={values.model || 'default'}
          onChange={(e) => onChange('model', e.target.value)}
          className="input"
        >
          <option value="default">Default</option>
          <option value="latest_long">Latest Long</option>
          <option value="latest_short">Latest Short</option>
          <option value="phone_call">Phone Call</option>
          <option value="medical_dictation">Medical Dictation</option>
        </select>
      </div>

      <div>
        <label className="label">Default Language Code</label>
        <input
          type="text"
          value={values.default_language_code || 'en-US'}
          onChange={(e) => onChange('default_language_code', e.target.value)}
          className="input"
          placeholder="en-US"
        />
      </div>

      <div className="pt-4 border-t">
        <button
          onClick={() => testSTT.mutate()}
          disabled={testSTT.isPending}
          className="btn-secondary"
        >
          {testSTT.isPending ? (
            <Loader2 className="w-4 h-4 mr-2 animate-spin" />
          ) : (
            <Zap className="w-4 h-4 mr-2" />
          )}
          Test STT Connection
        </button>
        <TestResultDisplay mutation={testSTT} />
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// TTS Section
// ---------------------------------------------------------------------------

function TTSSection({
  values,
  onChange,
}: {
  values: Record<string, string>;
  onChange: (key: string, val: string) => void;
}) {
  return (
    <div className="space-y-6">
      <div className="flex items-start gap-2 p-3 rounded-lg bg-gray-50 text-gray-600 text-xs">
        <Info className="w-3.5 h-3.5 mt-0.5 flex-shrink-0" />
        <span>TTS uses the same Google Cloud service account configured in Speech-to-Text. Only voice preferences are configured here.</span>
      </div>

      <div>
        <label className="label">Default Voice Name</label>
        <select
          value={values.default_voice_name || 'en-US-Neural2-D'}
          onChange={(e) => onChange('default_voice_name', e.target.value)}
          className="input"
        >
          <option value="en-US-Neural2-D">en-US-Neural2-D (Male)</option>
          <option value="en-US-Neural2-F">en-US-Neural2-F (Female)</option>
          <option value="en-US-Neural2-A">en-US-Neural2-A (Male)</option>
          <option value="en-US-Neural2-C">en-US-Neural2-C (Female)</option>
          <option value="en-US-Studio-M">en-US-Studio-M (Male, Studio)</option>
          <option value="en-US-Studio-O">en-US-Studio-O (Female, Studio)</option>
        </select>
      </div>

      <div>
        <label className="label">Default Audio Format</label>
        <select
          value={values.default_audio_format || 'MP3'}
          onChange={(e) => onChange('default_audio_format', e.target.value)}
          className="input"
        >
          <option value="MP3">MP3</option>
          <option value="LINEAR16">WAV (LINEAR16)</option>
          <option value="OGG_OPUS">OGG Opus</option>
        </select>
      </div>

      <div>
        <label className="label">
          Speaking Rate: {values.default_speaking_rate || '1.0'}x
        </label>
        <input
          type="range"
          min="0.5"
          max="2.0"
          step="0.1"
          value={values.default_speaking_rate || '1.0'}
          onChange={(e) => onChange('default_speaking_rate', e.target.value)}
          className="w-full h-2 bg-gray-200 rounded-lg appearance-none cursor-pointer accent-primary-600"
        />
        <div className="flex justify-between text-xs text-gray-400 mt-1">
          <span>0.5x (Slow)</span>
          <span>1.0x (Normal)</span>
          <span>2.0x (Fast)</span>
        </div>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Voice AI (Gemini Live) Section
// ---------------------------------------------------------------------------

function KnowledgeBaseSection({
  values,
  onChange,
}: {
  values: Record<string, string>;
  onChange: (key: string, val: string) => void;
}) {
  return (
    <div className="space-y-6">
      <div className="flex items-start gap-2 p-3 rounded-lg bg-indigo-50 text-indigo-700 text-xs">
        <Info className="w-3.5 h-3.5 mt-0.5 flex-shrink-0" />
        <span>
          These settings control how the knowledge base retrieval (RAG) works when the AI coaching system
          searches for evidence-based information. Changes take effect within 5 minutes.
        </span>
      </div>

      <div>
        <label className="label">Similarity Threshold</label>
        <input
          type="number"
          step="0.05"
          value={values.similarity_threshold || '0.7'}
          onChange={(e) => onChange('similarity_threshold', e.target.value)}
          min={0}
          max={1}
          className="input"
          placeholder="0.7"
        />
        <p className="text-xs text-gray-500 mt-1">
          Minimum cosine similarity score (0.0 - 1.0) for a document chunk to be included in results.
          Higher values return fewer but more relevant results. Lower values cast a wider net.
        </p>
      </div>

      <div>
        <label className="label">Results Per Query (top_k)</label>
        <input
          type="number"
          value={values.top_k || '5'}
          onChange={(e) => onChange('top_k', e.target.value)}
          min={1}
          max={50}
          className="input"
          placeholder="5"
        />
        <p className="text-xs text-gray-500 mt-1">
          Maximum number of document chunks retrieved per coaching query (1 - 50).
          More results provide broader context but increase LLM prompt size and latency.
        </p>
      </div>

      <EnvFallbackNote
        envVar="SIMILARITY_THRESHOLD"
        description="Falls back to the knowledge-service environment variable defaults (0.7 threshold, 5 top_k)."
      />
    </div>
  );
}

function VoiceAISection({
  values,
  onChange,
}: {
  values: Record<string, string>;
  onChange: (key: string, val: string) => void;
}) {
  const enabled = (values.enabled || 'true') === 'true';

  return (
    <div className="space-y-6">
      <div className="flex items-start gap-2 p-3 rounded-lg bg-indigo-50 text-indigo-700 text-xs">
        <Info className="w-3.5 h-3.5 mt-0.5 flex-shrink-0" />
        <span>
          Gemini Live provides real-time bidirectional voice conversations with integrated speech recognition and text-to-speech,
          eliminating the separate STT/TTS round-trip for dramatically lower latency.
        </span>
      </div>

      <div className="flex items-center justify-between">
        <div>
          <label className="label mb-0">Enable Gemini Live Voice Mode</label>
          <p className="text-xs text-gray-500 mt-0.5">
            When disabled, the classic voice pipeline (STT → LLM → TTS) is used instead.
          </p>
        </div>
        <button
          type="button"
          onClick={() => onChange('enabled', enabled ? 'false' : 'true')}
          className={`relative inline-flex h-6 w-11 items-center rounded-full transition-colors ${
            enabled ? 'bg-primary-600' : 'bg-gray-300'
          }`}
        >
          <span
            className={`inline-block h-4 w-4 transform rounded-full bg-white transition-transform ${
              enabled ? 'translate-x-6' : 'translate-x-1'
            }`}
          />
        </button>
      </div>

      <div>
        <label className="label">Gemini Live Model</label>
        <input
          type="text"
          value={values.gemini_live_model || 'gemini-2.5-flash-native-audio-preview-12-2025'}
          onChange={(e) => onChange('gemini_live_model', e.target.value)}
          className="input"
          placeholder="gemini-2.5-flash-native-audio-preview-12-2025"
        />
        <p className="text-xs text-gray-500 mt-1">
          Model name for the Gemini Multimodal Live API. Change this to use a newer model version without redeploying.
        </p>
      </div>

      <div>
        <label className="label">Gemini API Key (optional override)</label>
        <SecretInput
          value={values.gemini_api_key || ''}
          onChange={(v) => onChange('gemini_api_key', v)}
          placeholder="Leave empty to use the LLM section's Gemini key"
        />
        <p className="text-xs text-gray-500 mt-1">
          If not set, the Gemini API key from the LLM Configuration section is used.
        </p>
      </div>

      <EnvFallbackNote
        envVar="GEMINI_API_KEY"
        description="Falls back to the Gemini key configured in LLM settings, then to the environment variable."
      />
    </div>
  );
}

// ---------------------------------------------------------------------------
// Main Settings Page
// ---------------------------------------------------------------------------

export default function SettingsPage() {
  const [activeSection, setActiveSection] = useState<SectionId>('llm');
  const [localValues, setLocalValues] = useState<Record<SectionId, Record<string, string>>>({
    llm: {},
    stt: {},
    tts: {},
    voice_ai: {},
    knowledge_base: {},
  });
  const [dirty, setDirty] = useState<Record<SectionId, boolean>>({ llm: false, stt: false, tts: false, voice_ai: false, knowledge_base: false });
  const [saveMessage, setSaveMessage] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  const { data: settingsData, isLoading } = useSettings(activeSection);
  const updateSettings = useUpdateSettings();

  useEffect(() => {
    if (settingsData?.settings) {
      const map = settingsToMap(settingsData.settings);
      setLocalValues((prev) => ({ ...prev, [activeSection]: map }));
      setDirty((prev) => ({ ...prev, [activeSection]: false }));
    }
  }, [settingsData, activeSection]);

  const handleChange = (key: string, val: string) => {
    setLocalValues((prev) => ({
      ...prev,
      [activeSection]: { ...prev[activeSection], [key]: val },
    }));
    setDirty((prev) => ({ ...prev, [activeSection]: true }));
    setSaveMessage(null);
  };

  const handleSave = async () => {
    setSaveMessage(null);
    try {
      await updateSettings.mutateAsync({
        category: activeSection,
        settings: localValues[activeSection],
      });
      setDirty((prev) => ({ ...prev, [activeSection]: false }));
      setSaveMessage({ type: 'success', text: 'Settings saved successfully' });
    } catch (err: any) {
      setSaveMessage({ type: 'error', text: err?.message || 'Failed to save settings' });
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Platform Settings</h1>
          <p className="mt-1 text-sm text-gray-500">
            Configure LLM, Speech, Voice AI, and Knowledge Base settings
          </p>
        </div>
        <button
          className="btn-primary"
          onClick={handleSave}
          disabled={!dirty[activeSection] || updateSettings.isPending}
        >
          {updateSettings.isPending ? (
            <Loader2 className="w-4 h-4 mr-2 animate-spin" />
          ) : (
            <Save className="w-4 h-4 mr-2" />
          )}
          Save Changes
        </button>
      </div>

      {saveMessage && (
        <div
          className={`flex items-center gap-2 p-3 rounded-lg text-sm ${
            saveMessage.type === 'success'
              ? 'bg-green-50 text-green-700'
              : 'bg-red-50 text-red-700'
          }`}
        >
          {saveMessage.type === 'success' ? (
            <CheckCircle className="w-4 h-4" />
          ) : (
            <XCircle className="w-4 h-4" />
          )}
          {saveMessage.text}
        </div>
      )}

      <div className="flex flex-col lg:flex-row gap-6">
        <div className="lg:w-64 flex-shrink-0">
          <nav className="card space-y-1">
            {SECTIONS.map((section) => (
              <button
                key={section.id}
                onClick={() => setActiveSection(section.id)}
                className={`w-full flex items-center gap-3 px-3 py-2 rounded-lg text-sm transition-colors ${
                  activeSection === section.id
                    ? 'bg-primary-50 text-primary-700'
                    : 'text-gray-600 hover:bg-gray-100'
                }`}
              >
                <section.icon className="w-5 h-5" />
                {section.name}
                {dirty[section.id] && (
                  <span className="ml-auto w-2 h-2 bg-yellow-400 rounded-full" />
                )}
              </button>
            ))}
          </nav>
        </div>

        <div className="flex-1">
          <div className="card">
            {isLoading ? (
              <div className="flex items-center justify-center py-12">
                <Loader2 className="w-6 h-6 animate-spin text-gray-400" />
                <span className="ml-2 text-gray-500">Loading settings...</span>
              </div>
            ) : (
              <>
                <h2 className="text-lg font-semibold text-gray-900 mb-6">
                  {SECTIONS.find((s) => s.id === activeSection)?.name}
                </h2>
                {activeSection === 'llm' && (
                  <LLMSection values={localValues.llm} onChange={handleChange} />
                )}
                {activeSection === 'stt' && (
                  <STTSection values={localValues.stt} onChange={handleChange} />
                )}
                {activeSection === 'tts' && (
                  <TTSSection values={localValues.tts} onChange={handleChange} />
                )}
                {activeSection === 'voice_ai' && (
                  <VoiceAISection values={localValues.voice_ai} onChange={handleChange} />
                )}
                {activeSection === 'knowledge_base' && (
                  <KnowledgeBaseSection values={localValues.knowledge_base} onChange={handleChange} />
                )}
              </>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
