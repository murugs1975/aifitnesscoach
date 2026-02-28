import { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '@/components/AuthProvider';
import {
  useMyProfile,
  useUpdateMyProfile,
  useMyGoals,
  useUpdateMyGoals,
} from '@/hooks/useProfile';
import type {
  UpdateProfileRequest,
  FitnessTargets,
  Gender,
  FitnessLevel,
} from '@/types/profile';
import {
  Smartphone,
  HeartPulse,
  MessageSquare,
  ClipboardList,
  UserCircle,
  ArrowRight,
  Save,
  AlertCircle,
  Loader2,
  Plus,
  X,
} from 'lucide-react';
import clsx from 'clsx';

const TABS = [
  { id: 'personal', label: 'Personal Info' },
  { id: 'fitness', label: 'Fitness Profile' },
  { id: 'health', label: 'Health Info' },
  { id: 'targets', label: 'Fitness Targets' },

] as const;

type TabId = (typeof TABS)[number]['id'];

export default function UserDashboardPage() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const uid = user?.uid ?? null;

  const { data: profile, isLoading: profileLoading } = useMyProfile(uid);
  const { data: goalsData } = useMyGoals(uid);

  const profileSectionRef = useRef<HTMLDivElement>(null);
  const [activeTab, setActiveTab] = useState<TabId>('personal');

  const NAV_TILES = [
    {
      title: 'My Devices',
      description: 'Manage connected devices & sync health data',
      icon: Smartphone,
      color: 'blue' as const,
      route: '/my-devices',
    },
    {
      title: 'Health Data',
      description: 'View activity, sleep, weight & heart rate trends',
      icon: HeartPulse,
      color: 'red' as const,
      route: '/health-data',
    },
    {
      title: 'AI Coach',
      description: 'Chat with your AI fitness coach for advice',
      icon: MessageSquare,
      color: 'primary' as const,
      route: '/coaching-chat',
    },
    {
      title: 'My Plans',
      description: 'View your workout & nutrition plans',
      icon: ClipboardList,
      color: 'green' as const,
      route: '/my-plans',
    },
    {
      title: 'My Profile',
      description: 'Edit your profile & fitness targets',
      icon: UserCircle,
      color: 'indigo' as const,
      route: '',
    },
  ];

  return (
    <div className="space-y-6">
      {/* Page header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900">My Dashboard</h1>
        <p className="text-sm text-gray-500 mt-1">
          Welcome back, {profileLoading ? '...' : (profile?.displayName || user?.displayName || 'there')}!
          Quick access to your fitness tools.
        </p>
      </div>

      {/* ── Navigation Tiles ─────────────────────────────── */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-4">
        {NAV_TILES.map((tile) => {
          const Icon = tile.icon;
          const bgMap: Record<string, string> = {
            blue: 'bg-blue-50',
            red: 'bg-red-50',
            primary: 'bg-primary-50',
            green: 'bg-green-50',
            indigo: 'bg-indigo-50',
          };
          const iconColorMap: Record<string, string> = {
            blue: 'text-blue-600',
            red: 'text-red-500',
            primary: 'text-primary-600',
            green: 'text-green-600',
            indigo: 'text-indigo-600',
          };
          const borderHoverMap: Record<string, string> = {
            blue: 'hover:border-blue-300',
            red: 'hover:border-red-300',
            primary: 'hover:border-primary-300',
            green: 'hover:border-green-300',
            indigo: 'hover:border-indigo-300',
          };
          return (
            <button
              key={tile.title}
              onClick={() => {
                if (tile.route) {
                  navigate(tile.route);
                } else {
                  profileSectionRef.current?.scrollIntoView({ behavior: 'smooth' });
                }
              }}
              className={clsx(
                'bg-white rounded-xl border border-gray-200 p-5 text-left transition-all hover:shadow-md',
                borderHoverMap[tile.color],
              )}
            >
              <div className={clsx('inline-flex p-2.5 rounded-lg mb-3', bgMap[tile.color])}>
                <Icon className={clsx('w-6 h-6', iconColorMap[tile.color])} />
              </div>
              <h3 className="text-sm font-semibold text-gray-900">{tile.title}</h3>
              <p className="text-xs text-gray-500 mt-1 leading-relaxed">{tile.description}</p>
              <span className={clsx('inline-flex items-center gap-1 text-xs font-medium mt-3', iconColorMap[tile.color])}>
                {tile.route ? 'Open' : 'Edit below'} <ArrowRight className="w-3 h-3" />
              </span>
            </button>
          );
        })}
      </div>

      {/* ── Profile Editing Tabs ─────────────────────────── */}
      <div ref={profileSectionRef} className="bg-white rounded-xl border border-gray-200 shadow-sm">
        <div className="border-b border-gray-200">
          <nav className="flex overflow-x-auto -mb-px px-4" aria-label="Profile tabs">
            {TABS.map((tab) => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={clsx(
                  'whitespace-nowrap py-3 px-4 border-b-2 text-sm font-medium transition-colors',
                  activeTab === tab.id
                    ? 'border-primary-500 text-primary-600'
                    : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                )}
              >
                {tab.label}
              </button>
            ))}
          </nav>
        </div>
        <div className="p-6">
          {activeTab === 'personal' && <PersonalInfoTab uid={uid} profile={profile} />}
          {activeTab === 'fitness' && <FitnessProfileTab uid={uid} profile={profile} />}
          {activeTab === 'health' && <HealthInfoTab uid={uid} profile={profile} />}
          {activeTab === 'targets' && <FitnessTargetsTab uid={uid} goalsData={goalsData} />}


        </div>
      </div>
    </div>
  );
}

/* ── Tag Input Component ────────────────────────────────── */

function TagInput({
  tags,
  onChange,
  placeholder,
}: {
  tags: string[];
  onChange: (tags: string[]) => void;
  placeholder?: string;
}) {
  const [input, setInput] = useState('');

  const addTag = () => {
    const trimmed = input.trim();
    if (trimmed && !tags.includes(trimmed)) {
      onChange([...tags, trimmed]);
    }
    setInput('');
  };

  return (
    <div>
      <div className="flex flex-wrap gap-2 mb-2">
        {tags.map((tag) => (
          <span
            key={tag}
            className="inline-flex items-center gap-1 px-2.5 py-1 bg-primary-50 text-primary-700 text-sm rounded-full"
          >
            {tag}
            <button
              type="button"
              onClick={() => onChange(tags.filter((t) => t !== tag))}
              className="hover:text-primary-900"
            >
              <X className="w-3 h-3" />
            </button>
          </span>
        ))}
      </div>
      <div className="flex gap-2">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter') {
              e.preventDefault();
              addTag();
            }
          }}
          placeholder={placeholder}
          className="flex-1 rounded-lg border border-gray-300 px-3 py-2 text-sm focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
        />
        <button
          type="button"
          onClick={addTag}
          className="p-2 rounded-lg border border-gray-300 hover:bg-gray-50"
        >
          <Plus className="w-4 h-4" />
        </button>
      </div>
    </div>
  );
}

/* ── Save Button ────────────────────────────────────────── */

function SaveButton({
  isPending,
  isSuccess,
  isError,
  onClick,
}: {
  isPending: boolean;
  isSuccess: boolean;
  isError: boolean;
  onClick: () => void;
}) {
  return (
    <div className="flex items-center gap-3 pt-4">
      <button
        type="button"
        onClick={onClick}
        disabled={isPending}
        className="inline-flex items-center gap-2 px-4 py-2 bg-primary-600 text-white text-sm font-medium rounded-lg hover:bg-primary-700 disabled:opacity-50 transition-colors"
      >
        {isPending ? (
          <Loader2 className="w-4 h-4 animate-spin" />
        ) : (
          <Save className="w-4 h-4" />
        )}
        Save Changes
      </button>
      {isSuccess && <span className="text-sm text-green-600">Saved successfully!</span>}
      {isError && (
        <span className="text-sm text-red-600 inline-flex items-center gap-1">
          <AlertCircle className="w-4 h-4" /> Failed to save
        </span>
      )}
    </div>
  );
}

/* ── Tab: Personal Info ─────────────────────────────────── */

function PersonalInfoTab({ uid, profile }: { uid: string | null; profile: any }) {
  const updateProfile = useUpdateMyProfile();
  const isDirty = useRef(false);
  const [form, setForm] = useState<UpdateProfileRequest>({
    displayName: profile?.displayName ?? '',
    dateOfBirth: profile?.dateOfBirth ?? '',
    gender: profile?.gender ?? undefined,
    height: profile?.height ?? undefined,
    weight: profile?.weight ?? undefined,
  });

  useEffect(() => {
    if (profile && !isDirty.current) {
      setForm({
        displayName: profile.displayName ?? '',
        dateOfBirth: profile.dateOfBirth ?? '',
        gender: profile.gender ?? undefined,
        height: profile.height ?? undefined,
        weight: profile.weight ?? undefined,
      });
    }
  }, [profile]);

  const updateField = (patch: Partial<UpdateProfileRequest>) => {
    isDirty.current = true;
    setForm((prev) => ({ ...prev, ...patch }));
  };

  const handleSave = () => {
    if (!uid) return;
    updateProfile.mutate({ userId: uid, data: form });
  };

  return (
    <div className="space-y-4 max-w-lg">
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1">Display Name</label>
        <input
          type="text"
          value={form.displayName ?? ''}
          onChange={(e) => updateField({ displayName: e.target.value })}
          className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
        />
      </div>
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1">Date of Birth</label>
        <input
          type="date"
          value={form.dateOfBirth ?? ''}
          onChange={(e) => updateField({ dateOfBirth: e.target.value })}
          className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
        />
      </div>
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1">Gender</label>
        <select
          value={form.gender ?? ''}
          onChange={(e) => updateField({ gender: (e.target.value || undefined) as Gender })}
          className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
        >
          <option value="">Select...</option>
          <option value="male">Male</option>
          <option value="female">Female</option>
          <option value="other">Other</option>
          <option value="prefer_not_to_say">Prefer not to say</option>
        </select>
      </div>
      <div className="grid grid-cols-2 gap-4">
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Height (cm)</label>
          <input
            type="number"
            value={form.height ?? ''}
            onChange={(e) =>
              updateField({ height: e.target.value ? Number(e.target.value) : undefined })
            }
            className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
          />
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-1">Weight (kg)</label>
          <input
            type="number"
            value={form.weight ?? ''}
            onChange={(e) =>
              updateField({ weight: e.target.value ? Number(e.target.value) : undefined })
            }
            className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
          />
        </div>
      </div>
      <SaveButton
        isPending={updateProfile.isPending}
        isSuccess={updateProfile.isSuccess}
        isError={updateProfile.isError}
        onClick={handleSave}
      />
    </div>
  );
}

/* ── Tab: Fitness Profile ───────────────────────────────── */

function FitnessProfileTab({ uid, profile }: { uid: string | null; profile: any }) {
  const updateProfile = useUpdateMyProfile();
  const [fitnessLevel, setFitnessLevel] = useState<FitnessLevel>(
    profile?.fitnessLevel ?? 'beginner'
  );
  const [fitnessGoals, setFitnessGoals] = useState<string[]>(profile?.fitnessGoals ?? []);

  useEffect(() => {
    if (profile) {
      setFitnessLevel(profile.fitnessLevel ?? 'beginner');
      setFitnessGoals(profile.fitnessGoals ?? []);
    }
  }, [profile]);

  const handleSave = () => {
    if (!uid) return;
    updateProfile.mutate({ userId: uid, data: { fitnessLevel, fitnessGoals } });
  };

  return (
    <div className="space-y-4 max-w-lg">
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1">Fitness Level</label>
        <select
          value={fitnessLevel}
          onChange={(e) => setFitnessLevel(e.target.value as FitnessLevel)}
          className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
        >
          <option value="beginner">Beginner</option>
          <option value="intermediate">Intermediate</option>
          <option value="advanced">Advanced</option>
        </select>
      </div>
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1">Fitness Goals</label>
        <TagInput
          tags={fitnessGoals}
          onChange={setFitnessGoals}
          placeholder="e.g. Lose weight, Build muscle..."
        />
      </div>
      <SaveButton
        isPending={updateProfile.isPending}
        isSuccess={updateProfile.isSuccess}
        isError={updateProfile.isError}
        onClick={handleSave}
      />
    </div>
  );
}

/* ── Tab: Health Info ───────────────────────────────────── */

function HealthInfoTab({ uid, profile }: { uid: string | null; profile: any }) {
  const updateProfile = useUpdateMyProfile();
  const [medicalConditions, setMedicalConditions] = useState<string[]>(
    profile?.medicalConditions ?? []
  );
  const [injuries, setInjuries] = useState<string[]>(profile?.injuries ?? []);
  const [allergies, setAllergies] = useState<string[]>(profile?.allergies ?? []);
  const [dietaryRestrictions, setDietaryRestrictions] = useState<string[]>(
    profile?.dietaryRestrictions ?? []
  );

  useEffect(() => {
    if (profile) {
      setMedicalConditions(profile.medicalConditions ?? []);
      setInjuries(profile.injuries ?? []);
      setAllergies(profile.allergies ?? []);
      setDietaryRestrictions(profile.dietaryRestrictions ?? []);
    }
  }, [profile]);

  const handleSave = () => {
    if (!uid) return;
    updateProfile.mutate({
      userId: uid,
      data: { medicalConditions, injuries, allergies, dietaryRestrictions },
    });
  };

  return (
    <div className="space-y-5 max-w-lg">
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1">Medical Conditions</label>
        <TagInput
          tags={medicalConditions}
          onChange={setMedicalConditions}
          placeholder="e.g. Asthma, Diabetes..."
        />
      </div>
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1">Injuries</label>
        <TagInput
          tags={injuries}
          onChange={setInjuries}
          placeholder="e.g. Knee injury, Back pain..."
        />
      </div>
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1">Allergies</label>
        <TagInput
          tags={allergies}
          onChange={setAllergies}
          placeholder="e.g. Peanuts, Shellfish..."
        />
      </div>
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1">
          Dietary Restrictions
        </label>
        <TagInput
          tags={dietaryRestrictions}
          onChange={setDietaryRestrictions}
          placeholder="e.g. Vegan, Gluten-free..."
        />
      </div>
      <SaveButton
        isPending={updateProfile.isPending}
        isSuccess={updateProfile.isSuccess}
        isError={updateProfile.isError}
        onClick={handleSave}
      />
    </div>
  );
}

/* ── Tab: Fitness Targets ───────────────────────────────── */

function FitnessTargetsTab({ uid, goalsData }: { uid: string | null; goalsData: any }) {
  const updateGoals = useUpdateMyGoals();
  const isDirty = useRef(false);

  const [form, setForm] = useState<FitnessTargets>({
    targetWeight: goalsData?.fitnessTargets?.targetWeight ?? undefined,
    weeklyWorkouts: goalsData?.fitnessTargets?.weeklyWorkouts ?? undefined,
    dailyCalories: goalsData?.fitnessTargets?.dailyCalories ?? undefined,
    dailySteps: goalsData?.fitnessTargets?.dailySteps ?? undefined,
  });

  // Only sync from server when the user hasn't made unsaved edits
  useEffect(() => {
    if (goalsData?.fitnessTargets && !isDirty.current) {
      setForm({
        targetWeight: goalsData.fitnessTargets.targetWeight ?? undefined,
        weeklyWorkouts: goalsData.fitnessTargets.weeklyWorkouts ?? undefined,
        dailyCalories: goalsData.fitnessTargets.dailyCalories ?? undefined,
        dailySteps: goalsData.fitnessTargets.dailySteps ?? undefined,
      });
    }
  }, [goalsData]);

  const updateField = (patch: Partial<FitnessTargets>) => {
    isDirty.current = true;
    setForm((prev) => ({ ...prev, ...patch }));
  };

  const handleSave = () => {
    if (!uid) return;
    updateGoals.mutate({ userId: uid, data: form });
  };

  return (
    <div className="space-y-4 max-w-lg">
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1">Target Weight (kg)</label>
        <input
          type="number"
          value={form.targetWeight ?? ''}
          onChange={(e) =>
            updateField({ targetWeight: e.target.value ? Number(e.target.value) : undefined })
          }
          className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
        />
      </div>
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1">
          Weekly Workouts
        </label>
        <input
          type="number"
          min={0}
          max={14}
          value={form.weeklyWorkouts ?? ''}
          onChange={(e) =>
            updateField({ weeklyWorkouts: e.target.value ? Number(e.target.value) : undefined })
          }
          className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
        />
      </div>
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1">
          Daily Calorie Target
        </label>
        <input
          type="number"
          value={form.dailyCalories ?? ''}
          onChange={(e) =>
            updateField({ dailyCalories: e.target.value ? Number(e.target.value) : undefined })
          }
          className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
        />
      </div>
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-1">Daily Steps Target</label>
        <input
          type="number"
          value={form.dailySteps ?? ''}
          onChange={(e) =>
            updateField({ dailySteps: e.target.value ? Number(e.target.value) : undefined })
          }
          className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
        />
      </div>
      <SaveButton
        isPending={updateGoals.isPending}
        isSuccess={updateGoals.isSuccess}
        isError={updateGoals.isError}
        onClick={handleSave}
      />
    </div>
  );
}



