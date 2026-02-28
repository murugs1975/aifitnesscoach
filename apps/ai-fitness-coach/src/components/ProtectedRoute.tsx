import { ReactNode } from 'react';
import { Navigate, useLocation } from 'react-router-dom';
import { useAuth, UserRole } from './AuthProvider';
import { LoadingSpinner } from './LoadingSpinner';

interface ProtectedRouteProps {
  children: ReactNode;
  requiredRole?: UserRole;
}

export function ProtectedRoute({ children, requiredRole }: ProtectedRouteProps) {
  const { user, loading, signOut } = useAuth();
  const location = useLocation();

  if (loading) {
    return <LoadingSpinner fullScreen />;
  }

  if (!user) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  // Check registration status before allowing access
  if (user.registrationStatus === 'pending') {
    return <RegistrationPendingScreen onSignOut={signOut} />;
  }

  if (user.registrationStatus === 'declined') {
    return <RegistrationDeclinedScreen onSignOut={signOut} />;
  }

  // Check role-based access
  if (requiredRole) {
    const hasAccess = checkRoleAccess(user.role, requiredRole);
    if (!hasAccess) {
      return <Navigate to="/my-dashboard" replace />;
    }
  }

  return <>{children}</>;
}

function checkRoleAccess(userRole: UserRole, requiredRole: UserRole): boolean {
  const roleHierarchy: Record<UserRole, number> = {
    user: 0,
    admin: 1,
    super_admin: 2,
  };

  return roleHierarchy[userRole] >= roleHierarchy[requiredRole];
}

function RegistrationPendingScreen({ onSignOut }: { onSignOut: () => void }) {
  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50 px-4">
      <div className="max-w-md w-full text-center space-y-6">
        <div className="mx-auto w-16 h-16 bg-yellow-100 rounded-full flex items-center justify-center">
          <svg className="w-8 h-8 text-yellow-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
        </div>
        <h2 className="text-2xl font-bold text-gray-900">Registration Pending</h2>
        <p className="text-gray-600">
          Your account registration is awaiting admin approval.
          You will be able to access the dashboard once an administrator reviews and approves your request.
        </p>
        <button onClick={onSignOut} className="btn-primary py-2 px-6">
          Sign Out
        </button>
      </div>
    </div>
  );
}

function RegistrationDeclinedScreen({ onSignOut }: { onSignOut: () => void }) {
  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50 px-4">
      <div className="max-w-md w-full text-center space-y-6">
        <div className="mx-auto w-16 h-16 bg-red-100 rounded-full flex items-center justify-center">
          <svg className="w-8 h-8 text-red-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
          </svg>
        </div>
        <h2 className="text-2xl font-bold text-gray-900">Registration Declined</h2>
        <p className="text-gray-600">
          Your account registration has been declined by an administrator.
          If you believe this is an error, please contact support.
        </p>
        <button onClick={onSignOut} className="btn-primary py-2 px-6">
          Sign Out
        </button>
      </div>
    </div>
  );
}
