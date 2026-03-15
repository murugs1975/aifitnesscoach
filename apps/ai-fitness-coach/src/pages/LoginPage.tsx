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

      {/* Terms of Use — inline section */}
      <section id="terms" className="py-20 bg-white">
        <div className="max-w-3xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center mb-12">
            <h2 className="text-3xl sm:text-4xl font-extrabold text-gray-900">Terms of Service</h2>
            <p className="mt-3 text-lg text-gray-500">The part nobody reads, but we made it entertaining anyway.</p>
            <p className="text-sm text-gray-400 mt-2">Last updated: March 2026</p>
          </div>

          <div className="space-y-8 text-gray-600 leading-relaxed">
            <div>
              <h3 className="text-lg font-bold text-gray-900 mb-2">1. What This Is</h3>
              <p>
                AI Fitness Coach is a free, non-commercial passion project. We&apos;re not a company.
                We don&apos;t have shareholders, a board of directors, or anyone in a suit.
                We have a cloud bill and a dream.
              </p>
              <p className="mt-2">
                This project exists because we believe everyone deserves access to intelligent fitness
                guidance &mdash; not just people who can afford a personal trainer.
              </p>
            </div>

            <div>
              <h3 className="text-lg font-bold text-gray-900 mb-2">2. The &ldquo;Deal&rdquo;</h3>
              <p>
                We provide AI-powered fitness coaching at no cost. You provide effort.
                There are no hidden fees, no premium upsells, and no &ldquo;free trial that
                conveniently auto-charges you.&rdquo; We literally did not build a payment system.
              </p>
            </div>

            <div>
              <h3 className="text-lg font-bold text-gray-900 mb-2">3. Account Approval</h3>
              <p>
                Registration requires approval. This isn&apos;t elitism &mdash; it&apos;s resource management.
                We prioritize people who demonstrate genuine commitment to their fitness journey.
                Inactive accounts may be reclaimed so someone else can have the spot.
              </p>
            </div>

            <div>
              <h3 className="text-lg font-bold text-gray-900 mb-2">4. AI-Generated Content Disclaimer</h3>
              <p>
                Our AI coach is helpful, but it&apos;s not a doctor, nutritionist, or licensed
                professional of any kind.
              </p>
              <ul className="mt-3 space-y-1.5 text-sm">
                <li className="flex items-start gap-2"><span className="text-red-500 mt-0.5">&bull;</span> Do <strong>NOT</strong> replace professional medical advice with our AI&apos;s suggestions</li>
                <li className="flex items-start gap-2"><span className="text-red-500 mt-0.5">&bull;</span> If something hurts, stop doing it (the AI can&apos;t feel your pain)</li>
                <li className="flex items-start gap-2"><span className="text-red-500 mt-0.5">&bull;</span> Consult your doctor before starting any exercise program</li>
                <li className="flex items-start gap-2"><span className="text-red-500 mt-0.5">&bull;</span> The AI may occasionally suggest leg day. We apologize in advance.</li>
              </ul>
            </div>

            <div>
              <h3 className="text-lg font-bold text-gray-900 mb-2">5. Acceptable Use</h3>
              <p>Don&apos;t try to break, hack, or reverse-engineer the platform. Don&apos;t use it for commercial purposes. Don&apos;t share your account. Don&apos;t abuse the AI coach (it has feelings. Okay, it doesn&apos;t. But still.)</p>
            </div>

            <div>
              <h3 className="text-lg font-bold text-gray-900 mb-2">6. Data &amp; Privacy</h3>
              <p>Short version: we don&apos;t sell your data. See our <a href="#privacy" className="text-blue-600 hover:underline">Privacy Policy</a> below for details.</p>
            </div>

            <div>
              <h3 className="text-lg font-bold text-gray-900 mb-2">7. Service Availability</h3>
              <p>We run this on cloud infrastructure that we pay for out of pocket. We aim for good uptime but don&apos;t guarantee it. If the service goes down, we&apos;re already panicking about it more than you.</p>
            </div>

            <div>
              <h3 className="text-lg font-bold text-gray-900 mb-2">8. Termination</h3>
              <p>We can suspend accounts that violate these terms, are inactive for extended periods, or aren&apos;t being used for actual fitness. You can leave anytime. We won&apos;t send guilt-trip emails. (Maybe one. It&apos;ll be tasteful.)</p>
            </div>

            <div>
              <h3 className="text-lg font-bold text-gray-900 mb-2">9. Limitation of Liability</h3>
              <p>This is a free passion project provided &ldquo;as is&rdquo; with no warranties. We&apos;re not liable for sore muscles (that&apos;s actually a good sign), the AI suggesting leg day, or any decisions you make based on AI-generated advice.</p>
            </div>

            <div>
              <h3 className="text-lg font-bold text-gray-900 mb-2">10. Changes &amp; Contact</h3>
              <p>We may update these terms occasionally. Questions? Concerns? Compliments? Reach out to us. We read everything.</p>
            </div>
          </div>
        </div>
      </section>

      {/* Privacy Policy — inline section */}
      <section id="privacy" className="py-20 bg-gray-50">
        <div className="max-w-3xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center mb-12">
            <h2 className="text-3xl sm:text-4xl font-extrabold text-gray-900">Privacy Policy</h2>
            <p className="mt-3 text-lg text-gray-500">Your 2am snack habits are safe with us.</p>
            <p className="text-sm text-gray-400 mt-2">Last updated: March 2026</p>
          </div>

          {/* TL;DR */}
          <div className="p-6 rounded-2xl bg-blue-50 border border-blue-100 mb-10">
            <h3 className="text-lg font-bold text-gray-900 mb-2">The Short Version</h3>
            <p className="text-gray-600 leading-relaxed">
              We collect what we need to make the app work. We don&apos;t sell it. We don&apos;t
              trade it. We don&apos;t use it to train other AI models. Your data is encrypted,
              and frankly, we have better things to do than look at it.
            </p>
          </div>

          <div className="space-y-8 text-gray-600 leading-relaxed">
            <div>
              <h3 className="text-lg font-bold text-gray-900 mb-2">1. Who We Are</h3>
              <p>AI Fitness Coach is a non-commercial project run by fitness enthusiasts who happen to know how to code. We don&apos;t have a &ldquo;data monetization strategy.&rdquo; We have a PostgreSQL database and good intentions.</p>
            </div>

            <div>
              <h3 className="text-lg font-bold text-gray-900 mb-2">2. What We Collect</h3>
              <div className="space-y-3 text-sm">
                <p><strong className="text-gray-800">Account Info:</strong> Name, email (Firebase Auth), display name</p>
                <p><strong className="text-gray-800">Health &amp; Fitness:</strong> Workout logs, nutrition data, device metrics (steps, heart rate, sleep, weight)</p>
                <p><strong className="text-gray-800">Device Data:</strong> Fitbit/Apple Watch/Garmin via OAuth 2.0 with PKCE. Tokens encrypted with Fernet.</p>
                <p><strong className="text-gray-800">Chat Data:</strong> Conversations and voice transcriptions (for coaching continuity)</p>
                <p><strong className="text-gray-800">Usage Data:</strong> Basic analytics and error logs</p>
              </div>
            </div>

            <div>
              <h3 className="text-lg font-bold text-gray-900 mb-2">3. How We Use Your Data</h3>
              <ul className="space-y-1.5 text-sm">
                <li className="flex items-start gap-2"><span className="text-green-500 mt-0.5">&bull;</span> To provide personalized fitness coaching</li>
                <li className="flex items-start gap-2"><span className="text-green-500 mt-0.5">&bull;</span> To generate workout and nutrition plans</li>
                <li className="flex items-start gap-2"><span className="text-green-500 mt-0.5">&bull;</span> To sync with your wearable devices</li>
                <li className="flex items-start gap-2"><span className="text-green-500 mt-0.5">&bull;</span> To remember your preferences and progress</li>
              </ul>
              <p className="mt-3 font-semibold text-gray-800 text-sm">We do NOT:</p>
              <ul className="mt-1.5 space-y-1.5 text-sm">
                <li className="flex items-start gap-2"><span className="text-red-500 mt-0.5">&bull;</span> Sell your data to anyone</li>
                <li className="flex items-start gap-2"><span className="text-red-500 mt-0.5">&bull;</span> Train AI models on your data</li>
                <li className="flex items-start gap-2"><span className="text-red-500 mt-0.5">&bull;</span> Share with advertisers or third parties</li>
              </ul>
            </div>

            <div>
              <h3 className="text-lg font-bold text-gray-900 mb-2">4. Where Your Data Lives</h3>
              <p className="text-sm">
                <strong>Auth:</strong> Firebase (Google Cloud) &bull; <strong>Database:</strong> PostgreSQL on Cloud SQL (encrypted at rest) &bull; <strong>Services:</strong> Cloud Run (us-central1) &bull; <strong>OAuth tokens:</strong> Fernet-encrypted
              </p>
            </div>

            <div>
              <h3 className="text-lg font-bold text-gray-900 mb-2">5. Who Can See Your Data</h3>
              <p>You, the AI coach (it needs your data to coach you), and system administrators for maintenance. Nobody else. We don&apos;t share data with third parties.</p>
            </div>

            <div>
              <h3 className="text-lg font-bold text-gray-900 mb-2">6. Data Retention &amp; Your Rights</h3>
              <p>Active accounts: data retained. Deleted accounts: removed within 30 days. You can access, export, delete, or correct your data anytime. Want it gone? Ask us. No 47-step process.</p>
            </div>

            <div>
              <h3 className="text-lg font-bold text-gray-900 mb-2">7. Cookies</h3>
              <p>Minimal cookies for authentication and basic analytics. No tracking cookies, no advertising cookies, no cookie consent nightmares.</p>
            </div>

            <div>
              <h3 className="text-lg font-bold text-gray-900 mb-2">8. Security</h3>
              <p className="text-sm">All data encrypted at rest and in transit (TLS everywhere). OAuth tokens encrypted with Fernet. Firebase Authentication for secure login. Cloud SQL with enforced SSL. We don&apos;t store passwords.</p>
            </div>

            <div>
              <h3 className="text-lg font-bold text-gray-900 mb-2">9. Children &amp; Contact</h3>
              <p>Not intended for users under 16. Privacy questions? Reach out — we&apos;ll respond as quickly as our day jobs allow.</p>
            </div>
          </div>
        </div>
      </section>

      <LandingCTA />
      <LandingFooter />
      <CookieBanner />
    </div>
  );
}
