import { createContext, useContext, useEffect, useState, ReactNode } from 'react';
import { onAuthStateChanged, User as FirebaseUser } from 'firebase/auth';
import { auth } from '@/config/firebase';
import { apiClient } from '@/services/api-client';

export type UserRole = 'user' | 'admin' | 'super_admin';

export interface AdminUser {
  uid: string;
  email: string;
  displayName: string | null;
  role: UserRole;
  photoURL: string | null;
  registrationStatus?: string;
}

interface AuthContextType {
  user: AdminUser | null;
  firebaseUser: FirebaseUser | null;
  loading: boolean;
  error: Error | null;
  signOut: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

interface AuthProviderProps {
  children: ReactNode;
}

export function AuthProvider({ children }: AuthProviderProps) {
  const [user, setUser] = useState<AdminUser | null>(null);
  const [firebaseUser, setFirebaseUser] = useState<FirebaseUser | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<Error | null>(null);

  useEffect(() => {
    const unsubscribe = onAuthStateChanged(auth, async (fbUser) => {
      try {
        if (fbUser) {
          setFirebaseUser(fbUser);
          const adminUser = await buildAdminUser(fbUser);
          setUser(adminUser);
        } else {
          setFirebaseUser(null);
          setUser(null);
        }
      } catch (err) {
        setError(err instanceof Error ? err : new Error('Authentication error'));
      } finally {
        setLoading(false);
      }
    });
    return () => unsubscribe();
  }, []);

  const signOut = async () => {
    await auth.signOut();
    setUser(null);
    setFirebaseUser(null);
  };

  const value: AuthContextType = {
    user,
    firebaseUser,
    loading,
    error,
    signOut,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}

async function buildAdminUser(fbUser: FirebaseUser): Promise<AdminUser> {
  // Check custom claims for role as fallback
  const idTokenResult = await fbUser.getIdTokenResult();
  const claimsRole = (idTokenResult.claims['role'] as UserRole) || 'user';

  // Fetch user profile from backend to get role, displayName, and registration status
  let registrationStatus: string | undefined;
  let role: UserRole = claimsRole;
  let displayName: string | null = fbUser.displayName;
  try {
    const profile = await apiClient.get<{ registrationStatus: string; role: UserRole; displayName?: string }>(`/users/${fbUser.uid}`);
    registrationStatus = profile.registrationStatus;
    if (profile.role) {
      role = profile.role;
    }
    if (profile.displayName) {
      displayName = profile.displayName;
    }
  } catch {
    // 404 = no backend profile (legacy admin or pre-registration user) — use claims role
  }

  return {
    uid: fbUser.uid,
    email: fbUser.email ?? '',
    displayName,
    role,
    photoURL: fbUser.photoURL,
    registrationStatus,
  };
}
