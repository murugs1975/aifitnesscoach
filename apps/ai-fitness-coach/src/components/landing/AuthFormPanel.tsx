import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { signInWithEmailAndPassword, createUserWithEmailAndPassword, updateProfile, sendPasswordResetEmail } from 'firebase/auth';
import { auth } from '@/config/firebase';
import { registerUser } from '@/services/registration-service';

const loginSchema = z.object({
  email: z.string().email('Please enter a valid email address'),
  password: z.string().min(6, 'Password must be at least 6 characters'),
  rememberMe: z.boolean().optional(),
});

const DEVICE_TYPES = [
  { value: 'apple_watch', label: 'Apple Watch' },
  { value: 'fitbit', label: 'Fitbit' },
  { value: 'garmin', label: 'Garmin' },
] as const;

const registerSchema = z.object({
  displayName: z.string().min(1, 'Display name is required').max(100),
  deviceType: z.string().min(1, 'Please select your device type'),
  deviceId: z.string().min(1, 'Device ID is required'),
  email: z.string().email('Please enter a valid email address'),
  password: z.string().min(6, 'Password must be at least 6 characters'),
  confirmPassword: z.string().min(6, 'Please confirm your password'),
}).refine((data) => data.password === data.confirmPassword, {
  message: 'Passwords do not match',
  path: ['confirmPassword'],
});

type LoginFormData = z.infer<typeof loginSchema>;
type RegisterFormData = z.infer<typeof registerSchema>;

interface AuthFormPanelProps {
  className?: string;
}

export default function AuthFormPanel({ className = '' }: AuthFormPanelProps) {
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [mode, setMode] = useState<'login' | 'register' | 'forgot'>('login');
  const [registrationSuccess, setRegistrationSuccess] = useState(false);
  const [resetEmail, setResetEmail] = useState('');
  const [resetSent, setResetSent] = useState(false);

  const loginForm = useForm<LoginFormData>({
    resolver: zodResolver(loginSchema),
    defaultValues: { email: '', password: '', rememberMe: false },
  });

  const registerForm = useForm<RegisterFormData>({
    resolver: zodResolver(registerSchema),
    defaultValues: { displayName: '', deviceType: '', deviceId: '', email: '', password: '', confirmPassword: '' },
  });

  const onLogin = async (data: LoginFormData) => {
    setIsLoading(true);
    setError(null);

    try {
      await signInWithEmailAndPassword(auth, data.email, data.password);
    } catch (err: any) {
      const code = err?.code as string | undefined;
      if (code === 'auth/user-not-found' || code === 'auth/wrong-password' || code === 'auth/invalid-credential') {
        setError('Invalid email or password. Please try again.');
      } else if (code === 'auth/too-many-requests') {
        setError('Too many failed attempts. Please try again later.');
      } else {
        setError('Sign-in failed. Please check your connection and try again.');
      }
      setIsLoading(false);
    }
  };

  const onRegister = async (data: RegisterFormData) => {
    setIsLoading(true);
    setError(null);

    try {
      const credential = await createUserWithEmailAndPassword(auth, data.email, data.password);
      await updateProfile(credential.user, { displayName: data.displayName });

      try {
        await registerUser({
          display_name: data.displayName,
          device_type: data.deviceType,
          device_id: data.deviceId.trim(),
        });
      } catch (apiErr: any) {
        // Backend rejected — clean up Firebase account
        await credential.user.delete();
        const msg = apiErr?.detail?.error?.message || 'Registration failed. Please try again.';
        setError(msg);
        setIsLoading(false);
        return;
      }

      await auth.signOut();
      setRegistrationSuccess(true);
    } catch (err: any) {
      const code = err?.code as string | undefined;
      if (code === 'auth/email-already-in-use') {
        setError('An account with this email already exists. Please sign in instead.');
      } else if (code === 'auth/weak-password') {
        setError('Password is too weak. Please use at least 6 characters.');
      } else {
        setError('Registration failed. Please try again.');
      }
    } finally {
      setIsLoading(false);
    }
  };

  const onForgotPassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsLoading(true);
    setError(null);
    try {
      await sendPasswordResetEmail(auth, resetEmail);
      setResetSent(true);
    } catch (err: any) {
      const code = err?.code as string | undefined;
      if (code === 'auth/user-not-found') {
        setError('No account found with this email address.');
      } else if (code === 'auth/too-many-requests') {
        setError('Too many requests. Please try again later.');
      } else if (code === 'auth/invalid-email') {
        setError('Please enter a valid email address.');
      } else {
        setError('Failed to send reset email. Please try again.');
      }
    } finally {
      setIsLoading(false);
    }
  };

  const switchMode = (newMode: 'login' | 'register' | 'forgot') => {
    setMode(newMode);
    setError(null);
    setRegistrationSuccess(false);
    setResetSent(false);
    setResetEmail('');
  };

  if (registrationSuccess) {
    return (
      <div className={`bg-white rounded-2xl shadow-lg p-8 ${className}`}>
        <div className="text-center">
          <div className="mx-auto w-16 h-16 bg-green-100 rounded-full flex items-center justify-center">
            <svg className="w-8 h-8 text-green-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
            </svg>
          </div>
          <h2 className="mt-6 text-2xl font-bold text-gray-900">Registration Submitted</h2>
          <p className="mt-4 text-gray-600">
            Your registration request has been submitted successfully. An administrator will review
            and approve your account. You will be able to sign in once your account is approved.
          </p>
          <button
            onClick={() => switchMode('login')}
            className="mt-6 btn-primary py-2 px-6"
          >
            Back to Sign In
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className={`bg-white rounded-2xl shadow-lg p-8 ${className}`}>
      <div className="text-center mb-6">
        <div className="mx-auto w-12 h-12 bg-primary-600 rounded-xl flex items-center justify-center">
          <span className="text-white font-bold text-lg">AF</span>
        </div>
        <h2 className="mt-4 text-2xl font-bold text-gray-900">
          {mode === 'login' ? 'Welcome Back' : mode === 'register' ? 'Create Account' : 'Reset Password'}
        </h2>
        <p className="mt-1 text-sm text-gray-600">
          {mode === 'login'
            ? 'Sign in to access your dashboard'
            : mode === 'register'
              ? 'Register to get started'
              : 'Recover your account access'}
        </p>
      </div>

      {/* Mode toggle */}
      {mode !== 'forgot' && <div className="flex rounded-lg bg-gray-100 p-1 mb-6">
        <button
          type="button"
          onClick={() => switchMode('login')}
          className={`flex-1 py-2 text-sm font-medium rounded-md transition-colors ${
            mode === 'login'
              ? 'bg-white text-gray-900 shadow-sm'
              : 'text-gray-500 hover:text-gray-700'
          }`}
        >
          Sign In
        </button>
        <button
          type="button"
          onClick={() => switchMode('register')}
          className={`flex-1 py-2 text-sm font-medium rounded-md transition-colors ${
            mode === 'register'
              ? 'bg-white text-gray-900 shadow-sm'
              : 'text-gray-500 hover:text-gray-700'
          }`}
        >
          Register
        </button>
      </div>}

      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded-lg text-sm mb-4">
          {error}
        </div>
      )}

      {/* Login form */}
      {mode === 'login' && (
        <form className="space-y-4" onSubmit={loginForm.handleSubmit(onLogin)}>
          <div>
            <label htmlFor="login-email" className="label">Email address</label>
            <input
              {...loginForm.register('email')}
              id="login-email"
              type="email"
              autoComplete="email"
              className={`input ${loginForm.formState.errors.email ? 'input-error' : ''}`}
              placeholder="admin@example.com"
            />
            {loginForm.formState.errors.email && (
              <p className="mt-1 text-sm text-red-600">{loginForm.formState.errors.email.message}</p>
            )}
          </div>
          <div>
            <label htmlFor="login-password" className="label">Password</label>
            <input
              {...loginForm.register('password')}
              id="login-password"
              type="password"
              autoComplete="current-password"
              className={`input ${loginForm.formState.errors.password ? 'input-error' : ''}`}
              placeholder="Enter your password"
            />
            {loginForm.formState.errors.password && (
              <p className="mt-1 text-sm text-red-600">{loginForm.formState.errors.password.message}</p>
            )}
          </div>

          <div className="flex items-center justify-between">
            <div className="flex items-center">
              <input
                {...loginForm.register('rememberMe')}
                id="remember-me"
                type="checkbox"
                className="h-4 w-4 text-primary-600 focus:ring-primary-500 border-gray-300 rounded"
              />
              <label htmlFor="remember-me" className="ml-2 block text-sm text-gray-700">
                Remember me
              </label>
            </div>
            <button
              type="button"
              onClick={() => switchMode('forgot')}
              className="text-sm font-medium text-primary-600 hover:text-primary-500"
            >
              Forgot password?
            </button>
          </div>

          <button type="submit" disabled={isLoading} className="btn-primary w-full py-3 text-base">
            {isLoading ? (
              <span className="flex items-center justify-center gap-2">
                <svg className="animate-spin h-5 w-5 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                </svg>
                Signing in...
              </span>
            ) : (
              'Sign in'
            )}
          </button>
          <p className="text-center text-xs text-gray-400 mt-2">
            Newly registered accounts require admin approval before sign-in.
          </p>
        </form>
      )}

      {/* Register form */}
      {mode === 'register' && (
        <form className="space-y-4" onSubmit={registerForm.handleSubmit(onRegister)}>
          <div className="bg-blue-50 border border-blue-200 text-blue-700 px-4 py-3 rounded-lg text-sm">
            Your account will require admin approval before you can sign in. Please have your wearable device details ready.
          </div>
          <div>
            <label htmlFor="reg-name" className="label">Display Name</label>
            <input
              {...registerForm.register('displayName')}
              id="reg-name"
              type="text"
              autoComplete="name"
              className={`input ${registerForm.formState.errors.displayName ? 'input-error' : ''}`}
              placeholder="Your full name"
            />
            {registerForm.formState.errors.displayName && (
              <p className="mt-1 text-sm text-red-600">{registerForm.formState.errors.displayName.message}</p>
            )}
          </div>
          <div>
            <label htmlFor="reg-device-type" className="label">Device Type</label>
            <select
              {...registerForm.register('deviceType')}
              id="reg-device-type"
              className={`input ${registerForm.formState.errors.deviceType ? 'input-error' : ''}`}
            >
              <option value="">Select Device Type</option>
              {DEVICE_TYPES.map((dt) => (
                <option key={dt.value} value={dt.value}>{dt.label}</option>
              ))}
            </select>
            {registerForm.formState.errors.deviceType && (
              <p className="mt-1 text-sm text-red-600">{registerForm.formState.errors.deviceType.message}</p>
            )}
          </div>
          <div>
            <label htmlFor="reg-device-id" className="label">Device ID</label>
            <input
              {...registerForm.register('deviceId')}
              id="reg-device-id"
              type="text"
              className={`input ${registerForm.formState.errors.deviceId ? 'input-error' : ''}`}
              placeholder="Your device serial number or user ID"
            />
            <p className="mt-1 text-xs text-gray-500">Contact your administrator if you're unsure about your Device ID.</p>
            {registerForm.formState.errors.deviceId && (
              <p className="mt-1 text-sm text-red-600">{registerForm.formState.errors.deviceId.message}</p>
            )}
          </div>
          <div>
            <label htmlFor="reg-email" className="label">Email address</label>
            <input
              {...registerForm.register('email')}
              id="reg-email"
              type="email"
              autoComplete="email"
              className={`input ${registerForm.formState.errors.email ? 'input-error' : ''}`}
              placeholder="you@example.com"
            />
            {registerForm.formState.errors.email && (
              <p className="mt-1 text-sm text-red-600">{registerForm.formState.errors.email.message}</p>
            )}
          </div>
          <div>
            <label htmlFor="reg-password" className="label">Password</label>
            <input
              {...registerForm.register('password')}
              id="reg-password"
              type="password"
              autoComplete="new-password"
              className={`input ${registerForm.formState.errors.password ? 'input-error' : ''}`}
              placeholder="At least 6 characters"
            />
            {registerForm.formState.errors.password && (
              <p className="mt-1 text-sm text-red-600">{registerForm.formState.errors.password.message}</p>
            )}
          </div>
          <div>
            <label htmlFor="reg-confirm" className="label">Confirm Password</label>
            <input
              {...registerForm.register('confirmPassword')}
              id="reg-confirm"
              type="password"
              autoComplete="new-password"
              className={`input ${registerForm.formState.errors.confirmPassword ? 'input-error' : ''}`}
              placeholder="Repeat your password"
            />
            {registerForm.formState.errors.confirmPassword && (
              <p className="mt-1 text-sm text-red-600">{registerForm.formState.errors.confirmPassword.message}</p>
            )}
          </div>

          <button type="submit" disabled={isLoading} className="btn-primary w-full py-3 text-base">
            {isLoading ? (
              <span className="flex items-center justify-center gap-2">
                <svg className="animate-spin h-5 w-5 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                </svg>
                Creating account...
              </span>
            ) : (
              'Create Account'
            )}
          </button>
        </form>
      )}

      {/* Forgot password form */}
      {mode === 'forgot' && (
        resetSent ? (
          <div className="text-center">
            <div className="mx-auto w-16 h-16 bg-green-100 rounded-full flex items-center justify-center">
              <svg className="w-8 h-8 text-green-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
              </svg>
            </div>
            <h2 className="mt-6 text-2xl font-bold text-gray-900">Check Your Email</h2>
            <p className="mt-4 text-gray-600">
              We've sent password reset instructions to <strong>{resetEmail}</strong>.
              Please check your inbox and follow the link to reset your password.
            </p>
            <button
              onClick={() => switchMode('login')}
              className="mt-6 btn-primary py-2 px-6"
            >
              Back to Sign In
            </button>
          </div>
        ) : (
          <>
            <p className="text-sm text-gray-600 mb-4">
              Enter your email address and we'll send you a link to reset your password.
            </p>
            <form onSubmit={onForgotPassword} className="space-y-4">
              <div>
                <label htmlFor="reset-email" className="label">Email address</label>
                <input
                  id="reset-email"
                  type="email"
                  value={resetEmail}
                  onChange={(e) => setResetEmail(e.target.value)}
                  className="input"
                  placeholder="admin@example.com"
                  required
                />
              </div>
              <button type="submit" disabled={isLoading} className="btn-primary w-full py-3 text-base">
                {isLoading ? (
                  <span className="flex items-center justify-center gap-2">
                    <svg className="animate-spin h-5 w-5 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                      <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                      <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                    </svg>
                    Sending...
                  </span>
                ) : (
                  'Send Reset Link'
                )}
              </button>
              <button
                type="button"
                onClick={() => switchMode('login')}
                className="w-full text-sm text-gray-600 hover:text-gray-900"
              >
                Back to Sign In
              </button>
            </form>
          </>
        )
      )}
    </div>
  );
}
