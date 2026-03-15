import { useState, useRef, useEffect, useCallback } from 'react';
import ReactMarkdown from 'react-markdown';
import { chatService } from '@/services/chat-service';
import {
  Send,
  Mic,
  MicOff,
  Plus,
  Loader2,
  Volume2,
  Bot,
  User as UserIcon,
  ChevronRight,
  PanelLeftClose,
  PanelLeftOpen,
  Dumbbell,
  Apple,
  Info,
  Clock,
  X,
  CheckCircle2,
  AlertTriangle,
  XCircle,
  Save,
  BookOpen,
  Cpu,
  Database,
  Sparkles,
  Shield,
  Brain,
  FileText,
  Play,
  Pause,
  Trash2,
  Radio,
  PhoneOff,
  Maximize2,
  Minimize2,
} from 'lucide-react';
import { useQueryClient } from '@tanstack/react-query';
import { useAuth } from '@/components/AuthProvider';
import {
  useConversationHistory,
  useConversationMessages,
  useDeleteConversation,
  useRecommendations,
  useSendMessage,
  useStreamMessage,
  useSuggestions,
  useMessageExplanation,
  useSaveRecommendationToPlan,
} from '@/hooks/useChat';
import { voiceService } from '@/services/voice-service';
import { useGeminiLive } from '@/hooks/useGeminiLive';
import type {
  ChatMessage,
  Suggestion,
  AIContextSummary,
  ChatStreamActivity,
  Recommendation,
  PipelineExplanation,
} from '@/types/chat';

// ── Conversation Sidebar ───────────────────────────────────────────────

function ConversationSidebar({
  userId,
  activeConversationId,
  onSelect,
  onNewChat,
  onDeleted,
}: {
  userId: string;
  activeConversationId: string | null;
  onSelect: (id: string) => void;
  onNewChat: () => void;
  onDeleted: (id: string) => void;
}) {
  const { data: historyData, isLoading } = useConversationHistory(userId);
  const conversations = historyData?.conversations ?? [];
  const deleteConversation = useDeleteConversation();

  const handleDelete = (e: React.MouseEvent, convId: string) => {
    e.stopPropagation();
    if (!confirm('Delete this conversation?')) return;
    deleteConversation.mutate(
      { userId, conversationId: convId },
      { onSuccess: () => onDeleted(convId) },
    );
  };

  return (
    <div className="flex flex-col h-full">
      <button
        onClick={onNewChat}
        className="flex items-center gap-2 px-3 py-2 m-2 text-sm font-medium text-primary-700 bg-primary-50 hover:bg-primary-100 rounded-lg transition-colors"
      >
        <Plus className="w-4 h-4" />
        New Chat
      </button>

      <div className="flex-1 overflow-y-auto px-2 space-y-1">
        {isLoading && (
          <div className="flex justify-center py-4">
            <Loader2 className="w-4 h-4 animate-spin text-gray-400" />
          </div>
        )}
        {conversations.map((conv) => (
          <div
            key={conv.id}
            onClick={() => onSelect(conv.id)}
            className={`group w-full text-left p-2 rounded-lg text-sm transition-colors cursor-pointer ${
              conv.id === activeConversationId
                ? 'bg-primary-50 text-primary-700'
                : 'text-gray-600 hover:bg-gray-100'
            }`}
          >
            <div className="flex items-start justify-between gap-1">
              <p className="font-medium truncate flex-1">{conv.title || 'Untitled'}</p>
              <button
                onClick={(e) => handleDelete(e, conv.id)}
                className="opacity-0 group-hover:opacity-100 p-0.5 text-gray-400 hover:text-red-500 transition-all flex-shrink-0"
                title="Delete conversation"
              >
                <Trash2 className="w-3.5 h-3.5" />
              </button>
            </div>
            <div className="flex items-center gap-2 mt-0.5">
              <Clock className="w-3 h-3 text-gray-400" />
              <span className="text-xs text-gray-400">
                {new Date(conv.created_at).toLocaleDateString()}
              </span>
              <span className="text-xs text-gray-400">
                {conv.message_count} msgs
              </span>
            </div>
            {conv.last_message_preview && (
              <p className="text-xs text-gray-400 truncate mt-0.5">{conv.last_message_preview}</p>
            )}
          </div>
        ))}
        {!isLoading && conversations.length === 0 && (
          <p className="text-xs text-gray-400 text-center py-4">No conversations yet</p>
        )}
      </div>
    </div>
  );
}

// ── Recommendation Card ────────────────────────────────────────────────

function detailsToMarkdown(obj: Record<string, unknown>, depth: number = 0): string {
  const lines: string[] = [];
  for (const [key, value] of Object.entries(obj)) {
    const label = key.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase());
    if (value === null || value === undefined) continue;
    if (Array.isArray(value)) {
      if (value.length === 0) continue;
      if (value.every((v) => typeof v === 'string' || typeof v === 'number')) {
        lines.push(`**${label}:** ${value.join(', ')}`);
      } else {
        lines.push(`**${label}:**`);
        value.forEach((item) => {
          if (typeof item === 'object' && item !== null) {
            lines.push(`- ${detailsToMarkdown(item as Record<string, unknown>, depth + 1).replace(/\n/g, '\n  ')}`);
          } else {
            lines.push(`- ${String(item)}`);
          }
        });
      }
    } else if (typeof value === 'object') {
      lines.push(`**${label}:**`);
      lines.push(detailsToMarkdown(value as Record<string, unknown>, depth + 1));
    } else {
      lines.push(`**${label}:** ${String(value)}`);
    }
  }
  return lines.join('\n');
}

function getRecommendationPlanMarkdown(details: Recommendation['details']): string | null {
  if (!details || typeof details !== 'object') return null;
  const record = details as Record<string, unknown>;

  const textKeys = [
    'plan_markdown',
    'plan_text',
    'plan',
    'program',
    'weekly_plan',
    'workout_plan',
    'nutrition_plan',
  ] as const;

  for (const key of textKeys) {
    const value = record[key];
    if (typeof value === 'string' && value.trim()) {
      return value.trim();
    }
  }

  if (Object.keys(record).length === 0) return null;
  return detailsToMarkdown(record);
}

function stripEmbeddedRecommendations(text: string): string {
  if (!text.trim()) return '';
  return text
    .replace(/<recommendations>[\s\S]*?<\/recommendations>/gi, '')
    .replace(/<recommendations>[\s\S]*$/gi, '')
    .trim();
}

function isPlanLikeRecommendation(rec: Recommendation): boolean {
  const haystack = `${rec.title || ''} ${rec.description || ''}`.toLowerCase();
  return /\b(plan|program|programme)\b/.test(haystack) || /\b\d+\s*[- ]?week\b/.test(haystack);
}

function RecommendationCard({
  rec,
  userId,
  messageContent,
  onSaved,
}: {
  rec: Recommendation;
  userId: string;
  messageContent?: string;
  onSaved?: () => void;
}) {
  const isWorkout = rec.type === 'workout';
  const saveToPlan = useSaveRecommendationToPlan();
  const canSave = rec.status === 'suggested';
  const detailPlanMarkdown = getRecommendationPlanMarkdown(rec.details);
  const fallbackPlanMarkdown =
    messageContent && isPlanLikeRecommendation(rec)
      ? stripEmbeddedRecommendations(messageContent)
      : null;
  const detailsAreStructuredOnly = !!detailPlanMarkdown && detailPlanMarkdown.startsWith('```json');
  const planMarkdown = detailsAreStructuredOnly
    ? (fallbackPlanMarkdown || detailPlanMarkdown)
    : (detailPlanMarkdown || fallbackPlanMarkdown);

  const handleSave = async () => {
    try {
      await saveToPlan.mutateAsync({ userId, recommendationId: rec.id });
      onSaved?.();
    } catch (err) {
      console.error('Failed to save recommendation:', err);
    }
  };

  return (
    <div className={`mt-3 border rounded-lg overflow-hidden ${
      isWorkout ? 'border-blue-200 bg-blue-50' : 'border-green-200 bg-green-50'
    }`}>
      <div className={`px-3 py-2 flex items-center gap-2 text-sm font-medium ${
        isWorkout ? 'bg-blue-100 text-blue-800' : 'bg-green-100 text-green-800'
      }`}>
        {isWorkout ? <Dumbbell className="w-4 h-4" /> : <Apple className="w-4 h-4" />}
        {rec.title}
      </div>
      <div className="px-3 py-2 text-sm text-gray-700">
        {rec.description}
      </div>
      {planMarkdown && (
        <div className="px-3 pb-2 text-sm text-gray-800">
          <div className="rounded-md border border-gray-200 bg-white px-3 py-2">
            <div className="mb-1 text-[11px] font-semibold uppercase tracking-wide text-gray-500">
              Plan Details
            </div>
            <div className="prose prose-sm max-w-none prose-p:my-1 prose-ul:my-1 prose-ol:my-1 prose-li:my-0.5">
              <ReactMarkdown>{planMarkdown}</ReactMarkdown>
            </div>
          </div>
        </div>
      )}
      <div className="px-3 py-2 flex items-center gap-2 border-t border-gray-200/50">
        <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${
          rec.status === 'suggested' ? 'bg-gray-200 text-gray-600' :
          rec.status === 'accepted' ? 'bg-blue-200 text-blue-700' :
          rec.status === 'in_progress' ? 'bg-yellow-200 text-yellow-700' :
          rec.status === 'completed' ? 'bg-green-200 text-green-700' :
          'bg-gray-200 text-gray-500'
        }`}>
          {rec.status.replace('_', ' ')}
        </span>
        <div className="ml-auto">
          {canSave && (
            <button
              onClick={handleSave}
              disabled={saveToPlan.isPending}
              className={`inline-flex items-center gap-1.5 px-3 py-1 text-xs font-medium rounded-full transition-colors ${
                isWorkout
                  ? 'bg-blue-600 text-white hover:bg-blue-700'
                  : 'bg-green-600 text-white hover:bg-green-700'
              } disabled:opacity-50`}
            >
              {saveToPlan.isPending ? (
                <Loader2 className="w-3 h-3 animate-spin" />
              ) : (
                <Save className="w-3 h-3" />
              )}
              {saveToPlan.isPending ? 'Saving...' : `Save as ${rec.type} plan`}
            </button>
          )}
          {rec.status === 'accepted' && (
            <span className="inline-flex items-center gap-1 text-xs text-green-600 font-medium">
              <CheckCircle2 className="w-3 h-3" /> Saved to plan
            </span>
          )}
        </div>
      </div>
    </div>
  );
}

// ── Audio Play Button ──────────────────────────────────────────────────

function AudioPlayButton({
  audioId,
  userId,
  audioType,
  label,
}: {
  audioId: string;
  userId: string;
  audioType: 'input' | 'output';
  label: string;
}) {
  const [playing, setPlaying] = useState(false);
  const audioRef = useRef<HTMLAudioElement | null>(null);

  const toggle = () => {
    if (playing && audioRef.current) {
      audioRef.current.pause();
      audioRef.current = null;
      setPlaying(false);
      return;
    }
    const url = voiceService.getAudioUrl(audioId, userId, audioType);
    const audio = new Audio(url);
    audioRef.current = audio;
    audio.onended = () => { setPlaying(false); audioRef.current = null; };
    audio.onerror = () => { setPlaying(false); audioRef.current = null; };
    audio.play();
    setPlaying(true);
  };

  return (
    <button
      onClick={toggle}
      className="inline-flex items-center gap-1 text-xs text-gray-400 hover:text-primary-600 transition-colors"
      title={label}
    >
      {playing ? <Pause className="w-3 h-3" /> : <Play className="w-3 h-3" />}
      <span>{label}</span>
    </button>
  );
}

// ── Message Bubble ─────────────────────────────────────────────────────

function MessageBubble({
  message,
  recommendations,
  userId,
  onShowExplanation,
}: {
  message: ChatMessage;
  recommendations?: Recommendation[];
  userId?: string;
  onShowExplanation?: (messageId: string) => void;
}) {
  const isUser = message.role === 'user';
  const isVoice = message.content_type === 'voice';
  const isLiveVoice = message.content_type === 'live_voice';

  return (
    <div className={`flex gap-3 ${isUser ? 'flex-row-reverse' : ''}`}>
      <div className={`w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 ${
        isUser ? 'bg-primary-100' : 'bg-gray-100'
      }`}>
        {isUser ? (
          <UserIcon className="w-4 h-4 text-primary-600" />
        ) : (
          <Bot className="w-4 h-4 text-gray-600" />
        )}
      </div>
      <div className={`max-w-[75%] ${isUser ? 'text-right' : ''}`}>
        <div
          className={`inline-block px-4 py-2 rounded-2xl text-sm ${
            isUser
              ? 'bg-primary-600 text-white rounded-tr-md'
              : 'bg-white border border-gray-200 text-gray-800 rounded-tl-md'
          }`}
        >
          {isVoice && (
            <span className="inline-flex items-center gap-1 text-xs opacity-70 mb-1">
              <Volume2 className="w-3 h-3" /> Voice message
            </span>
          )}
          {isLiveVoice && (
            <span className={`inline-flex items-center gap-1 text-xs mb-1 ${isUser ? 'opacity-70' : 'text-indigo-500 opacity-70'}`}>
              <Radio className="w-3 h-3" /> Live Voice
            </span>
          )}
          {isUser ? (
            <div className="whitespace-pre-wrap">{message.content}</div>
          ) : (
            <div className="prose prose-sm max-w-none prose-p:my-1 prose-ul:my-1.5 prose-ol:my-1.5 prose-li:my-0.5 prose-headings:my-2 prose-strong:text-gray-900 prose-code:text-sm prose-code:bg-gray-100 prose-code:px-1 prose-code:rounded">
              <ReactMarkdown>{message.content}</ReactMarkdown>
            </div>
          )}
        </div>

        {/* Recommendation cards for assistant messages */}
        {!isUser && recommendations && recommendations.length > 0 && userId && (
          <div className="mt-1">
            {recommendations.map((rec) => (
              <RecommendationCard
                key={rec.id}
                rec={rec}
                userId={userId}
                messageContent={message.content}
              />
            ))}
          </div>
        )}

        <div className={`flex items-center gap-2 text-xs text-gray-400 mt-1 ${isUser ? 'justify-end' : ''}`}>
          {new Date(message.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
          {message.metadata?.model && !isUser && (
            <span>{message.metadata.model}</span>
          )}
          {/* Audio replay for user voice input */}
          {isUser && message.metadata?.input_audio_id && userId && (
            <AudioPlayButton
              audioId={message.metadata.input_audio_id}
              userId={userId}
              audioType="input"
              label="Replay voice"
            />
          )}
          {/* Audio replay for AI TTS output */}
          {!isUser && message.metadata?.output_audio_id && userId && (
            <AudioPlayButton
              audioId={message.metadata.output_audio_id}
              userId={userId}
              audioType="output"
              label="Play audio"
            />
          )}
          {/* Explainability info icon for AI messages */}
          {!isUser && message.metadata?.has_explanation && (
            <button
              onClick={() => onShowExplanation?.(message.id)}
              className="inline-flex items-center gap-1 text-gray-400 hover:text-primary-600 transition-colors ml-1"
              title="View how this response was generated"
            >
              <Info className="w-3.5 h-3.5" />
              <span className="hidden sm:inline">How was this generated?</span>
            </button>
          )}
        </div>
      </div>
    </div>
  );
}

// ── AI Context Badge ───────────────────────────────────────────────────

function AIContextBadge({ context }: { context: AIContextSummary }) {
  const [expanded, setExpanded] = useState(false);
  const rulesEvaluated = context.rules_evaluated || [];
  const hasRules = rulesEvaluated.length > 0 || context.rules_applied.length > 0;
  const hasContent = hasRules || context.rag_sources.length > 0 || context.ml_insights_used.length > 0;
  if (!hasContent) return null;

  return (
    <div className="mt-2 text-xs">
      <button
        onClick={() => setExpanded(!expanded)}
        className="flex items-center gap-1 text-gray-400 hover:text-gray-600"
      >
        <Info className="w-3 h-3" />
        {hasRules && <span>{context.rules_applied.length} triggered / {rulesEvaluated.length} rules evaluated</span>}
        {context.rag_sources.length > 0 && <span>{hasRules ? ' | ' : ''}{context.rag_sources.length} sources</span>}
        {context.ml_insights_used.length > 0 && <span>{(hasRules || context.rag_sources.length > 0) ? ' | ' : ''}ML insights</span>}
        <ChevronRight className={`w-3 h-3 transition-transform ${expanded ? 'rotate-90' : ''}`} />
      </button>
      {expanded && (
        <div className="mt-1 p-2 bg-gray-50 rounded-lg space-y-1">
          {hasRules && (
            <div>
              <span className="font-medium text-gray-500">Rules:</span>{' '}
              {context.rules_applied.length > 0
                ? <><span className="text-amber-600">{context.rules_applied.join(', ')}</span> triggered</>
                : 'None triggered'
              }
              {' '}out of {rulesEvaluated.length} evaluated
            </div>
          )}
          {context.ml_insights_used.length > 0 && (
            <div><span className="font-medium text-gray-500">ML Insights:</span> {context.ml_insights_used.join(', ')}</div>
          )}
          {context.rag_sources.length > 0 && (
            <div><span className="font-medium text-gray-500">RAG Sources:</span> {context.rag_sources.join(', ')}</div>
          )}
        </div>
      )}
    </div>
  );
}

// ── Streaming Activity Timeline ────────────────────────────────────────

function ActivityIcon({ name, status }: { name: string; status: ChatStreamActivity['status'] }) {
  const baseClass = `w-3.5 h-3.5 ${
    status === 'error' ? 'text-red-500' : status === 'complete' ? 'text-green-600' : 'text-gray-500'
  }`;

  if (status === 'start') return <Loader2 className={`${baseClass} animate-spin`} />;
  if (status === 'error') return <AlertTriangle className={baseClass} />;
  if (status === 'complete') return <CheckCircle2 className={baseClass} />;

  switch (name) {
    case 'intent_analyzer':
      return <Brain className={baseClass} />;
    case 'user_context':
      return <Database className={baseClass} />;
    case 'safety_rules':
    case 'ml_rules_recheck':
      return <Shield className={baseClass} />;
    case 'health_intelligence':
      return <Cpu className={baseClass} />;
    case 'knowledge_evidence':
      return <FileText className={baseClass} />;
    case 'coach_synthesizer':
      return <Sparkles className={baseClass} />;
    default:
      return <Bot className={baseClass} />;
  }
}

function ActivityJsonBlock({
  label,
  value,
  tone = 'default',
}: {
  label: string;
  value: Record<string, unknown>;
  tone?: 'default' | 'error';
}) {
  return (
    <div className="space-y-1.5">
      <div
        className={`text-[10px] font-mono uppercase tracking-wide ${
          tone === 'error' ? 'text-red-600' : 'text-gray-500'
        }`}
      >
        {label}
      </div>
      <pre
        className={`text-[11px] leading-5 font-mono border rounded-sm p-2 overflow-auto max-h-52 whitespace-pre-wrap break-words ${
          tone === 'error'
            ? 'bg-red-50 border-red-200 text-red-800'
            : 'bg-gray-50 border-gray-200 text-gray-800'
        }`}
      >
        {JSON.stringify(value, null, 2)}
      </pre>
    </div>
  );
}

function StreamActivityPanel({
  activities,
  isActive,
  title = 'Agent Activity',
  defaultExpanded = true,
}: {
  activities: ChatStreamActivity[];
  isActive: boolean;
  title?: string;
  defaultExpanded?: boolean;
}) {
  const [expanded, setExpanded] = useState(defaultExpanded || isActive);
  const [expandedRows, setExpandedRows] = useState<Record<string, boolean>>({});

  useEffect(() => {
    if (isActive) {
      setExpanded(true);
    }
  }, [isActive]);

  useEffect(() => {
    setExpandedRows((prev) => {
      const next: Record<string, boolean> = { ...prev };
      for (const activity of activities) {
        if (!(activity.id in next)) {
          next[activity.id] = isActive || activity.status === 'error' || activity.status === 'start';
        }
      }
      for (const id of Object.keys(next)) {
        if (!activities.some((activity) => activity.id === id)) {
          delete next[id];
        }
      }
      return next;
    });
  }, [activities, isActive]);

  if (!activities.length) return null;

  return (
    <div className="flex gap-3">
      <div className="w-8 h-8 rounded-full bg-gray-100 flex items-center justify-center flex-shrink-0">
        <Cpu className="w-4 h-4 text-gray-600" />
      </div>
      <div className="w-full max-w-[85%]">
        <div className="border border-gray-200 bg-white rounded-sm overflow-hidden shadow-sm">
          <button
            type="button"
            className="w-full flex items-center justify-between gap-2 px-3 py-2 border-b border-gray-200 bg-gray-50 hover:bg-gray-100"
            onClick={() => setExpanded((prev) => !prev)}
          >
            <span className="flex items-center gap-2 text-[11px] font-mono uppercase tracking-wide text-gray-800">
              <span>{title}</span>
              <span className="text-gray-500">({activities.length})</span>
            </span>
            <span className="flex items-center gap-2 text-gray-500">
              {isActive && (
                <span className="inline-flex items-center gap-1 text-[10px] font-mono uppercase tracking-wide">
                  <Loader2 className="w-3 h-3 animate-spin" />
                  Running
                </span>
              )}
              <ChevronRight className={`w-3.5 h-3.5 transition-transform ${expanded ? 'rotate-90' : ''}`} />
            </span>
          </button>
          {expanded && (
            <div className="px-3 py-2">
              <div className="relative pl-6 space-y-2">
                <div className="absolute left-[9px] top-1 bottom-1 w-px bg-gray-300" />
                {activities.map((activity) => (
                  <div key={activity.id} className="relative">
                    <span
                      className={`absolute -left-[18px] top-2 w-2.5 h-2.5 rounded-full border ${
                        activity.status === 'error'
                          ? 'bg-red-500 border-red-300'
                          : activity.status === 'complete'
                            ? 'bg-green-500 border-green-300'
                            : 'bg-blue-500 border-blue-300'
                      }`}
                    />
                    <div className="border border-gray-200 bg-white rounded-sm overflow-hidden">
                      <button
                        type="button"
                        className="w-full flex items-start justify-between gap-2 px-2.5 py-2 text-left hover:bg-gray-50"
                        onClick={() => setExpandedRows((prev) => ({ ...prev, [activity.id]: !prev[activity.id] }))}
                      >
                        <div className="min-w-0 flex items-start gap-2">
                          <ActivityIcon name={activity.name} status={activity.status} />
                          <div className="min-w-0">
                            <p className="text-xs font-semibold text-gray-900 truncate">{activity.label || activity.name}</p>
                            <p className="text-xs text-gray-700">{activity.message}</p>
                            {activity.output_summary && (
                              <p className="text-[11px] text-gray-500 mt-0.5">{activity.output_summary}</p>
                            )}
                          </div>
                        </div>
                        <div className="flex items-center gap-2 flex-shrink-0">
                          {(activity.duration_ms || activity.fallback_used) && (
                            <div className="text-[10px] font-mono text-gray-500 text-right whitespace-nowrap">
                              {activity.duration_ms ? `${Math.round(activity.duration_ms)}ms` : ''}
                              {activity.fallback_used ? (
                                <div className="text-[10px] text-amber-700 mt-0.5">fallback</div>
                              ) : null}
                            </div>
                          )}
                          <ChevronRight
                            className={`w-3.5 h-3.5 text-gray-500 transition-transform ${
                              expandedRows[activity.id] ? 'rotate-90' : ''
                            }`}
                          />
                        </div>
                      </button>

                      {expandedRows[activity.id] && (
                        <div className="border-t border-gray-200 px-2.5 py-2 space-y-2 bg-gray-50">
                          {activity.input && <ActivityJsonBlock label="Tool Input" value={activity.input} />}
                          {activity.output && <ActivityJsonBlock label="Tool Output" value={activity.output} />}
                          {activity.error_message && (
                            <ActivityJsonBlock
                              label="Error"
                              value={{ message: activity.error_message }}
                              tone="error"
                            />
                          )}
                        </div>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

// ── Explainability Modal ──────────────────────────────────────────────

type ExplainTab = 'overview' | 'rules' | 'ml' | 'rag' | 'llm';

function StageTimingBar({ stages }: { stages: PipelineExplanation['pipeline_stages'] }) {
  const total = stages.reduce((sum, s) => sum + s.duration_ms, 0) || 1;
  const colors: Record<string, string> = {
    rules_engine: 'bg-amber-500',
    ml_insights: 'bg-purple-500',
    rag_context: 'bg-blue-500',
    llm_generation: 'bg-green-500',
  };
  const labels: Record<string, string> = {
    rules_engine: 'Rules',
    ml_insights: 'ML',
    rag_context: 'RAG',
    llm_generation: 'LLM',
  };

  return (
    <div>
      <div className="flex rounded-full overflow-hidden h-3 bg-gray-100">
        {stages.map((s) => (
          <div
            key={s.stage_name}
            className={`${colors[s.stage_name] || 'bg-gray-400'} ${s.fallback_used ? 'opacity-50' : ''}`}
            style={{ width: `${(s.duration_ms / total) * 100}%` }}
            title={`${labels[s.stage_name] || s.stage_name}: ${s.duration_ms.toFixed(0)}ms${s.fallback_used ? ' (fallback)' : ''}`}
          />
        ))}
      </div>
      <div className="flex justify-between mt-1 text-[10px] text-gray-400">
        {stages.map((s) => (
          <span key={s.stage_name} className="flex items-center gap-1">
            <span className={`inline-block w-2 h-2 rounded-full ${colors[s.stage_name] || 'bg-gray-400'}`} />
            {labels[s.stage_name] || s.stage_name} {s.duration_ms.toFixed(0)}ms
            {s.fallback_used && <AlertTriangle className="w-2.5 h-2.5 text-amber-500" />}
          </span>
        ))}
      </div>
    </div>
  );
}

function OverviewTab({ e }: { e: PipelineExplanation }) {
  const profile = e.user_profile_used as Record<string, unknown>;
  const health = e.health_data_used;
  const detailedGoals = (profile.detailed_goals || []) as Array<Record<string, unknown>>;
  const latestWeight = profile.latest_weight as Record<string, unknown> | null;
  const recentActivity = profile.recent_activity as Record<string, unknown> | null;
  const recentSleep = profile.recent_sleep as Record<string, unknown> | null;
  const recentWorkouts = (profile.recent_workouts || []) as Array<Record<string, unknown>>;
  const recentNutrition = (profile.recent_nutrition || []) as Array<Record<string, unknown>>;
  const healthTrends = profile.health_trends_7d as Record<string, unknown> | null;

  return (
    <div className="space-y-4">
      {/* Query & Context */}
      <div>
        <h4 className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-1">Input</h4>
        <div className="bg-gray-50 rounded-lg p-3 text-sm">
          <p className="text-gray-800">&ldquo;{e.input_query}&rdquo;</p>
          <span className="inline-block mt-1 px-2 py-0.5 bg-primary-100 text-primary-700 text-xs rounded-full font-medium">
            {e.context_type}
          </span>
        </div>
      </div>

      {/* Timing */}
      <div>
        <h4 className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">
          Pipeline Timing ({e.total_response_time_ms.toFixed(0)}ms total)
        </h4>
        <StageTimingBar stages={e.pipeline_stages} />
      </div>

      {/* User Profile */}
      <div>
        <h4 className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-1">User Profile</h4>
        <div className="bg-gray-50 rounded-lg p-3 text-sm space-y-1">
          {!!profile.fitness_level && <div><span className="text-gray-500">Fitness Level:</span> {String(profile.fitness_level)}</div>}
          {Array.isArray(profile.goals) && profile.goals.length > 0 && (
            <div><span className="text-gray-500">Goals:</span> {(profile.goals as string[]).join(', ')}</div>
          )}
          {!!profile.fitness_targets && Object.keys(profile.fitness_targets as object).length > 0 && (
            <div><span className="text-gray-500">Targets:</span> {Object.entries(profile.fitness_targets as Record<string, unknown>).map(([k, v]) => `${k}: ${String(v)}`).join(', ')}</div>
          )}
          {latestWeight && (
            <div><span className="text-gray-500">Weight:</span> {String(latestWeight.weight_kg)} kg (BMI {String(latestWeight.bmi)}){latestWeight.fat_pct ? `, ${String(latestWeight.fat_pct)}% body fat` : ''}</div>
          )}
          {!profile.fitness_level && !latestWeight && <p className="text-gray-400 italic">No profile data available</p>}
        </div>
      </div>

      {/* Detailed Goals */}
      {detailedGoals.length > 0 && (
        <div>
          <h4 className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-1">Active Goals</h4>
          <div className="space-y-2">
            {detailedGoals.map((g, i) => (
              <div key={i} className="bg-gray-50 rounded-lg p-3 text-sm">
                <div className="flex items-center justify-between">
                  <span className="font-medium text-gray-800">{String(g.title)}</span>
                  <span className="text-xs px-2 py-0.5 bg-blue-100 text-blue-700 rounded-full">{String(g.goal_type || 'general')}</span>
                </div>
                {g.target_value != null && (
                  <div className="mt-1 text-xs text-gray-500">
                    Target: {String(g.target_value)} {String(g.target_unit || '')} | Current: {String(g.current_value)}
                    {!!g.target_date && <> | Due: {String(g.target_date)}</>}
                  </div>
                )}
                {g.progress_pct != null && (
                  <div className="mt-1.5 flex items-center gap-2">
                    <div className="flex-1 bg-gray-200 rounded-full h-1.5">
                      <div className="h-1.5 rounded-full bg-blue-500" style={{ width: `${Math.min(Number(g.progress_pct), 100)}%` }} />
                    </div>
                    <span className="text-xs font-medium">{String(g.progress_pct)}%</span>
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Health Constraints */}
      <div>
        <h4 className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-1">Health Constraints</h4>
        <div className="bg-gray-50 rounded-lg p-3 text-sm space-y-1">
          {health.medical_conditions.length > 0 && (
            <div><span className="text-gray-500">Medical Conditions:</span> {health.medical_conditions.join(', ')}</div>
          )}
          {health.injuries.length > 0 && (
            <div className="text-red-600"><span className="text-gray-500">Injuries:</span> {health.injuries.join(', ')}</div>
          )}
          {health.allergies.length > 0 && (
            <div><span className="text-gray-500">Allergies:</span> {health.allergies.join(', ')}</div>
          )}
          {health.dietary_restrictions.length > 0 && (
            <div><span className="text-gray-500">Dietary Restrictions:</span> {health.dietary_restrictions.join(', ')}</div>
          )}
          {health.medical_conditions.length === 0 && health.injuries.length === 0 &&
           health.allergies.length === 0 && health.dietary_restrictions.length === 0 && (
            <p className="text-gray-400 italic">No health constraints detected</p>
          )}
        </div>
      </div>

      {/* Recent Activity & Sleep */}
      {(recentActivity || recentSleep || healthTrends) && (
        <div>
          <h4 className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-1">Recent Health Data</h4>
          <div className="grid grid-cols-2 gap-2">
            {recentActivity && (
              <div className="bg-gray-50 rounded-lg p-3 text-sm">
                <div className="text-xs text-gray-500 mb-1">Activity ({String(recentActivity.days_tracked)}d avg)</div>
                <div className="text-lg font-semibold text-blue-600">{String(recentActivity.avg_steps)}</div>
                <div className="text-xs text-gray-500">steps/day</div>
                <div className="mt-1 text-xs">
                  <span className="text-gray-600">{String(recentActivity.avg_calories)} cal</span>
                  <span className="text-gray-400 mx-1">|</span>
                  <span className="text-green-600">{String(recentActivity.avg_very_active_minutes)} active min</span>
                </div>
              </div>
            )}
            {recentSleep && (
              <div className="bg-gray-50 rounded-lg p-3 text-sm">
                <div className="text-xs text-gray-500 mb-1">Sleep ({String(recentSleep.days_tracked)}d avg)</div>
                <div className="text-lg font-semibold text-indigo-600">{(Number(recentSleep.avg_minutes_asleep) / 60).toFixed(1)}h</div>
                <div className="text-xs text-gray-500">per night</div>
                <div className="mt-1 text-xs text-gray-500">
                  {(Number(recentSleep.avg_time_in_bed) / 60).toFixed(1)}h avg time in bed
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Recent Workouts */}
      {recentWorkouts.length > 0 && (
        <div>
          <h4 className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-1">Recent Workouts</h4>
          <div className="space-y-1">
            {recentWorkouts.slice(0, 3).map((w, i) => (
              <div key={i} className="bg-gray-50 rounded-lg px-3 py-2 text-xs flex items-center justify-between">
                <span className="font-medium">{String(w.type || 'workout')}</span>
                <span className="text-gray-500">
                  {String(w.duration_minutes || '?')} min
                  {w.difficulty_rating ? ` · ${String(w.difficulty_rating)}/5` : ''}
                  {w.completed_at ? ` · ${String(w.completed_at).slice(0, 10)}` : ''}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Recent Nutrition */}
      {recentNutrition.length > 0 && (
        <div>
          <h4 className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-1">Recent Nutrition</h4>
          <div className="space-y-1">
            {recentNutrition.slice(0, 3).map((n, i) => (
              <div key={i} className="bg-gray-50 rounded-lg px-3 py-2 text-xs flex items-center justify-between">
                <span className="font-medium">{String(n.meal_type || 'meal')}</span>
                <span className="text-gray-500">
                  {String(n.total_calories || '?')} cal
                  {n.protein_grams ? ` · P:${String(n.protein_grams)}g` : ''}
                  {n.carbs_grams ? ` C:${String(n.carbs_grams)}g` : ''}
                  {n.fat_grams ? ` F:${String(n.fat_grams)}g` : ''}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

function RulesTab({ e }: { e: PipelineExplanation }) {
  const rules = e.rules_explanation;
  const triggered = rules.triggered_rules || [];
  const allEvaluated = rules.all_evaluated_rules || [];
  const constraints = rules.constraints_evaluated || [];
  const reasons = rules.evaluation_reasons || {};
  const triggeredIds = new Set(triggered.map((r: Record<string, unknown>) => String(r.id)));

  // Sort rules: triggered first, then by severity (critical > warning > info), then alphabetically
  const severityOrder: Record<string, number> = { critical: 0, warning: 1, info: 2 };
  const sortedRules = [...allEvaluated].sort((a, b) => {
    const aTriggered = triggeredIds.has(String(a.id)) ? 0 : 1;
    const bTriggered = triggeredIds.has(String(b.id)) ? 0 : 1;
    if (aTriggered !== bTriggered) return aTriggered - bTriggered;
    const sa = severityOrder[String(a.severity)] ?? 3;
    const sb = severityOrder[String(b.severity)] ?? 3;
    if (sa !== sb) return sa - sb;
    return String(a.name).localeCompare(String(b.name));
  });

  // Group rules by category (first context_type)
  const grouped = new Map<string, typeof sortedRules>();
  for (const rule of sortedRules) {
    const types = rule.context_types as string[] | undefined;
    const category: string = (Array.isArray(types) && types.length > 0 ? types[0] : undefined) ?? 'general';
    if (!grouped.has(category)) grouped.set(category, []);
    grouped.get(category)!.push(rule);
  }

  const categoryLabels: Record<string, string> = {
    workout: 'Workout', nutrition: 'Nutrition', recovery: 'Recovery',
    safety: 'Safety', general: 'General', all: 'All Contexts',
  };

  return (
    <div className="space-y-4">
      {/* Summary Bar */}
      <div className="flex items-center gap-3 p-3 rounded-lg bg-gray-50 border border-gray-200">
        <Shield className="w-5 h-5 text-primary-600" />
        <div className="flex-1">
          <span className="text-sm font-semibold text-gray-800">
            {triggered.length} of {allEvaluated.length} rules triggered
          </span>
          <span className="text-xs text-gray-400 ml-2">
            | {(rules.evaluation_time_ms || 0).toFixed(0)}ms
          </span>
        </div>
        {constraints.length > 0 && (
          <span className="text-xs text-gray-500">{constraints.length} constraints</span>
        )}
      </div>

      {/* Safety Warnings */}
      {(rules.safety_warnings || []).length > 0 && (
        <div>
          <h4 className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">Safety Warnings</h4>
          <div className="space-y-1">
            {rules.safety_warnings.map((w: string, i: number) => (
              <div key={i} className="flex items-start gap-2 text-sm text-amber-700 bg-amber-50 rounded-lg p-2">
                <AlertTriangle className="w-4 h-4 flex-shrink-0 mt-0.5" />
                {w}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Blocked Actions */}
      {(rules.blocked_actions || []).length > 0 && (
        <div>
          <h4 className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">Blocked Actions</h4>
          <div className="space-y-1">
            {rules.blocked_actions.map((a: string, i: number) => (
              <div key={i} className="flex items-center gap-2 text-sm text-red-700 bg-red-50 rounded-lg p-2">
                <XCircle className="w-4 h-4 flex-shrink-0" />
                {a}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Health Constraints */}
      {constraints.length > 0 && (
        <div>
          <h4 className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">
            Health Constraints Evaluated ({constraints.length})
          </h4>
          <div className="flex flex-wrap gap-1.5">
            {constraints.map((c: Record<string, unknown>, i: number) => (
              <span key={i} className="inline-flex items-center gap-1 text-xs px-2 py-1 bg-gray-100 text-gray-600 rounded-full">
                {String(c.name)}
              </span>
            ))}
          </div>
        </div>
      )}

      {/* All Evaluated Rules - Grouped by Category */}
      {sortedRules.length > 0 && (
        <div>
          <h4 className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">
            All Evaluated Rules ({allEvaluated.length})
          </h4>
          <div className="space-y-3">
            {Array.from(grouped.entries()).map(([category, categoryRules]) => (
              <div key={category}>
                <div className="flex items-center gap-2 mb-1.5">
                  <span className="text-[10px] font-semibold uppercase tracking-wider text-gray-400">
                    {categoryLabels[category] || category}
                  </span>
                  <span className="text-[10px] text-gray-300">
                    ({categoryRules.filter((r: Record<string, unknown>) => triggeredIds.has(String(r.id))).length}/{categoryRules.length})
                  </span>
                  <div className="flex-1 border-t border-gray-100" />
                </div>
                <div className="space-y-1.5">
                  {categoryRules.map((rule: Record<string, unknown>, i: number) => {
                    const wasTriggered = triggeredIds.has(String(rule.id));
                    const reason = reasons[String(rule.id)];
                    return (
                      <div
                        key={i}
                        className={`rounded-lg p-2.5 border text-xs ${
                          wasTriggered
                            ? 'bg-amber-50 border-amber-200'
                            : 'bg-gray-50 border-gray-100'
                        }`}
                      >
                        <div className="flex items-center gap-2 flex-wrap">
                          <span className={`w-2 h-2 rounded-full flex-shrink-0 ${
                            wasTriggered ? 'bg-amber-500' : 'bg-gray-300'
                          }`} />
                          <span className={`font-medium ${wasTriggered ? 'text-gray-800' : 'text-gray-500'}`}>
                            {String(rule.name)}
                          </span>
                          <span className={`text-[10px] px-1.5 py-0.5 rounded-full font-medium ${
                            rule.severity === 'critical' ? 'bg-red-100 text-red-700' :
                            rule.severity === 'warning' ? 'bg-amber-100 text-amber-700' :
                            'bg-blue-100 text-blue-700'
                          }`}>
                            {String(rule.severity)}
                          </span>
                          {wasTriggered ? (
                            <span className="text-[10px] px-1.5 py-0.5 rounded-full font-medium bg-green-100 text-green-700">
                              triggered
                            </span>
                          ) : (
                            <span className="text-[10px] px-1.5 py-0.5 rounded-full font-medium bg-gray-100 text-gray-400">
                              not triggered
                            </span>
                          )}
                        </div>
                        <p className={`mt-1 ml-4 ${wasTriggered ? 'text-gray-600' : 'text-gray-400'}`}>
                          {String(rule.description)}
                        </p>
                        {reason && (
                          <p className={`mt-1 ml-4 italic ${
                            wasTriggered ? 'text-green-600' : 'text-orange-400'
                          }`}>
                            {wasTriggered ? 'Matched: ' : 'Not matched: '}{reason}
                          </p>
                        )}
                        {!!rule.message && wasTriggered && (
                          <p className="mt-1 ml-4 text-gray-500 italic">&ldquo;{String(rule.message)}&rdquo;</p>
                        )}
                      </div>
                    );
                  })}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {sortedRules.length === 0 && (
        <p className="text-sm text-gray-400 italic">No rules were evaluated for this query</p>
      )}
    </div>
  );
}

function MLTab({ e }: { e: PipelineExplanation }) {
  const ml = e.ml_explanation;
  const wp = ml.workout_prediction;
  const ra = ml.risk_assessment;
  const diag = ml.diagnostics;
  const [expandedModels, setExpandedModels] = useState<Set<string>>(new Set());
  const [allExpanded, setAllExpanded] = useState(false);

  const toggleModel = (name: string) => {
    setExpandedModels((prev) => {
      const next = new Set(prev);
      if (next.has(name)) next.delete(name);
      else next.add(name);
      return next;
    });
  };

  const toggleAll = () => {
    if (allExpanded) {
      setExpandedModels(new Set());
      setAllExpanded(false);
    } else {
      setExpandedModels(new Set(diag?.model_evaluations.map((m) => m.model_name) || []));
      setAllExpanded(true);
    }
  };

  const statusBadge = (status: string) => {
    const styles: Record<string, string> = {
      evaluated: 'bg-green-100 text-green-700',
      fallback: 'bg-amber-100 text-amber-700',
      skipped: 'bg-gray-100 text-gray-600',
      error: 'bg-red-100 text-red-700',
    };
    return (
      <span className={`text-[10px] font-medium px-1.5 py-0.5 rounded-full ${styles[status] || styles.skipped}`}>
        {status}
      </span>
    );
  };

  const evaluatedCount = diag?.model_evaluations.filter((m) => m.status === 'evaluated').length || 0;
  const totalCount = diag?.model_evaluations.length || 0;

  return (
    <div className="space-y-4">
      {/* Section A: Service Status Banner */}
      {diag ? (
        <div className="bg-gray-50 rounded-lg p-3 text-xs space-y-2">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <span className={`w-2 h-2 rounded-full ${diag.ml_service_called ? 'bg-green-500' : 'bg-red-500'}`} />
              <span className="font-medium text-gray-700">
                {diag.ml_service_called ? 'ML Service Called' : 'ML Service Not Called'}
              </span>
            </div>
            <span className="text-gray-500">{diag.ml_service_response_time_ms.toFixed(0)} ms</span>
          </div>
          <div className="flex flex-wrap gap-3 text-gray-500">
            <span>
              Notebook Models:{' '}
              <span className={diag.notebook_models_loaded ? 'text-green-600 font-medium' : 'text-gray-400'}>
                {diag.notebook_models_loaded ? 'Loaded' : 'Not loaded'}
              </span>
            </span>
            <span>
              LightGBM:{' '}
              <span className="font-medium">
                {[diag.lgbm_models_loaded.adherence, diag.lgbm_models_loaded.fatigue, diag.lgbm_models_loaded.intervention].filter(Boolean).length}/3 loaded
              </span>
            </span>
          </div>
        </div>
      ) : (
        <p className="text-xs text-gray-400 italic">Diagnostics not available (older response)</p>
      )}

      {/* Section B: Summary + Recommendations */}
      <div>
        <h4 className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-1">Insights Summary</h4>
        <p className="text-sm text-gray-700 bg-gray-50 rounded-lg p-3">{ml.insights_summary || 'No insights available'}</p>
      </div>

      {ml.key_recommendations.length > 0 && (
        <div>
          <h4 className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">ML Recommendations</h4>
          <ul className="space-y-1">
            {ml.key_recommendations.map((rec, i) => (
              <li key={i} className="flex items-start gap-2 text-sm text-gray-700">
                <Brain className="w-4 h-4 text-purple-500 flex-shrink-0 mt-0.5" />
                {rec}
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Workout Prediction */}
      {wp && (
        <div>
          <h4 className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">Workout Prediction</h4>
          <div className="bg-gray-50 rounded-lg p-3 space-y-2 text-sm">
            <div className="flex items-center justify-between">
              <span className="text-gray-500">Optimal Intensity</span>
              <div className="flex items-center gap-2">
                <div className="w-24 bg-gray-200 rounded-full h-2">
                  <div className="bg-purple-500 h-2 rounded-full" style={{ width: `${wp.optimal_intensity * 100}%` }} />
                </div>
                <span className="font-medium">{(wp.optimal_intensity * 100).toFixed(0)}%</span>
              </div>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-500">Duration</span>
              <span className="font-medium">{wp.recommended_duration_minutes} min</span>
            </div>
            {wp.muscle_group_priorities.length > 0 && (
              <div>
                <span className="text-gray-500">Priority Muscles:</span>
                <div className="flex flex-wrap gap-1 mt-1">
                  {wp.muscle_group_priorities.map((m, i) => (
                    <span key={i} className="text-xs px-2 py-0.5 bg-purple-100 text-purple-700 rounded-full">{m}</span>
                  ))}
                </div>
              </div>
            )}
            {wp.avoid_exercises.length > 0 && (
              <div>
                <span className="text-gray-500">Avoid:</span>
                <div className="flex flex-wrap gap-1 mt-1">
                  {wp.avoid_exercises.map((ex, i) => (
                    <span key={i} className="text-xs px-2 py-0.5 bg-red-100 text-red-700 rounded-full">{ex}</span>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Risk Assessment */}
      {ra && (
        <div>
          <h4 className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">Risk Assessment</h4>
          <div className="bg-gray-50 rounded-lg p-3 space-y-2 text-sm">
            {[
              { label: 'Injury Risk', value: ra.injury_risk, color: 'bg-red-500' },
              { label: 'Fatigue Level', value: ra.fatigue_level, color: 'bg-amber-500' },
              { label: 'Recovery Status', value: ra.recovery_status, color: 'bg-green-500' },
            ].map(({ label, value, color }) => (
              <div key={label} className="flex items-center justify-between">
                <span className="text-gray-500">{label}</span>
                <div className="flex items-center gap-2">
                  <div className="w-24 bg-gray-200 rounded-full h-2">
                    <div className={`${color} h-2 rounded-full`} style={{ width: `${value * 100}%` }} />
                  </div>
                  <span className="font-medium w-10 text-right">{(value * 100).toFixed(0)}%</span>
                </div>
              </div>
            ))}
            {ra.risk_factors.length > 0 && (
              <div className="pt-1 border-t border-gray-200">
                <span className="text-gray-500 text-xs">Risk Factors:</span>
                {ra.risk_factors.map((f, i) => (
                  <span key={i} className="block text-xs text-red-600 mt-0.5">- {f}</span>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* Section C: Model Evaluations (collapsible) */}
      {diag && diag.model_evaluations.length > 0 && (
        <div>
          <div className="flex items-center justify-between mb-2">
            <h4 className="text-xs font-semibold text-gray-500 uppercase tracking-wide">
              Model Evaluations ({evaluatedCount}/{totalCount} evaluated)
            </h4>
            <button
              onClick={toggleAll}
              className="text-[10px] text-primary-600 hover:text-primary-700 font-medium"
            >
              {allExpanded ? 'Collapse all' : 'Expand all'}
            </button>
          </div>
          <div className="space-y-1">
            {diag.model_evaluations.map((model) => {
              const isOpen = expandedModels.has(model.model_name);
              return (
                <div key={model.model_name} className="border border-gray-200 rounded-lg overflow-hidden">
                  <button
                    onClick={() => toggleModel(model.model_name)}
                    className="w-full flex items-center gap-2 px-3 py-2 text-left hover:bg-gray-50 transition-colors"
                  >
                    <ChevronRight
                      className={`w-3.5 h-3.5 text-gray-400 flex-shrink-0 transition-transform duration-200 ${isOpen ? 'rotate-90' : ''}`}
                    />
                    {statusBadge(model.status)}
                    <span className="text-xs font-medium text-gray-700 flex-1 truncate">{model.display_name}</span>
                    <span className="text-[10px] text-gray-400 truncate max-w-[180px]">{model.reason}</span>
                  </button>
                  <div
                    className={`transition-all duration-200 overflow-hidden ${isOpen ? 'max-h-64' : 'max-h-0'}`}
                  >
                    <div className="px-3 pb-3 pt-1 border-t border-gray-100 space-y-2 text-xs">
                      <div>
                        <span className="text-gray-500 font-medium">Input Data: </span>
                        <span className="text-gray-600">{model.input_data_available}</span>
                      </div>
                      <div>
                        <span className="text-gray-500 font-medium">Reason: </span>
                        <span className="text-gray-600">{model.reason}</span>
                      </div>
                      {Object.keys(model.output).length > 0 && (
                        <div>
                          <span className="text-gray-500 font-medium">Output:</span>
                          <div className="mt-1 bg-gray-50 rounded p-2 font-mono text-[10px] text-gray-600 space-y-0.5">
                            {Object.entries(model.output).map(([k, v]) => (
                              <div key={k}>
                                <span className="text-gray-400">{k}:</span>{' '}
                                <span className="text-gray-700">
                                  {typeof v === 'object' ? JSON.stringify(v) : String(v)}
                                </span>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Section D: Data Quality (enhanced) */}
      <div className="space-y-2">
        <div className="flex items-center gap-3 text-xs">
          <span className="text-gray-500 font-medium">Data Quality</span>
          <div className="flex-1 bg-gray-200 rounded-full h-1.5">
            <div
              className="bg-purple-500 h-1.5 rounded-full transition-all"
              style={{ width: `${ml.data_quality_score * 100}%` }}
            />
          </div>
          <span className="text-gray-600 font-medium">{(ml.data_quality_score * 100).toFixed(0)}%</span>
        </div>
        {diag && (
          <p className="text-[10px] text-gray-400">
            {evaluatedCount} of {totalCount} models received meaningful data
          </p>
        )}
        {ml.predictions_summary && (
          <div className="text-[10px] text-gray-500">
            <span className="font-medium">Status:</span> {ml.predictions_summary.overall_status}
            {ml.predictions_summary.alerts.length > 0 && (
              <span> &middot; {ml.predictions_summary.alerts.length} alert(s)</span>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

function RAGTab({ e }: { e: PipelineExplanation }) {
  const rag = e.rag_explanation;

  return (
    <div className="space-y-4">
      <div className="flex items-center gap-3 text-xs text-gray-400">
        <span>{rag.total_results_found} results found</span>
        <span>{rag.retrieval_time_ms.toFixed(0)}ms retrieval time</span>
      </div>

      {rag.search_results.length === 0 ? (
        <p className="text-sm text-gray-400 italic">No knowledge sources retrieved</p>
      ) : (
        <div className="space-y-2">
          {rag.search_results.map((result, i) => (
            <div key={i} className="bg-gray-50 rounded-lg p-3 border border-gray-100">
              <div className="flex items-center justify-between mb-1">
                <div className="flex items-center gap-2">
                  <FileText className="w-4 h-4 text-blue-500" />
                  <span className="text-sm font-medium text-gray-800">{result.title}</span>
                </div>
                <div className="flex items-center gap-1">
                  <div className="w-16 bg-gray-200 rounded-full h-1.5">
                    <div className="bg-blue-500 h-1.5 rounded-full" style={{ width: `${result.relevance_score * 100}%` }} />
                  </div>
                  <span className="text-[10px] text-gray-400">{(result.relevance_score * 100).toFixed(0)}%</span>
                </div>
              </div>
              <p className="text-xs text-gray-600 line-clamp-3">{result.content.substring(0, 200)}{result.content.length > 200 ? '...' : ''}</p>
              <span className="inline-block mt-1 text-[10px] px-1.5 py-0.5 bg-blue-100 text-blue-600 rounded">{result.source}</span>
            </div>
          ))}
        </div>
      )}

      {rag.sources_used.length > 0 && (
        <div>
          <h4 className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-1">Sources Referenced</h4>
          <div className="flex flex-wrap gap-1.5">
            {rag.sources_used.map((s, i) => (
              <span key={i} className="text-xs px-2 py-0.5 bg-blue-50 text-blue-600 rounded-full">{s}</span>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

function LLMTab({ e }: { e: PipelineExplanation }) {
  const llm = e.llm_explanation;
  const llmStage = e.pipeline_stages.find((s) => s.stage_name === 'llm_generation');

  return (
    <div className="space-y-4">
      {/* Provider & Model */}
      <div className="flex gap-4">
        <div className="flex-1 bg-gray-50 rounded-lg p-3">
          <div className="text-xs text-gray-500 mb-0.5">Provider</div>
          <div className="text-sm font-medium text-gray-800 capitalize">{llm.provider || 'Unknown'}</div>
        </div>
        <div className="flex-1 bg-gray-50 rounded-lg p-3">
          <div className="text-xs text-gray-500 mb-0.5">Model</div>
          <div className="text-sm font-medium text-gray-800">{llm.model_name || 'Unknown'}</div>
        </div>
        {llmStage && (
          <div className="flex-1 bg-gray-50 rounded-lg p-3">
            <div className="text-xs text-gray-500 mb-0.5">Generation Time</div>
            <div className="text-sm font-medium text-gray-800">{llmStage.duration_ms.toFixed(0)}ms</div>
          </div>
        )}
      </div>

      {/* Prompt Sections */}
      <div>
        <h4 className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">Prompt Sections Included</h4>
        <div className="flex flex-wrap gap-1.5">
          {llm.prompt_sections_included.map((section, i) => (
            <span key={i} className="inline-flex items-center gap-1 text-xs px-2 py-1 bg-green-50 text-green-700 rounded-full">
              <CheckCircle2 className="w-3 h-3" />
              {section.replace(/_/g, ' ')}
            </span>
          ))}
        </div>
      </div>

      {/* Context Summary */}
      <div>
        <h4 className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-1">Prompt Context Summary</h4>
        <p className="text-sm text-gray-700 bg-gray-50 rounded-lg p-3">{llm.prompt_context_summary}</p>
      </div>

      {/* Fallback Warning */}
      {llmStage?.fallback_used && (
        <div className="flex items-start gap-2 text-sm text-amber-700 bg-amber-50 rounded-lg p-3">
          <AlertTriangle className="w-4 h-4 flex-shrink-0 mt-0.5" />
          <div>
            <div className="font-medium">Fallback response used</div>
            <p className="text-xs mt-0.5">{llmStage.error_message || 'LLM generation failed, a fallback response was provided.'}</p>
          </div>
        </div>
      )}
    </div>
  );
}

function ExplainabilityModal({
  userId,
  messageId,
  onClose,
}: {
  userId: string;
  messageId: string;
  onClose: () => void;
}) {
  const { data: explanation, isLoading, error } = useMessageExplanation(userId, messageId);
  const [activeTab, setActiveTab] = useState<ExplainTab>('overview');

  const tabs: { id: ExplainTab; label: string; icon: React.ReactNode }[] = [
    { id: 'overview', label: 'Overview', icon: <BookOpen className="w-3.5 h-3.5" /> },
    { id: 'rules', label: 'Rules', icon: <Shield className="w-3.5 h-3.5" /> },
    { id: 'ml', label: 'ML Insights', icon: <Brain className="w-3.5 h-3.5" /> },
    { id: 'rag', label: 'RAG Sources', icon: <Database className="w-3.5 h-3.5" /> },
    { id: 'llm', label: 'LLM', icon: <Sparkles className="w-3.5 h-3.5" /> },
  ];

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40" onClick={onClose}>
      <div className="bg-white rounded-xl shadow-xl max-w-3xl w-full mx-4 max-h-[85vh] flex flex-col" onClick={(ev) => ev.stopPropagation()}>
        {/* Header */}
        <div className="px-6 py-4 border-b flex items-center justify-between flex-shrink-0">
          <div className="flex items-center gap-2">
            <Cpu className="w-5 h-5 text-primary-600" />
            <h3 className="text-lg font-semibold text-gray-900">Response Explanation</h3>
          </div>
          <button onClick={onClose} className="text-gray-400 hover:text-gray-600 p-1 rounded-lg hover:bg-gray-100">
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Tab bar */}
        <div className="px-6 pt-2 flex gap-1 border-b flex-shrink-0 overflow-x-auto">
          {tabs.map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`flex items-center gap-1.5 px-3 py-2 text-sm font-medium whitespace-nowrap rounded-t-lg transition-colors ${
                activeTab === tab.id
                  ? 'bg-primary-50 text-primary-700 border-b-2 border-primary-600 -mb-px'
                  : 'text-gray-500 hover:text-gray-700 hover:bg-gray-50'
              }`}
            >
              {tab.icon}
              {tab.label}
            </button>
          ))}
        </div>

        {/* Content */}
        <div className="flex-1 overflow-y-auto px-6 py-4">
          {isLoading && (
            <div className="flex justify-center py-12">
              <Loader2 className="w-6 h-6 animate-spin text-gray-400" />
            </div>
          )}
          {error && (
            <div className="text-center py-12">
              <XCircle className="w-8 h-8 text-red-400 mx-auto mb-2" />
              <p className="text-sm text-red-500">Failed to load explanation</p>
              <p className="text-xs text-gray-400 mt-1">This message may not have explanation data stored.</p>
            </div>
          )}
          {explanation && (
            <>
              {activeTab === 'overview' && <OverviewTab e={explanation} />}
              {activeTab === 'rules' && <RulesTab e={explanation} />}
              {activeTab === 'ml' && <MLTab e={explanation} />}
              {activeTab === 'rag' && <RAGTab e={explanation} />}
              {activeTab === 'llm' && <LLMTab e={explanation} />}
            </>
          )}
        </div>
      </div>
    </div>
  );
}

// ── Suggestion Chips ───────────────────────────────────────────────────

function SuggestionChips({
  suggestions,
  onSelect,
}: {
  suggestions: Suggestion[];
  onSelect: (text: string) => void;
}) {
  if (suggestions.length === 0) return null;

  return (
    <div className="flex flex-wrap gap-2 px-4 py-2">
      {suggestions.map((s) => (
        <button
          key={s.id}
          onClick={() => onSelect(s.text)}
          className="px-3 py-1.5 text-xs font-medium text-primary-700 bg-primary-50 hover:bg-primary-100 rounded-full transition-colors"
        >
          {s.text}
        </button>
      ))}
    </div>
  );
}

// ── Voice Recorder ─────────────────────────────────────────────────────

type VoiceState = 'idle' | 'recording' | 'transcribing' | 'speaking';

function useVoiceRecorder() {
  const [voiceState, setVoiceState] = useState<VoiceState>('idle');
  const [recordingDuration, setRecordingDuration] = useState(0);
  const [voiceError, setVoiceError] = useState<string | null>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const audioContextRef = useRef<AudioContext | null>(null);
  const audioSourceRef = useRef<AudioBufferSourceNode | null>(null);

  const startRecording = useCallback(async () => {
    setVoiceError(null);
    try {
      // Unlock AudioContext during user gesture for later TTS playback
      if (!audioContextRef.current || audioContextRef.current.state === 'closed') {
        audioContextRef.current = new AudioContext();
      }
      if (audioContextRef.current.state === 'suspended') {
        await audioContextRef.current.resume();
      }

      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mimeType = MediaRecorder.isTypeSupported('audio/webm;codecs=opus')
        ? 'audio/webm;codecs=opus' : 'audio/webm';
      const mediaRecorder = new MediaRecorder(stream, { mimeType });
      mediaRecorderRef.current = mediaRecorder;
      chunksRef.current = [];
      setRecordingDuration(0);

      mediaRecorder.ondataavailable = (e) => {
        if (e.data.size > 0) chunksRef.current.push(e.data);
      };

      mediaRecorder.start();
      setVoiceState('recording');
      timerRef.current = setInterval(() => setRecordingDuration((d) => d + 1), 1000);
    } catch {
      console.error('Microphone access denied');
    }
  }, []);

  const stopRecording = useCallback((): Promise<Blob | null> => {
    if (timerRef.current) { clearInterval(timerRef.current); timerRef.current = null; }
    return new Promise((resolve) => {
      const mediaRecorder = mediaRecorderRef.current;
      if (!mediaRecorder || mediaRecorder.state === 'inactive') {
        setVoiceState('idle');
        resolve(null);
        return;
      }
      mediaRecorder.onstop = () => {
        const blob = new Blob(chunksRef.current, { type: 'audio/webm' });
        mediaRecorder.stream.getTracks().forEach((t) => t.stop());
        resolve(blob);
      };
      mediaRecorder.stop();
    });
  }, []);

  const transcribe = useCallback(async (blob: Blob, userId?: string): Promise<{ transcript: string; audioId?: string } | null> => {
    setVoiceState('transcribing');
    try {
      const result = await voiceService.transcribe(blob, 'en-US', userId);
      if (!result.transcript) {
        setVoiceError('No speech detected. Please try again.');
        return null;
      }
      return { transcript: result.transcript, audioId: result.audio_id };
    } catch (err) {
      console.error('Transcription failed:', err);
      setVoiceError('Transcription failed. Please try again or type your message.');
      return null;
    } finally {
      setVoiceState('idle');
    }
  }, []);

  const speakResponse = useCallback(async (text: string, userId?: string, messageId?: string) => {
    setVoiceState('speaking');
    try {
      // Truncate to stay within backend's 5000-char TTS limit
      const ttsText = text.length > 4500 ? text.slice(0, 4500) + '...' : text;
      console.log('[TTS] Starting synthesis, text length:', ttsText.length);
      const { blob: audioBlob, audioId: outputAudioId } = await voiceService.synthesize(ttsText, userId);
      console.log('[TTS] Got audio blob:', audioBlob.size, 'bytes, audioId:', outputAudioId);

      // Store output audio ID in message metadata for replay
      if (outputAudioId && userId && messageId) {
        chatService.updateMessageMetadata(userId, messageId, { output_audio_id: outputAudioId }).catch((err: unknown) =>
          console.warn('[TTS] Failed to save audio metadata:', err)
        );
      }

      const arrayBuffer = await audioBlob.arrayBuffer();

      // Use AudioContext (unlocked during recording gesture) for reliable playback
      const ctx = audioContextRef.current;
      if (!ctx || ctx.state === 'closed') {
        audioContextRef.current = new AudioContext();
      }
      const activeCtx = audioContextRef.current!;
      if (activeCtx.state === 'suspended') await activeCtx.resume();

      const audioBuffer = await activeCtx.decodeAudioData(arrayBuffer);
      const source = activeCtx.createBufferSource();
      source.buffer = audioBuffer;
      source.connect(activeCtx.destination);
      audioSourceRef.current = source;
      source.onended = () => { audioSourceRef.current = null; setVoiceState('idle'); };
      source.start(0);
      console.log('[TTS] Audio playback started');
    } catch (err) {
      const detail = err instanceof Error ? err.message : String(err);
      console.error('[TTS] Speech synthesis failed:', detail, err);
      setVoiceError(`Voice synthesis failed: ${detail}`);
      setVoiceState('idle');
    }
  }, []);

  const stopSpeaking = useCallback(() => {
    if (audioSourceRef.current) {
      try { audioSourceRef.current.stop(); } catch { /* already stopped */ }
      audioSourceRef.current = null;
    }
    setVoiceState('idle');
  }, []);

  useEffect(() => { return () => { if (timerRef.current) clearInterval(timerRef.current); }; }, []);

  return { voiceState, voiceError, recordingDuration, startRecording, stopRecording, transcribe, speakResponse, stopSpeaking };
}

// ── Voice Status Bar ──────────────────────────────────────────────────

function VoiceStatusBar({
  voiceState,
  voiceError,
  recordingDuration,
  onStopRecording,
  onStopSpeaking,
}: {
  voiceState: VoiceState;
  voiceError: string | null;
  recordingDuration: number;
  onStopRecording: () => void;
  onStopSpeaking: () => void;
}) {
  if (voiceState === 'idle' && !voiceError) return null;

  const formatTime = (s: number) => `${Math.floor(s / 60)}:${(s % 60).toString().padStart(2, '0')}`;

  if (voiceState === 'idle' && voiceError) {
    return (
      <div className="px-4 py-2.5 flex items-center gap-3 text-sm font-medium border-t bg-red-50 text-red-700 border-red-200">
        <AlertTriangle className="w-4 h-4" />
        <span>{voiceError}</span>
      </div>
    );
  }

  return (
    <div className={`px-4 py-2.5 flex items-center gap-3 text-sm font-medium border-t ${
      voiceState === 'recording' ? 'bg-red-50 text-red-700 border-red-200'
        : voiceState === 'transcribing' ? 'bg-amber-50 text-amber-700 border-amber-200'
          : 'bg-blue-50 text-blue-700 border-blue-200'
    }`}>
      {voiceState === 'recording' && (
        <>
          <span className="relative flex h-3 w-3">
            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-red-400 opacity-75" />
            <span className="relative inline-flex rounded-full h-3 w-3 bg-red-500" />
          </span>
          <span>Recording... {formatTime(recordingDuration)}</span>
          <div className="flex items-center gap-0.5 mx-2">
            {[...Array(12)].map((_, i) => (
              <div key={i} className="w-1 bg-red-400 rounded-full animate-pulse"
                style={{ height: `${8 + Math.random() * 16}px`, animationDelay: `${i * 0.1}s`, animationDuration: `${0.5 + Math.random() * 0.5}s` }} />
            ))}
          </div>
          <button onClick={onStopRecording} className="ml-auto px-3 py-1 text-xs bg-red-600 text-white rounded-full hover:bg-red-700 transition-colors">
            Stop
          </button>
        </>
      )}
      {voiceState === 'transcribing' && (
        <>
          <Loader2 className="w-4 h-4 animate-spin" />
          <span>Transcribing your voice...</span>
        </>
      )}
      {voiceState === 'speaking' && (
        <>
          <Volume2 className="w-4 h-4 animate-pulse" />
          <span>AI Coach is speaking...</span>
          <div className="flex items-center gap-0.5 mx-2">
            {[...Array(8)].map((_, i) => (
              <div key={i} className="w-1 bg-blue-400 rounded-full animate-pulse"
                style={{ height: `${6 + Math.random() * 12}px`, animationDelay: `${i * 0.12}s`, animationDuration: `${0.4 + Math.random() * 0.4}s` }} />
            ))}
          </div>
          <button onClick={onStopSpeaking} className="ml-auto px-3 py-1 text-xs bg-blue-600 text-white rounded-full hover:bg-blue-700 transition-colors">
            Stop
          </button>
        </>
      )}
    </div>
  );
}

// ── Gemini Live Overlay ─────────────────────────────────────────────────

function GeminiLiveOverlay({
  userId,
  conversationId,
  onClose,
  onTranscriptsSaved,
}: {
  userId: string;
  conversationId?: string | null;
  onClose: () => void;
  onTranscriptsSaved?: (conversationId: string) => void;
}) {
  const {
    status,
    error,
    transcripts,
    isAssistantSpeaking,
    isReconnecting,
    connect,
    disconnect,
    sendText,
    getSavableTurns,
  } = useGeminiLive();

  const [textInput, setTextInput] = useState('');
  const [isSaving, setIsSaving] = useState(false);
  const transcriptEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    transcriptEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [transcripts.length]);

  const handleConnect = async () => {
    await connect(userId);
  };

  const handleDisconnect = () => {
    disconnect();
  };

  /** Save transcripts to chat history and close overlay. */
  const handleClose = async () => {
    disconnect();

    // Save transcripts if we have completed turns
    const turns = getSavableTurns();
    if (turns.length > 0) {
      setIsSaving(true);
      try {
        const result = await chatService.saveLiveVoiceTranscripts(
          userId,
          turns,
          conversationId || undefined,
          { model: 'gemini-live' },
        );
        onTranscriptsSaved?.(result.conversation_id);
      } catch (err) {
        console.error('[GeminiLive] Failed to save transcripts:', err);
      } finally {
        setIsSaving(false);
      }
    }

    onClose();
  };

  const handleSendText = () => {
    const msg = textInput.trim();
    if (!msg) return;
    sendText(msg);
    setTextInput('');
  };

  const statusLabel = {
    disconnected: 'Not connected',
    connecting: isReconnecting ? 'Reconnecting...' : 'Connecting...',
    initializing: 'Setting up session...',
    connected: 'Live',
    error: 'Error',
  }[status];

  const statusColor = {
    disconnected: 'text-gray-500',
    connecting: 'text-amber-600',
    initializing: 'text-amber-600',
    connected: 'text-green-600',
    error: 'text-red-600',
  }[status];

  return (
    <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
      <div className="bg-white rounded-2xl shadow-2xl w-full max-w-lg flex flex-col max-h-[80vh]">
        {/* Header */}
        <div className="flex items-center justify-between px-5 py-4 border-b">
          <div className="flex items-center gap-3">
            <Radio className="w-5 h-5 text-indigo-600" />
            <div>
              <h3 className="font-semibold text-gray-900">Gemini Live Voice</h3>
              <div className="flex items-center gap-2 text-xs">
                <span className={`flex items-center gap-1 ${statusColor}`}>
                  {status === 'connected' && (
                    <span className="relative flex h-2 w-2">
                      <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-green-400 opacity-75" />
                      <span className="relative inline-flex rounded-full h-2 w-2 bg-green-500" />
                    </span>
                  )}
                  {statusLabel}
                </span>
                {isAssistantSpeaking && (
                  <span className="text-indigo-600 animate-pulse">Speaking...</span>
                )}
              </div>
            </div>
          </div>
          <button
            onClick={handleClose}
            disabled={isSaving}
            className="p-1.5 hover:bg-gray-100 rounded-lg transition-colors"
          >
            {isSaving ? (
              <Loader2 className="w-5 h-5 text-gray-400 animate-spin" />
            ) : (
              <X className="w-5 h-5 text-gray-500" />
            )}
          </button>
        </div>

        {/* Transcript area */}
        <div className="flex-1 overflow-y-auto p-4 space-y-3 min-h-[200px]">
          {transcripts.length === 0 && status !== 'connected' && (
            <div className="text-center py-8">
              <Radio className="w-8 h-8 text-gray-300 mx-auto mb-2" />
              <p className="text-sm text-gray-500">
                Start a live voice conversation with your AI coach
              </p>
              <p className="text-xs text-gray-400 mt-1">
                Real-time speech with Gemini — just talk naturally
              </p>
            </div>
          )}

          {transcripts.length === 0 && status === 'connected' && (
            <div className="text-center py-8">
              <div className="w-12 h-12 mx-auto mb-3 rounded-full bg-green-50 flex items-center justify-center">
                <Mic className="w-6 h-6 text-green-600 animate-pulse" />
              </div>
              <p className="text-sm text-gray-600 font-medium">Listening...</p>
              <p className="text-xs text-gray-400 mt-1">Speak to start the conversation</p>
            </div>
          )}

          {transcripts.map((t) => (
            <div
              key={t.id}
              className={`flex ${t.source === 'user' ? 'justify-end' : 'justify-start'}`}
            >
              <div
                className={`max-w-[80%] px-3 py-2 rounded-xl text-sm ${
                  t.source === 'user'
                    ? 'bg-primary-600 text-white rounded-br-md'
                    : 'bg-gray-100 text-gray-800 rounded-bl-md'
                }`}
              >
                {t.text}
              </div>
            </div>
          ))}

          <div ref={transcriptEndRef} />
        </div>

        {/* Error display */}
        {error && (
          <div className="mx-4 mb-2 p-2 bg-red-50 text-red-700 text-xs rounded-lg flex items-center gap-2">
            <XCircle className="w-3.5 h-3.5 flex-shrink-0" />
            {error}
          </div>
        )}

        {/* Controls */}
        <div className="border-t px-4 py-3">
          {status === 'disconnected' || status === 'error' ? (
            <button
              onClick={handleConnect}
              className="w-full btn-primary py-2.5"
            >
              <Mic className="w-4 h-4 mr-2" />
              Start Live Voice Session
            </button>
          ) : status === 'connecting' || status === 'initializing' ? (
            <button disabled className="w-full btn-primary py-2.5 opacity-75">
              <Loader2 className="w-4 h-4 mr-2 animate-spin" />
              {statusLabel}
            </button>
          ) : (
            <div className="flex items-center gap-2">
              <input
                type="text"
                value={textInput}
                onChange={(e) => setTextInput(e.target.value)}
                onKeyDown={(e) => { if (e.key === 'Enter') handleSendText(); }}
                placeholder="Type to send text (or just speak)..."
                className="flex-1 border border-gray-300 rounded-xl px-3 py-2 text-sm focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
              />
              <button
                onClick={handleSendText}
                disabled={!textInput.trim()}
                className="p-2 bg-primary-600 text-white rounded-full hover:bg-primary-700 disabled:opacity-50 transition-colors"
              >
                <Send className="w-4 h-4" />
              </button>
              <button
                onClick={handleDisconnect}
                className="p-2 bg-red-500 text-white rounded-full hover:bg-red-600 transition-colors"
                title="End session"
              >
                <PhoneOff className="w-4 h-4" />
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

// ── Chat Input ─────────────────────────────────────────────────────────

function ChatInput({
  onSend,
  disabled,
  voiceState,
  onStartRecording,
  onStopRecording,
  onOpenGeminiLive,
}: {
  onSend: (message: string, contentType: string) => void;
  disabled: boolean;
  voiceState: VoiceState;
  onStartRecording: () => void;
  onStopRecording: () => void;
  onOpenGeminiLive: () => void;
}) {
  const [text, setText] = useState('');
  const inputRef = useRef<HTMLTextAreaElement>(null);

  const handleSend = () => {
    const msg = text.trim();
    if (!msg || disabled) return;
    onSend(msg, 'text');
    setText('');
    inputRef.current?.focus();
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); handleSend(); }
  };

  const handleVoice = () => {
    if (voiceState === 'recording') onStopRecording();
    else if (voiceState === 'idle') onStartRecording();
  };

  const isVoiceBusy = voiceState === 'transcribing' || voiceState === 'speaking';

  return (
    <div className="border-t bg-white p-3">
      <div className="flex items-end gap-2">
        {/* Classic voice (STT → LLM → TTS) */}
        <button
          onClick={handleVoice}
          disabled={disabled || isVoiceBusy}
          className={`p-2.5 rounded-full transition-all flex-shrink-0 ${
            voiceState === 'recording'
              ? 'bg-red-500 text-white shadow-lg shadow-red-200 ring-4 ring-red-100'
              : isVoiceBusy ? 'bg-gray-100 text-gray-400 cursor-not-allowed'
                : 'text-gray-500 hover:text-primary-600 hover:bg-primary-50 border border-gray-200'
          }`}
          title={voiceState === 'recording' ? 'Stop recording' : 'Classic voice (record → transcribe → reply)'}
        >
          {isVoiceBusy ? <Loader2 className="w-5 h-5 animate-spin" />
            : voiceState === 'recording' ? <MicOff className="w-5 h-5" />
              : <Mic className="w-5 h-5" />}
        </button>

        {/* Gemini Live toggle */}
        <button
          onClick={onOpenGeminiLive}
          disabled={disabled}
          className="p-2.5 rounded-full transition-all flex-shrink-0 text-indigo-500 hover:text-indigo-700 hover:bg-indigo-50 border border-indigo-200 disabled:opacity-50 disabled:cursor-not-allowed"
          title="Gemini Live — real-time voice conversation"
        >
          <Radio className="w-5 h-5" />
        </button>

        <textarea
          ref={inputRef}
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder={voiceState === 'recording' ? 'Recording... click mic to stop' : 'Type a message...'}
          disabled={disabled || voiceState === 'recording'}
          rows={1}
          className="flex-1 resize-none border border-gray-300 rounded-xl px-4 py-2 text-sm focus:ring-2 focus:ring-primary-500 focus:border-primary-500 max-h-32 disabled:bg-gray-50"
          style={{ minHeight: '40px' }}
        />

        <button
          onClick={handleSend}
          disabled={disabled || !text.trim() || voiceState === 'recording'}
          className="p-2.5 bg-primary-600 text-white rounded-full hover:bg-primary-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors flex-shrink-0"
        >
          <Send className="w-5 h-5" />
        </button>
      </div>
    </div>
  );
}

// ── Main Page ──────────────────────────────────────────────────────────

export default function CoachingChatPage() {
  const { user } = useAuth();
  const userId = user?.uid ?? null;
  const queryClient = useQueryClient();

  const [activeConversationId, setActiveConversationId] = useState<string | null>(null);
  const [lastAIContext, setLastAIContext] = useState<AIContextSummary | null>(null);
  const [localMessages, setLocalMessages] = useState<ChatMessage[]>([]);
  const [explanationMessageId, setExplanationMessageId] = useState<string | null>(null);
  const [showSaved, setShowSaved] = useState(false);
  const [showGeminiLive, setShowGeminiLive] = useState(false);
  const [isFullScreen, setIsFullScreen] = useState(false);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(() => {
    const stored = localStorage.getItem('coaching-sidebar-collapsed');
    if (stored !== null) return stored === 'true';
    if (typeof window !== 'undefined' && window.innerWidth < 768) return true;
    // Default to collapsed on desktop for maximum chat space.
    return true;
  });

  const toggleSidebar = useCallback(() => {
    setSidebarCollapsed((prev) => {
      const next = !prev;
      localStorage.setItem('coaching-sidebar-collapsed', String(next));
      return next;
    });
  }, []);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const {
    voiceState, voiceError, recordingDuration,
    startRecording, stopRecording, transcribe,
    speakResponse, stopSpeaking,
  } = useVoiceRecorder();

  const { data: messagesData, isLoading: messagesLoading } = useConversationMessages(
    userId,
    activeConversationId,
  );
  const { data: suggestionsData } = useSuggestions(userId);
  const { data: recommendations = [] } = useRecommendations(userId, activeConversationId || undefined);
  const sendMessage = useSendMessage();
  const {
    streamMessage,
    isStreaming,
    isThinking,
    streamedText,
    streamResponseId,
    streamActivities,
    completedStreamActivities,
    completedStreamResponseId,
    resetStream,
  } = useStreamMessage();

  // Merge server messages with optimistic local messages
  const serverMessages = messagesData?.messages ?? [];
  const allMessages = activeConversationId
    ? serverMessages
    : localMessages;

  const completedActivityInsertIndex = (() => {
    if (isThinking || isStreaming || completedStreamActivities.length === 0) return -1;
    if (completedStreamResponseId) {
      const matchIndex = allMessages.findIndex(
        (msg) => msg.role === 'assistant' && msg.metadata?.response_id === completedStreamResponseId,
      );
      if (matchIndex >= 0) return matchIndex;
    }
    for (let i = allMessages.length - 1; i >= 0; i -= 1) {
      const message = allMessages[i];
      if (message && message.role === 'assistant') return i;
    }
    return -1;
  })();

  // Escape key exits fullscreen
  useEffect(() => {
    const handleEsc = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && isFullScreen) {
        setIsFullScreen(false);
      }
    };
    document.addEventListener('keydown', handleEsc);
    return () => document.removeEventListener('keydown', handleEsc);
  }, [isFullScreen]);

  // Auto-scroll on new messages and streaming updates
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [allMessages.length, streamedText]);

  useEffect(() => {
    if (!streamedText || isStreaming || isThinking || !activeConversationId) return;

    const latestAssistant = [...serverMessages].reverse().find((msg) => msg.role === 'assistant');
    if (!latestAssistant) return;

    const normalize = (text: string) => text.trim().replace(/\s+/g, ' ');
    const matchesByResponseId =
      !!streamResponseId && latestAssistant.metadata?.response_id === streamResponseId;
    const matchesByContent = normalize(latestAssistant.content) === normalize(streamedText);

    if (matchesByResponseId || matchesByContent) {
      // Clear only the streamed text so the server message takes over seamlessly.
      // Don't call resetStream() here — it would also clear completed activities,
      // causing a visual flash before the server message renders.
      resetStream({ clearCompletedActivities: false });
    }
  }, [
    activeConversationId,
    isStreaming,
    isThinking,
    resetStream,
    serverMessages,
    streamResponseId,
    streamedText,
  ]);

  // Reset when logged-in user changes
  useEffect(() => {
    setActiveConversationId(null);
    setLocalMessages([]);
    setLastAIContext(null);
  }, [userId]);

  const handleSend = useCallback(async (message: string, contentType: string, inputAudioId?: string) => {
    if (!userId) return;

    // Optimistic user message
    const optimisticMsg: ChatMessage = {
      id: `temp-${Date.now()}`,
      conversation_id: activeConversationId || '',
      role: 'user',
      content: message,
      content_type: contentType,
      attachments: [],
      created_at: new Date().toISOString(),
    };

    if (activeConversationId) {
      // For existing conversations, we rely on React Query invalidation
    } else {
      setLocalMessages((prev) => [...prev, optimisticMsg]);
    }

    // Voice messages use the non-streaming path (needed for TTS flow).
    if (contentType === 'voice') {
      try {
        const response = await sendMessage.mutateAsync({
          userId: userId,
          message,
          conversationId: activeConversationId || undefined,
          contentType,
          inputAudioId,
        });

        if (!activeConversationId && response.conversation_id) {
          setActiveConversationId(response.conversation_id);
          setLocalMessages([]);
        }

        if (response.ai_context) setLastAIContext(response.ai_context);

        setShowSaved(true);
        setTimeout(() => setShowSaved(false), 2000);

        if (contentType === 'voice' && response.message.content) {
          speakResponse(response.message.content, userId, response.message.id);
        }
      } catch (err) {
        console.error('Failed to send message:', err);
      }
      return;
    }

    // Text messages use the streaming path
    try {
      const streamResult = await streamMessage({
        userId,
        message,
        conversationId: activeConversationId || undefined,
        contentType,
      });

      // If this was a new conversation, switch to it
      if (!activeConversationId && streamResult?.conversation_id) {
        setActiveConversationId(streamResult.conversation_id);
        setLocalMessages([]);
      }

      // Store AI context if available
      if (streamResult?.ai_context) setLastAIContext(streamResult.ai_context as AIContextSummary);

      // Brief saved indicator
      setShowSaved(true);
      setTimeout(() => setShowSaved(false), 2000);
    } catch (err) {
      console.error('Failed to send streaming message:', err);
    }
  }, [userId, activeConversationId, sendMessage, streamMessage, speakResponse, queryClient]);

  const handleVoiceStop = useCallback(async () => {
    const blob = await stopRecording();
    if (blob) {
      const result = await transcribe(blob, userId || undefined);
      if (result) {
        handleSend(result.transcript, 'voice', result.audioId);
      }
    }
  }, [stopRecording, transcribe, handleSend, userId]);

  const handleSuggestionSelect = (text: string) => {
    handleSend(text, 'text');
  };

  return (
    <div className={isFullScreen ? '' : 'h-full min-h-0 bg-white'}>
      {/* Fullscreen wrapper */}
      <div className={isFullScreen ? 'fixed inset-0 z-40 bg-white flex flex-col' : 'h-full flex flex-col min-h-0'}>
        {!isFullScreen && (
          <div className="flex items-center justify-end px-2 py-1 border-b border-gray-100">
            <div className="flex items-center gap-2">
              {showSaved && (
                <span className="inline-flex items-center gap-1.5 px-3 py-1 text-xs font-medium text-green-700 bg-green-50 rounded-full transition-opacity">
                  <CheckCircle2 className="w-3.5 h-3.5" /> Saved
                </span>
              )}
              <button
                onClick={() => setIsFullScreen(true)}
                className="hidden sm:flex items-center gap-1.5 px-3 py-1.5 text-sm text-gray-600 hover:text-gray-900 hover:bg-gray-100 rounded-lg transition-colors"
                title="Full screen"
              >
                <Maximize2 className="w-4 h-4" />
              </button>
            </div>
          </div>
        )}

        {/* Fullscreen header */}
        {isFullScreen && (
          <div className="flex items-center justify-between px-3 py-2 border-b border-gray-200 bg-white flex-shrink-0">
            <div className="flex items-center gap-2">
              <Bot className="w-5 h-5 text-primary-600" />
              <h2 className="font-semibold text-gray-900">AI Coaching Chat</h2>
            </div>
            <div className="flex items-center gap-2">
              {showSaved && (
                <span className="inline-flex items-center gap-1.5 px-3 py-1 text-xs font-medium text-green-700 bg-green-50 rounded-full">
                  <CheckCircle2 className="w-3.5 h-3.5" /> Saved
                </span>
              )}
              <button
                onClick={() => setIsFullScreen(false)}
                className="p-2 rounded-lg hover:bg-gray-100 transition-colors text-gray-500 hover:text-gray-700"
                title="Exit full screen (Esc)"
              >
                <Minimize2 className="w-4 h-4" />
              </button>
            </div>
          </div>
        )}

      {/* Chat layout */}
      {userId && (
        <div className="flex-1 min-h-0 flex relative">
          {/* Sidebar toggle */}
          <button
            onClick={toggleSidebar}
            className="absolute top-2 left-0 z-10 p-1.5 bg-white border border-gray-200 rounded-r-lg shadow-sm hover:bg-gray-50 transition-colors"
            title={sidebarCollapsed ? 'Show conversations' : 'Hide conversations'}
            style={sidebarCollapsed ? {} : { left: '216px' }}
          >
            {sidebarCollapsed ? <PanelLeftOpen className="w-4 h-4 text-gray-500" /> : <PanelLeftClose className="w-4 h-4 text-gray-500" />}
          </button>

          {/* Sidebar */}
          <div
            className={`flex-shrink-0 bg-gray-50 border-r border-gray-200 overflow-hidden transition-all duration-300 ease-in-out ${
              sidebarCollapsed ? 'w-0 border-0 p-0 opacity-0' : 'w-56'
            }`}
          >
            {!sidebarCollapsed && (
              <ConversationSidebar
                userId={userId}
                activeConversationId={activeConversationId}
                onSelect={setActiveConversationId}
                onNewChat={() => {
                  setActiveConversationId(null);
                  setLocalMessages([]);
                  setLastAIContext(null);
                  resetStream({ clearCompletedActivities: true });
                }}
                onDeleted={(id) => {
                  if (activeConversationId === id) {
                    setActiveConversationId(null);
                    setLocalMessages([]);
                    setLastAIContext(null);
                    resetStream({ clearCompletedActivities: true });
                  }
                }}
              />
            )}
          </div>

          {/* Chat area */}
          <div className="flex-1 bg-white flex flex-col overflow-hidden">
            {/* Messages */}
            <div className="flex-1 overflow-y-auto px-2 md:px-4 py-3 space-y-3">
              {messagesLoading && activeConversationId && (
                <div className="flex justify-center py-8">
                  <Loader2 className="w-6 h-6 animate-spin text-gray-400" />
                </div>
              )}

              {allMessages.length === 0 && !messagesLoading && (
                <div className="text-center py-12">
                  <Bot className="w-10 h-10 text-gray-300 mx-auto mb-2" />
                  <p className="text-sm text-gray-500">
                    Start a conversation with the AI coach
                  </p>
                </div>
              )}

              {allMessages.map((msg, index) => (
                <div key={msg.id} className="space-y-3">
                  {index === completedActivityInsertIndex && (
                    <StreamActivityPanel
                      activities={completedStreamActivities}
                      isActive={false}
                      title="Agent Activity"
                      defaultExpanded={false}
                    />
                  )}
                  <MessageBubble
                    message={msg}
                    userId={userId || undefined}
                    recommendations={
                      msg.role === 'assistant'
                        ? recommendations.filter((r) => r.message_id === msg.id)
                        : undefined
                    }
                    onShowExplanation={setExplanationMessageId}
                  />
                </div>
              ))}

              {(isThinking || isStreaming || completedStreamActivities.length === 0) && (
                <StreamActivityPanel
                  activities={streamActivities}
                  isActive={isThinking || isStreaming}
                  title="Agent Activity"
                  defaultExpanded
                />
              )}

              {!isThinking &&
                !isStreaming &&
                completedStreamActivities.length > 0 &&
                completedActivityInsertIndex === -1 && (
                <StreamActivityPanel
                  activities={completedStreamActivities}
                  isActive={false}
                  title="Agent Activity"
                  defaultExpanded={false}
                />
              )}

              {/* Streaming: thinking indicator (phases 1-4) */}
              {isThinking && (
                <div className="flex gap-3">
                  <div className="w-8 h-8 rounded-full bg-gray-100 flex items-center justify-center flex-shrink-0">
                    <Bot className="w-4 h-4 text-gray-600" />
                  </div>
                  <div className="bg-white border border-gray-200 rounded-2xl rounded-tl-md px-4 py-3">
                    <div className="flex items-center gap-2 text-sm text-gray-500">
                      <Loader2 className="w-4 h-4 animate-spin" />
                      <span className="animate-pulse">Analyzing your query...</span>
                    </div>
                  </div>
                </div>
              )}

              {/* Streaming: live token output */}
              {streamedText && (
                <div className="flex gap-3">
                  <div className="w-8 h-8 rounded-full bg-gray-100 flex items-center justify-center flex-shrink-0">
                    <Bot className="w-4 h-4 text-gray-600" />
                  </div>
                  <div className="max-w-[75%]">
                    <div className="inline-block px-4 py-2 rounded-2xl rounded-tl-md bg-white border border-gray-200 text-gray-800 text-sm">
                      <div className="prose prose-sm max-w-none">
                        <ReactMarkdown>{isStreaming ? `${streamedText} \u2588` : streamedText}</ReactMarkdown>
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* Fallback: non-streaming loading indicator for voice messages */}
              {sendMessage.isPending && (
                <div className="flex gap-3">
                  <div className="w-8 h-8 rounded-full bg-gray-100 flex items-center justify-center">
                    <Bot className="w-4 h-4 text-gray-600" />
                  </div>
                  <div className="bg-white border border-gray-200 rounded-2xl rounded-tl-md px-4 py-3">
                    <div className="flex items-center gap-2 text-sm text-gray-500">
                      <Loader2 className="w-4 h-4 animate-spin" />
                      Thinking...
                    </div>
                  </div>
                </div>
              )}

              <div ref={messagesEndRef} />
            </div>

            {/* AI Context Badge */}
            {lastAIContext && (
              <div className="px-4 pb-1">
                <AIContextBadge context={lastAIContext} />
              </div>
            )}

            {/* Suggestion Chips */}
            <SuggestionChips
              suggestions={suggestionsData?.suggestions ?? []}
              onSelect={handleSuggestionSelect}
            />

            {/* Voice Status Bar */}
            <VoiceStatusBar
              voiceState={voiceState}
              voiceError={voiceError}
              recordingDuration={recordingDuration}
              onStopRecording={handleVoiceStop}
              onStopSpeaking={stopSpeaking}
            />

            {/* Chat Input */}
            <ChatInput
              onSend={handleSend}
              disabled={!userId || sendMessage.isPending || isStreaming}
              voiceState={voiceState}
              onStartRecording={startRecording}
              onStopRecording={handleVoiceStop}
              onOpenGeminiLive={() => setShowGeminiLive(true)}
            />
          </div>
        </div>
      )}
      </div>{/* end fullscreen wrapper */}

      {/* Explainability Modal */}
      {explanationMessageId && userId && (
        <ExplainabilityModal
          userId={userId}
          messageId={explanationMessageId}
          onClose={() => setExplanationMessageId(null)}
        />
      )}

      {/* Gemini Live Voice Overlay */}
      {showGeminiLive && userId && (
        <GeminiLiveOverlay
          userId={userId}
          conversationId={activeConversationId}
          onClose={() => setShowGeminiLive(false)}
          onTranscriptsSaved={(convId) => {
            // Invalidate caches so saved transcripts appear in chat
            queryClient.invalidateQueries({ queryKey: ['chat', 'messages', userId, convId] });
            queryClient.invalidateQueries({ queryKey: ['chat', 'history', userId] });
            // Switch to the conversation that was saved to
            if (!activeConversationId) {
              setActiveConversationId(convId);
            }
          }}
        />
      )}
    </div>
  );
}
