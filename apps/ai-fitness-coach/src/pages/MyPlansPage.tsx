import { useState } from 'react';
import {
  Loader2,
  Dumbbell,
  Apple,
  Heart,
  Clock,
  Save,
  CheckCircle2,
  AlertTriangle,
  ClipboardList,
  Calendar,
  Pencil,
  Trash2,
  X,
} from 'lucide-react';
import { useAuth } from '@/components/AuthProvider';
import { useWorkoutPlan, useNutritionPlan, useRecoveryPlan, useUpdatePlan, useDeletePlan } from '@/hooks/usePlans';
import { useRecommendations, useSaveRecommendationToPlan } from '@/hooks/useChat';
import type { Recommendation } from '@/types/chat';

// ── Recommendation Card ────────────────────────────────────────────────

function RecommendationCard({
  rec,
  userId,
}: {
  rec: Recommendation;
  userId: string;
}) {
  const isWorkout = rec.type === 'workout';
  const isRecovery = rec.type === 'recovery';
  const saveToPlan = useSaveRecommendationToPlan();
  const canSave = rec.status === 'suggested';

  const colorClasses = isWorkout
    ? { border: 'border-blue-200', bg: 'bg-blue-50', header: 'bg-blue-100 text-blue-800', btn: 'bg-blue-600 hover:bg-blue-700' }
    : isRecovery
    ? { border: 'border-purple-200', bg: 'bg-purple-50', header: 'bg-purple-100 text-purple-800', btn: 'bg-purple-600 hover:bg-purple-700' }
    : { border: 'border-green-200', bg: 'bg-green-50', header: 'bg-green-100 text-green-800', btn: 'bg-green-600 hover:bg-green-700' };

  const Icon = isWorkout ? Dumbbell : isRecovery ? Heart : Apple;

  const handleSave = async () => {
    try {
      await saveToPlan.mutateAsync({ userId, recommendationId: rec.id });
    } catch (err) {
      console.error('Failed to save recommendation:', err);
    }
  };

  return (
    <div className={`border rounded-lg overflow-hidden ${colorClasses.border} ${colorClasses.bg}`}>
      <div className={`px-4 py-2.5 flex items-center gap-2 text-sm font-medium ${colorClasses.header}`}>
        <Icon className="w-4 h-4" />
        {rec.title}
      </div>
      <div className="px-4 py-3 text-sm text-gray-700">{rec.description}</div>
      <div className="px-4 py-2.5 flex items-center gap-2 border-t border-gray-200/50">
        <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${
          rec.status === 'suggested' ? 'bg-gray-200 text-gray-600' :
          rec.status === 'accepted' ? 'bg-blue-200 text-blue-700' :
          rec.status === 'in_progress' ? 'bg-yellow-200 text-yellow-700' :
          rec.status === 'completed' ? 'bg-green-200 text-green-700' :
          'bg-gray-200 text-gray-500'
        }`}>
          {rec.status.replace('_', ' ')}
        </span>
        <span className="text-xs text-gray-400 ml-1">
          {new Date(rec.created_at).toLocaleDateString()}
        </span>
        <div className="ml-auto">
          {canSave && (
            <button
              onClick={handleSave}
              disabled={saveToPlan.isPending}
              className={`inline-flex items-center gap-1.5 px-3 py-1 text-xs font-medium rounded-full transition-colors text-white ${colorClasses.btn} disabled:opacity-50`}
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

// ── Plan Card Actions (target date, status, delete) ────────────────────

function PlanActions({
  userId,
  planType,
  status,
  targetDate,
}: {
  userId: string;
  planType: 'workout' | 'nutrition' | 'recovery';
  status: string;
  targetDate: string | null;
}) {
  const [editingDate, setEditingDate] = useState(false);
  const [dateValue, setDateValue] = useState(targetDate || '');
  const [editingStatus, setEditingStatus] = useState(false);
  const [statusValue, setStatusValue] = useState(status);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const updatePlan = useUpdatePlan();
  const deletePlan = useDeletePlan();

  const handleDateSave = async () => {
    await updatePlan.mutateAsync({ userId, planType, data: { target_date: dateValue || undefined } });
    setEditingDate(false);
  };

  const handleStatusSave = async () => {
    await updatePlan.mutateAsync({ userId, planType, data: { status: statusValue } });
    setEditingStatus(false);
  };

  const handleDelete = async () => {
    await deletePlan.mutateAsync({ userId, planType });
    setConfirmDelete(false);
  };

  return (
    <div className="mt-3 pt-3 border-t border-gray-100 space-y-2">
      {/* Target Date */}
      <div className="flex items-center gap-2">
        <Calendar className="w-3.5 h-3.5 text-gray-400" />
        <span className="text-xs text-gray-500">Target:</span>
        {editingDate ? (
          <div className="flex items-center gap-1.5">
            <input
              type="date"
              value={dateValue}
              onChange={(e) => setDateValue(e.target.value)}
              className="text-xs border border-gray-300 rounded px-2 py-0.5"
            />
            <button onClick={handleDateSave} disabled={updatePlan.isPending} className="text-xs text-blue-600 hover:text-blue-800 font-medium">
              {updatePlan.isPending ? '...' : 'Save'}
            </button>
            <button onClick={() => setEditingDate(false)} className="text-gray-400 hover:text-gray-600">
              <X className="w-3 h-3" />
            </button>
          </div>
        ) : (
          <>
            <span className="text-xs text-gray-700 font-medium">
              {targetDate ? new Date(targetDate).toLocaleDateString() : 'Not set'}
            </span>
            <button onClick={() => { setDateValue(targetDate || ''); setEditingDate(true); }} className="text-gray-400 hover:text-blue-600">
              <Pencil className="w-3 h-3" />
            </button>
          </>
        )}
      </div>

      {/* Status */}
      <div className="flex items-center gap-2">
        <CheckCircle2 className="w-3.5 h-3.5 text-gray-400" />
        <span className="text-xs text-gray-500">Status:</span>
        {editingStatus ? (
          <div className="flex items-center gap-1.5">
            <select
              value={statusValue}
              onChange={(e) => setStatusValue(e.target.value)}
              className="text-xs border border-gray-300 rounded px-2 py-0.5"
            >
              <option value="active">active</option>
              <option value="paused">paused</option>
              <option value="completed">completed</option>
            </select>
            <button onClick={handleStatusSave} disabled={updatePlan.isPending} className="text-xs text-blue-600 hover:text-blue-800 font-medium">
              {updatePlan.isPending ? '...' : 'Save'}
            </button>
            <button onClick={() => setEditingStatus(false)} className="text-gray-400 hover:text-gray-600">
              <X className="w-3 h-3" />
            </button>
          </div>
        ) : (
          <>
            <span className={`text-xs font-medium capitalize ${
              status === 'active' ? 'text-green-600' :
              status === 'paused' ? 'text-yellow-600' :
              status === 'completed' ? 'text-blue-600' :
              'text-gray-500'
            }`}>
              {status}
            </span>
            <button onClick={() => { setStatusValue(status); setEditingStatus(true); }} className="text-gray-400 hover:text-blue-600">
              <Pencil className="w-3 h-3" />
            </button>
          </>
        )}
      </div>

      {/* Delete */}
      <div className="flex items-center">
        {confirmDelete ? (
          <div className="flex items-center gap-2">
            <span className="text-xs text-red-600">Delete this plan?</span>
            <button
              onClick={handleDelete}
              disabled={deletePlan.isPending}
              className="text-xs text-red-600 hover:text-red-800 font-medium"
            >
              {deletePlan.isPending ? 'Deleting...' : 'Yes, delete'}
            </button>
            <button onClick={() => setConfirmDelete(false)} className="text-xs text-gray-400 hover:text-gray-600">
              Cancel
            </button>
          </div>
        ) : (
          <button
            onClick={() => setConfirmDelete(true)}
            className="inline-flex items-center gap-1 text-xs text-gray-400 hover:text-red-600"
          >
            <Trash2 className="w-3 h-3" /> Delete plan
          </button>
        )}
      </div>
    </div>
  );
}

// ── Main Page ──────────────────────────────────────────────────────────

export default function MyPlansPage() {
  const { user } = useAuth();
  const userId = user?.uid ?? null;

  const { data: workoutPlan, isLoading: workoutLoading, error: workoutError } = useWorkoutPlan(userId);
  const { data: nutritionPlan, isLoading: nutritionLoading, error: nutritionError } = useNutritionPlan(userId);
  const { data: recoveryPlan, isLoading: recoveryLoading, error: recoveryError } = useRecoveryPlan(userId);
  const { data: allRecommendations = [], isLoading: recsLoading } = useRecommendations(userId);

  const isLoading = workoutLoading || nutritionLoading || recoveryLoading || recsLoading;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900">My Plans</h1>
        <p className="mt-1 text-sm text-gray-500">
          View your active workout, nutrition, and recovery plans
        </p>
      </div>

      {isLoading && (
        <div className="flex justify-center py-12">
          <Loader2 className="w-8 h-8 animate-spin text-gray-400" />
        </div>
      )}

      {!isLoading && (
        <>
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Active Workout Plan */}
            <div className="bg-white rounded-xl border border-gray-200 overflow-hidden">
              <div className="px-5 py-4 border-b border-gray-100 flex items-center gap-2">
                <Dumbbell className="w-5 h-5 text-blue-600" />
                <h2 className="text-lg font-semibold text-gray-900">Workout Plan</h2>
              </div>
              <div className="p-5">
                {workoutError && (
                  <div className="text-center py-8">
                    <ClipboardList className="w-10 h-10 text-gray-300 mx-auto mb-2" />
                    <p className="text-sm text-gray-500">No active workout plan</p>
                    <p className="text-xs text-gray-400 mt-1">
                      Ask the AI coach to create one for you
                    </p>
                  </div>
                )}
                {workoutPlan && (
                  <div className="space-y-3">
                    <div>
                      <h3 className="text-base font-semibold text-gray-900">{workoutPlan.name}</h3>
                      {workoutPlan.description && (
                        <p className="text-sm text-gray-600 mt-1">{workoutPlan.description}</p>
                      )}
                    </div>
                    <div className="grid grid-cols-2 gap-2">
                      <div className="bg-gray-50 rounded-lg p-2.5">
                        <div className="text-[10px] text-gray-500">Difficulty</div>
                        <div className="text-sm font-medium text-gray-800 capitalize">
                          {workoutPlan.difficulty_level}
                        </div>
                      </div>
                      <div className="bg-gray-50 rounded-lg p-2.5">
                        <div className="text-[10px] text-gray-500">Duration</div>
                        <div className="text-sm font-medium text-gray-800">
                          {workoutPlan.duration_weeks} weeks
                        </div>
                      </div>
                      <div className="bg-gray-50 rounded-lg p-2.5">
                        <div className="text-[10px] text-gray-500">Frequency</div>
                        <div className="text-sm font-medium text-gray-800">
                          {workoutPlan.workouts_per_week}x / week
                        </div>
                      </div>
                    </div>
                    {workoutPlan.focus_areas && workoutPlan.focus_areas.length > 0 && (
                      <div className="flex flex-wrap gap-1">
                        {workoutPlan.focus_areas.map((area, i) => (
                          <span key={i} className="text-[10px] px-1.5 py-0.5 bg-blue-100 text-blue-700 rounded-full">
                            {area}
                          </span>
                        ))}
                      </div>
                    )}
                    <div className="flex items-center gap-1.5 text-xs text-gray-400">
                      <Clock className="w-3 h-3" />
                      Created {new Date(workoutPlan.created_at).toLocaleDateString()}
                    </div>
                    <PlanActions
                      userId={userId!}
                      planType="workout"
                      status={workoutPlan.status}
                      targetDate={workoutPlan.target_date}
                    />
                  </div>
                )}
              </div>
            </div>

            {/* Active Nutrition Plan */}
            <div className="bg-white rounded-xl border border-gray-200 overflow-hidden">
              <div className="px-5 py-4 border-b border-gray-100 flex items-center gap-2">
                <Apple className="w-5 h-5 text-green-600" />
                <h2 className="text-lg font-semibold text-gray-900">Nutrition Plan</h2>
              </div>
              <div className="p-5">
                {nutritionError && (
                  <div className="text-center py-8">
                    <ClipboardList className="w-10 h-10 text-gray-300 mx-auto mb-2" />
                    <p className="text-sm text-gray-500">No active nutrition plan</p>
                    <p className="text-xs text-gray-400 mt-1">
                      Ask the AI coach to create one for you
                    </p>
                  </div>
                )}
                {nutritionPlan && (
                  <div className="space-y-3">
                    <div className="grid grid-cols-2 gap-2">
                      {nutritionPlan.daily_calories && (
                        <div className="bg-gray-50 rounded-lg p-2.5">
                          <div className="text-[10px] text-gray-500">Daily Calories</div>
                          <div className="text-base font-semibold text-green-600">
                            {nutritionPlan.daily_calories}
                          </div>
                          <div className="text-[10px] text-gray-400">kcal</div>
                        </div>
                      )}
                      {nutritionPlan.protein_grams && (
                        <div className="bg-gray-50 rounded-lg p-2.5">
                          <div className="text-[10px] text-gray-500">Protein</div>
                          <div className="text-base font-semibold text-blue-600">
                            {nutritionPlan.protein_grams}g
                          </div>
                        </div>
                      )}
                      {nutritionPlan.carb_grams && (
                        <div className="bg-gray-50 rounded-lg p-2.5">
                          <div className="text-[10px] text-gray-500">Carbs</div>
                          <div className="text-base font-semibold text-amber-600">
                            {nutritionPlan.carb_grams}g
                          </div>
                        </div>
                      )}
                      {nutritionPlan.fat_grams && (
                        <div className="bg-gray-50 rounded-lg p-2.5">
                          <div className="text-[10px] text-gray-500">Fat</div>
                          <div className="text-base font-semibold text-orange-600">
                            {nutritionPlan.fat_grams}g
                          </div>
                        </div>
                      )}
                    </div>
                    {nutritionPlan.meal_suggestions && (
                      <div>
                        <div className="text-[10px] text-gray-500 mb-1">Meal Suggestions</div>
                        <div className="bg-gray-50 rounded-lg p-2.5 text-sm text-gray-700">
                          {Array.isArray((nutritionPlan.meal_suggestions as Record<string, unknown>).items)
                            ? ((nutritionPlan.meal_suggestions as Record<string, unknown>).items as Array<Record<string, unknown>>).map((item, i) => (
                                <div key={i} className="py-1 border-b border-gray-100 last:border-0 text-xs">
                                  {String(item.name || item.meal || item.description || JSON.stringify(item))}
                                </div>
                              ))
                            : <pre className="text-[10px] whitespace-pre-wrap">{JSON.stringify(nutritionPlan.meal_suggestions, null, 2)}</pre>
                          }
                        </div>
                      </div>
                    )}
                    <div className="flex items-center gap-1.5 text-xs text-gray-400">
                      <Clock className="w-3 h-3" />
                      Created {new Date(nutritionPlan.created_at).toLocaleDateString()}
                    </div>
                    <PlanActions
                      userId={userId!}
                      planType="nutrition"
                      status={nutritionPlan.status}
                      targetDate={nutritionPlan.target_date}
                    />
                  </div>
                )}
              </div>
            </div>

            {/* Active Recovery Plan */}
            <div className="bg-white rounded-xl border border-gray-200 overflow-hidden">
              <div className="px-5 py-4 border-b border-gray-100 flex items-center gap-2">
                <Heart className="w-5 h-5 text-purple-600" />
                <h2 className="text-lg font-semibold text-gray-900">Recovery Plan</h2>
              </div>
              <div className="p-5">
                {recoveryError && (
                  <div className="text-center py-8">
                    <ClipboardList className="w-10 h-10 text-gray-300 mx-auto mb-2" />
                    <p className="text-sm text-gray-500">No active recovery plan</p>
                    <p className="text-xs text-gray-400 mt-1">
                      Ask the AI coach for recovery recommendations
                    </p>
                  </div>
                )}
                {recoveryPlan && (
                  <div className="space-y-3">
                    <div>
                      <h3 className="text-base font-semibold text-gray-900">{recoveryPlan.name}</h3>
                      {recoveryPlan.description && (
                        <p className="text-sm text-gray-600 mt-1">{recoveryPlan.description}</p>
                      )}
                    </div>
                    {recoveryPlan.focus_areas && recoveryPlan.focus_areas.length > 0 && (
                      <div>
                        <div className="text-[10px] text-gray-500 mb-1">Focus Areas</div>
                        <div className="flex flex-wrap gap-1">
                          {recoveryPlan.focus_areas.map((area, i) => (
                            <span key={i} className="text-[10px] px-1.5 py-0.5 bg-purple-100 text-purple-700 rounded-full">
                              {area}
                            </span>
                          ))}
                        </div>
                      </div>
                    )}
                    <div className="flex items-center gap-1.5 text-xs text-gray-400">
                      <Clock className="w-3 h-3" />
                      Created {new Date(recoveryPlan.created_at).toLocaleDateString()}
                    </div>
                    <PlanActions
                      userId={userId!}
                      planType="recovery"
                      status={recoveryPlan.status}
                      targetDate={recoveryPlan.target_date}
                    />
                  </div>
                )}
              </div>
            </div>
          </div>

          {/* Recommendations History */}
          <div className="bg-white rounded-xl border border-gray-200 overflow-hidden">
            <div className="px-5 py-4 border-b border-gray-100 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <AlertTriangle className="w-5 h-5 text-amber-500" />
                <h2 className="text-lg font-semibold text-gray-900">Recommendations</h2>
              </div>
              <span className="text-xs text-gray-400">{allRecommendations.length} total</span>
            </div>
            <div className="p-5">
              {allRecommendations.length === 0 ? (
                <div className="text-center py-8">
                  <ClipboardList className="w-10 h-10 text-gray-300 mx-auto mb-2" />
                  <p className="text-sm text-gray-500">No recommendations yet</p>
                  <p className="text-xs text-gray-400 mt-1">
                    Chat with the AI coach to get personalized recommendations
                  </p>
                </div>
              ) : (
                <div className="space-y-3">
                  {allRecommendations.map((rec) => (
                    <RecommendationCard key={rec.id} rec={rec} userId={userId!} />
                  ))}
                </div>
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
