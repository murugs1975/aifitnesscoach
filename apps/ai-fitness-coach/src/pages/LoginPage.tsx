import { useEffect, useState } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { useAuth } from '@/components/AuthProvider';
import {
  LandingHeader,
  LandingHero,
  LandingFeatures,
  LandingPricing,
  LandingTestimonials,
  LandingFAQ,
  LandingCTA,
  LandingFooter,
  AuthFormPanel,
} from '@/components/landing';

function SocialProofBar() {
  const avatars = [
    { initials: 'JM', gradient: 'from-indigo-500 to-purple-600' },
    { initials: 'AK', gradient: 'from-pink-500 to-rose-500' },
    { initials: 'SR', gradient: 'from-blue-500 to-cyan-500' },
    { initials: 'TL', gradient: 'from-green-500 to-emerald-500' },
    { initials: 'DP', gradient: 'from-orange-500 to-yellow-500' },
  ];

  return (
    <section className="py-12 bg-gray-50 border-y border-gray-100">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 text-center">
        <div className="flex justify-center mb-4">
          {avatars.map((a, i) => (
            <div
              key={a.initials}
              className={`w-10 h-10 rounded-full bg-gradient-to-br ${a.gradient} flex items-center justify-center text-white text-xs font-bold border-2 border-white`}
              style={{ marginLeft: i > 0 ? -8 : 0, zIndex: avatars.length - i }}
            >
              {a.initials}
            </div>
          ))}
          <div
            className="w-10 h-10 rounded-full bg-gray-200 flex items-center justify-center text-gray-400 text-sm font-bold border-2 border-white"
            style={{ marginLeft: -8 }}
          >
            +
          </div>
        </div>
        <p className="text-3xl font-extrabold bg-gradient-to-r from-blue-600 to-purple-600 bg-clip-text text-transparent">
          12,847
        </p>
        <p className="text-gray-600 mt-1">people building better habits with AI Fitness Coach</p>
        <p className="text-xs text-gray-400 italic mt-2">
          Join 12,847 people who also Googled &ldquo;how to get fit without trying&rdquo;
        </p>
      </div>
    </section>
  );
}

function CookieBanner() {
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    const timer = setTimeout(() => setVisible(true), 2500);
    return () => clearTimeout(timer);
  }, []);

  if (!visible) return null;

  return (
    <div className="fixed bottom-0 left-0 right-0 z-50 bg-white border-t border-gray-200 shadow-2xl shadow-gray-900/10 transition-transform duration-500">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4 flex flex-col sm:flex-row items-center justify-between gap-4">
        <p className="text-sm text-gray-500 text-center sm:text-left">
          We use cookies to improve your experience. Declining won&apos;t make us passive-aggressive,
          but our analytics team will be sad.
        </p>
        <div className="flex gap-3 flex-shrink-0">
          <button
            onClick={() => setVisible(false)}
            className="px-5 py-2 text-sm font-medium text-gray-500 border border-gray-300 rounded-lg hover:bg-gray-50 transition-colors"
          >
            Decline
          </button>
          <button
            onClick={() => setVisible(false)}
            className="px-5 py-2 text-sm font-medium text-white bg-gradient-to-r from-blue-500 to-purple-600 rounded-lg hover:from-blue-600 hover:to-purple-700 transition-all"
          >
            Accept
          </button>
        </div>
      </div>
    </div>
  );
}

export default function LoginPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const { user } = useAuth();

  const from = (location.state as { from?: { pathname: string } })?.from?.pathname || '/dashboard';

  useEffect(() => {
    if (user) {
      navigate(from, { replace: true });
    }
  }, [user, navigate, from]);

  return (
    <div className="min-h-screen bg-white">
      <LandingHeader />

      {/* Hero section: dark gradient background with two-column layout */}
      <section
        id="hero"
        className="relative pt-32 pb-20 lg:pt-40 lg:pb-28 bg-gradient-to-br from-gray-900 via-indigo-950 to-gray-900 overflow-hidden"
      >
        {/* Subtle radial glow */}
        <div className="absolute top-0 left-1/2 -translate-x-1/2 w-[800px] h-[600px] bg-blue-500/5 rounded-full blur-3xl pointer-events-none" />

        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 relative z-10">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-12 items-center">
            <LandingHero />
            <div className="flex justify-center lg:justify-end">
              <AuthFormPanel className="w-full max-w-md" />
            </div>
          </div>
        </div>
      </section>

      <SocialProofBar />
      <LandingFeatures />
      <LandingPricing />
      <LandingTestimonials />
      <LandingFAQ />
      <LandingCTA />
      <LandingFooter />
      <CookieBanner />
    </div>
  );
}
