import { useState } from 'react';
import { Outlet, NavLink, useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from './AuthProvider';
import {
  LayoutDashboard,
  Users,
  Brain,
  Cog,
  BookOpen,

  Activity,
  Settings,
  LogOut,
  Menu,
  X,
  ChevronDown,
  FileText,
  Globe,
  Database,
  HeartPulse,
  MessageSquare,
  ClipboardList,
  UserCircle,
  Smartphone,
  PanelLeftClose,
  PanelLeftOpen,
} from 'lucide-react';
import clsx from 'clsx';
import { ApiStatusBanner } from './ApiStatusBanner';
import { usePendingCount } from '@/hooks/useUsers';

const navigation = [
  // User pages (visible to everyone)
  { name: 'My Dashboard', href: '/my-dashboard', icon: UserCircle },
  { name: 'My Devices', href: '/my-devices', icon: Smartphone },
  { name: 'AI Coach', href: '/coaching-chat', icon: MessageSquare },
  { name: 'My Plans', href: '/my-plans', icon: ClipboardList },
  { name: 'Health Data', href: '/health-data', icon: HeartPulse },

  // Admin pages (admin + super_admin only)
  { name: 'Admin Dashboard', href: '/dashboard', icon: LayoutDashboard, adminOnly: true },
  { name: 'Users', href: '/users', icon: Users, adminOnly: true, badge: 'pendingCount' as const },
  { name: 'Knowledge Base', href: '/knowledge-base', icon: BookOpen, adminOnly: true },
  { name: 'Data Ingestion', href: '/data-ingestion', icon: Database, adminOnly: true },

  { name: 'AI Prompts', href: '/ai-prompts', icon: Brain, adminOnly: true },
  { name: 'Rules Engine', href: '/rules-engine', icon: Cog, adminOnly: true },
  { name: 'Audit Logs', href: '/audit-logs', icon: FileText, adminOnly: true },
  { name: 'System Health', href: '/system-health', icon: Activity, adminOnly: true },
  { name: 'API Endpoints', href: '/api-endpoints', icon: Globe, adminOnly: true },
  { name: 'Settings', href: '/settings', icon: Settings, adminOnly: true },
];

export function Layout() {
  const { user, signOut } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [userMenuOpen, setUserMenuOpen] = useState(false);
  const isAdmin = user?.role === 'admin' || user?.role === 'super_admin';
  const { data: pendingCount = 0 } = usePendingCount(isAdmin);
  const isCoachingChatRoute = location.pathname === '/coaching-chat';

  // Desktop sidebar collapse state — persisted to localStorage
  const [collapsed, setCollapsed] = useState(() => {
    return localStorage.getItem('main-sidebar-collapsed') === 'true';
  });

  const toggleCollapsed = () => {
    setCollapsed((prev) => {
      const next = !prev;
      localStorage.setItem('main-sidebar-collapsed', String(next));
      return next;
    });
  };

  const handleSignOut = async () => {
    await signOut();
    navigate('/login');
  };

  const filteredNavigation = navigation.filter((item) => {
    if (item.adminOnly && !isAdmin) {
      return false;
    }
    return true;
  });

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Mobile sidebar backdrop */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-40 bg-gray-600 bg-opacity-75 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={clsx(
          'fixed inset-y-0 left-0 z-50 bg-white shadow-lg transform transition-all duration-300 ease-in-out lg:translate-x-0',
          sidebarOpen ? 'translate-x-0' : '-translate-x-full',
          collapsed ? 'lg:w-16' : 'w-64'
        )}
      >
        <div className="flex flex-col h-full">
          {/* Logo */}
          <div className="flex items-center justify-between h-16 px-4 border-b border-gray-200">
            <div className={clsx('flex items-center gap-2', collapsed && 'lg:justify-center lg:w-full')}>
              <div className="w-8 h-8 bg-primary-600 rounded-lg flex items-center justify-center flex-shrink-0">
                <span className="text-white font-bold text-sm">AF</span>
              </div>
              <span className={clsx('font-semibold text-gray-900', collapsed && 'lg:hidden')}>AI Fitness Coach</span>
            </div>
            <button
              className="lg:hidden p-1 rounded-md hover:bg-gray-100"
              onClick={() => setSidebarOpen(false)}
            >
              <X className="w-5 h-5 text-gray-500" />
            </button>
          </div>

          {/* Navigation */}
          <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
            {filteredNavigation.map((item) => (
              <NavLink
                key={item.name}
                to={item.href}
                title={collapsed ? item.name : undefined}
                className={({ isActive }) =>
                  clsx(
                    'flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium transition-colors',
                    collapsed && 'lg:justify-center lg:px-2',
                    isActive
                      ? 'bg-primary-50 text-primary-700'
                      : 'text-gray-600 hover:bg-gray-100 hover:text-gray-900'
                  )
                }
                onClick={() => setSidebarOpen(false)}
              >
                <item.icon className="w-5 h-5 flex-shrink-0" />
                <span className={clsx('flex-1', collapsed && 'lg:hidden')}>{item.name}</span>
                {!collapsed && item.badge === 'pendingCount' && pendingCount > 0 && (
                  <span className="bg-yellow-500 text-white text-xs font-bold px-2 py-0.5 rounded-full">
                    {pendingCount}
                  </span>
                )}
              </NavLink>
            ))}
          </nav>

          {/* Collapse toggle (desktop only) */}
          <div className="hidden lg:flex justify-center py-2 border-t border-gray-200">
            <button
              onClick={toggleCollapsed}
              className="p-2 rounded-lg hover:bg-gray-100 transition-colors text-gray-400 hover:text-gray-600"
              title={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            >
              {collapsed ? (
                <PanelLeftOpen className="w-4 h-4" />
              ) : (
                <PanelLeftClose className="w-4 h-4" />
              )}
            </button>
          </div>

          {/* User section */}
          <div className={clsx('p-4 border-t border-gray-200', collapsed && 'lg:p-2')}>
            <div className="relative">
              <button
                onClick={() => setUserMenuOpen(!userMenuOpen)}
                className={clsx(
                  'flex items-center gap-3 w-full p-2 rounded-lg hover:bg-gray-100 transition-colors',
                  collapsed && 'lg:justify-center lg:p-1'
                )}
                title={collapsed ? (user?.displayName || user?.email || 'User') : undefined}
              >
                <div className="w-8 h-8 bg-gray-200 rounded-full flex items-center justify-center flex-shrink-0">
                  <span className="text-sm font-medium text-gray-600">
                    {user?.displayName?.[0] || user?.email?.[0] || 'A'}
                  </span>
                </div>
                <div className={clsx('flex-1 text-left', collapsed && 'lg:hidden')}>
                  <p className="text-sm font-medium text-gray-900 truncate">
                    {user?.displayName || user?.email || 'Admin User'}
                  </p>
                  <p className="text-xs text-gray-500 capitalize">
                    {user?.role?.replace('_', ' ') || 'Admin'}
                  </p>
                </div>
                <ChevronDown className={clsx('w-4 h-4 text-gray-400', collapsed && 'lg:hidden')} />
              </button>

              {userMenuOpen && (
                <div className="absolute bottom-full left-0 right-0 mb-2 bg-white rounded-lg shadow-lg border border-gray-200 py-1">
                  <button
                    onClick={handleSignOut}
                    className="flex items-center gap-2 w-full px-4 py-2 text-sm text-gray-700 hover:bg-gray-100"
                  >
                    <LogOut className="w-4 h-4" />
                    Sign out
                  </button>
                </div>
              )}
            </div>
          </div>
        </div>
      </aside>

      {/* Main content */}
      <div className={clsx(
        'transition-all duration-300',
        collapsed ? 'lg:pl-16' : 'lg:pl-64'
      )}>
        {/* Top bar */}
        <header className={clsx('sticky top-0 z-30 bg-white shadow-sm', isCoachingChatRoute && 'lg:hidden')}>
          <div className={clsx('flex items-center justify-between px-4 lg:px-6', isCoachingChatRoute ? 'h-12' : 'h-16')}>
            <button
              className="lg:hidden p-2 rounded-md hover:bg-gray-100"
              onClick={() => setSidebarOpen(true)}
            >
              <Menu className="w-5 h-5 text-gray-500" />
            </button>
            <div className="flex-1" />
            {/* Pending registrations quick link in header (admin only) */}
            {!isCoachingChatRoute && isAdmin && pendingCount > 0 && (
              <NavLink
                to="/users/pending"
                className="hidden sm:flex items-center gap-2 px-3 py-1.5 rounded-lg bg-yellow-50 text-yellow-700 hover:bg-yellow-100 transition-colors text-sm"
              >
                <span className="w-2 h-2 bg-yellow-500 rounded-full animate-pulse" />
                {pendingCount} pending
              </NavLink>
            )}
          </div>
        </header>

        {!isCoachingChatRoute && <ApiStatusBanner />}

        {/* Page content */}
        <main className={clsx(isCoachingChatRoute ? 'h-[calc(100vh-3rem)] lg:h-screen' : 'p-4 lg:p-6')}>
          <Outlet />
        </main>
      </div>
    </div>
  );
}
