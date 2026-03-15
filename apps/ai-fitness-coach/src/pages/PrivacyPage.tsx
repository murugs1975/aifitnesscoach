export default function PrivacyPage() {
  return (
    <div className="min-h-screen bg-white">
      {/* Header */}
      <header className="fixed top-0 left-0 right-0 z-50 bg-gray-900/90 backdrop-blur-md border-b border-gray-800">
        <nav className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            <a href="/login" className="flex items-center gap-2">
              <div className="w-8 h-8 bg-gradient-to-br from-blue-500 to-purple-600 rounded-lg flex items-center justify-center">
                <span className="text-white font-bold text-sm">AF</span>
              </div>
              <span className="text-lg font-bold text-white">AI Fitness Coach</span>
            </a>
            <a
              href="/login"
              className="text-sm font-medium text-gray-300 hover:text-white transition-colors"
            >
              &larr; Back to Home
            </a>
          </div>
        </nav>
      </header>

      {/* Mini hero banner */}
      <section className="pt-28 pb-12 bg-gradient-to-br from-gray-900 via-indigo-950 to-gray-900">
        <div className="max-w-3xl mx-auto px-4 sm:px-6 lg:px-8 text-center">
          <h1 className="text-3xl sm:text-4xl font-extrabold text-white">
            Privacy Policy
          </h1>
          <p className="mt-3 text-lg text-gray-400">
            Your 2am snack habits are safe with us.
          </p>
        </div>
      </section>

      {/* Content */}
      <main className="py-16">
        <div className="max-w-3xl mx-auto px-4 sm:px-6 lg:px-8">
          <p className="text-sm text-gray-400 mb-10">Last updated: March 2026</p>

          {/* TL;DR */}
          <div className="p-6 rounded-2xl bg-blue-50 border border-blue-100 mb-12">
            <h2 className="text-lg font-bold text-gray-900 mb-2">The Short Version</h2>
            <p className="text-gray-600 leading-relaxed">
              We collect what we need to make the app work. We don&apos;t sell it. We don&apos;t
              trade it. We don&apos;t use it to train other AI models. Your data is encrypted,
              and frankly, we have better things to do than look at it. That&apos;s the whole
              policy. But lawyers like details, so here are the details:
            </p>
          </div>

          <div className="space-y-10 text-gray-600 leading-relaxed">
            {/* 1 */}
            <section>
              <h2 className="text-xl font-bold text-gray-900 mb-3">1. Who We Are</h2>
              <p>
                AI Fitness Coach is a non-commercial project run by fitness enthusiasts who happen
                to know how to code. We&apos;re not a corporation. We don&apos;t have a &ldquo;data
                monetization strategy.&rdquo; We have a PostgreSQL database and good intentions.
              </p>
            </section>

            {/* 2 */}
            <section>
              <h2 className="text-xl font-bold text-gray-900 mb-3">2. What We Collect</h2>

              <h3 className="text-base font-semibold text-gray-800 mt-4 mb-2">a) Account Information</h3>
              <ul className="space-y-1.5">
                <li className="flex items-start gap-2">
                  <span className="text-gray-400 mt-1 flex-shrink-0">&#x2022;</span>
                  <span>Name and email address (for authentication via Firebase)</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-gray-400 mt-1 flex-shrink-0">&#x2022;</span>
                  <span>Display name (so the AI doesn&apos;t call you &ldquo;User #4,827&rdquo;)</span>
                </li>
              </ul>

              <h3 className="text-base font-semibold text-gray-800 mt-4 mb-2">b) Health &amp; Fitness Data</h3>
              <ul className="space-y-1.5">
                <li className="flex items-start gap-2">
                  <span className="text-gray-400 mt-1 flex-shrink-0">&#x2022;</span>
                  <span>Workout logs and exercise history</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-gray-400 mt-1 flex-shrink-0">&#x2022;</span>
                  <span>Nutrition data and meal logs</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-gray-400 mt-1 flex-shrink-0">&#x2022;</span>
                  <span>Health metrics from connected devices (steps, heart rate, sleep data, weight)</span>
                </li>
              </ul>
              <p className="mt-2 text-sm text-gray-500 italic">
                We collect this because&hellip; it&apos;s a fitness app. This is literally the point.
              </p>

              <h3 className="text-base font-semibold text-gray-800 mt-4 mb-2">c) Device &amp; Wearable Data</h3>
              <ul className="space-y-1.5">
                <li className="flex items-start gap-2">
                  <span className="text-gray-400 mt-1 flex-shrink-0">&#x2022;</span>
                  <span>Fitbit, Apple Watch, or Garmin data synced via authorized integrations</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-gray-400 mt-1 flex-shrink-0">&#x2022;</span>
                  <span>Device type and sync status</span>
                </li>
              </ul>
              <p className="mt-2">
                We use OAuth 2.0 with PKCE for Fitbit integration. We store your OAuth tokens
                encrypted with Fernet symmetric encryption. We only request the scopes we need
                (activity, sleep, heart rate, weight).
              </p>

              <h3 className="text-base font-semibold text-gray-800 mt-4 mb-2">d) Chat &amp; Coaching Data</h3>
              <ul className="space-y-1.5">
                <li className="flex items-start gap-2">
                  <span className="text-gray-400 mt-1 flex-shrink-0">&#x2022;</span>
                  <span>Your conversations with the AI coach</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-gray-400 mt-1 flex-shrink-0">&#x2022;</span>
                  <span>Voice chat transcriptions</span>
                </li>
              </ul>
              <p className="mt-2">
                We keep these to provide continuity in your coaching experience. The AI remembers
                your preferences so it doesn&apos;t suggest burpees if you&apos;ve told it you hate
                burpees. (It might still suggest them occasionally. It believes in you.)
              </p>

              <h3 className="text-base font-semibold text-gray-800 mt-4 mb-2">e) Usage Data</h3>
              <ul className="space-y-1.5">
                <li className="flex items-start gap-2">
                  <span className="text-gray-400 mt-1 flex-shrink-0">&#x2022;</span>
                  <span>Basic analytics (pages visited, features used)</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-gray-400 mt-1 flex-shrink-0">&#x2022;</span>
                  <span>Error logs (when things break, we need to know)</span>
                </li>
              </ul>
            </section>

            {/* 3 */}
            <section>
              <h2 className="text-xl font-bold text-gray-900 mb-3">3. How We Use Your Data</h2>
              <ul className="space-y-1.5">
                <li className="flex items-start gap-2">
                  <span className="text-green-500 mt-1 flex-shrink-0">&#x2022;</span>
                  <span>To provide and improve the fitness coaching service</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-green-500 mt-1 flex-shrink-0">&#x2022;</span>
                  <span>To generate personalized workout and nutrition plans</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-green-500 mt-1 flex-shrink-0">&#x2022;</span>
                  <span>To sync with your connected wearable devices</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-green-500 mt-1 flex-shrink-0">&#x2022;</span>
                  <span>To remember your preferences and progress</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-green-500 mt-1 flex-shrink-0">&#x2022;</span>
                  <span>To fix bugs (your error logs help us not break things)</span>
                </li>
              </ul>

              <p className="mt-4 font-semibold text-gray-800">We do NOT use your data to:</p>
              <ul className="mt-2 space-y-1.5">
                <li className="flex items-start gap-2">
                  <span className="text-red-500 mt-1 flex-shrink-0">&#x2022;</span>
                  <span>Train AI models (your data stays in your coaching context only)</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-red-500 mt-1 flex-shrink-0">&#x2022;</span>
                  <span>Sell to advertisers (we have no advertisers)</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-red-500 mt-1 flex-shrink-0">&#x2022;</span>
                  <span>Build user profiles for marketing (we have no marketing budget)</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-red-500 mt-1 flex-shrink-0">&#x2022;</span>
                  <span>Do anything creepy</span>
                </li>
              </ul>
            </section>

            {/* 4 */}
            <section>
              <h2 className="text-xl font-bold text-gray-900 mb-3">4. Where Your Data Lives</h2>
              <ul className="space-y-1.5">
                <li className="flex items-start gap-2">
                  <span className="text-gray-400 mt-1 flex-shrink-0">&#x2022;</span>
                  <span><strong>Authentication:</strong> Firebase Authentication (Google Cloud)</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-gray-400 mt-1 flex-shrink-0">&#x2022;</span>
                  <span><strong>Database:</strong> PostgreSQL on Google Cloud SQL (encrypted at rest)</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-gray-400 mt-1 flex-shrink-0">&#x2022;</span>
                  <span><strong>Services:</strong> Google Cloud Run (us-central1 region)</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-gray-400 mt-1 flex-shrink-0">&#x2022;</span>
                  <span><strong>OAuth tokens:</strong> Encrypted with Fernet before storage</span>
                </li>
              </ul>
              <p className="mt-3 text-sm text-gray-500 italic">
                Your data stays in Google&apos;s us-central1 data center, which is in Iowa.
                Your fitness data is in Iowa. Make of that what you will.
              </p>
            </section>

            {/* 5 */}
            <section>
              <h2 className="text-xl font-bold text-gray-900 mb-3">5. Who Can See Your Data</h2>
              <ul className="space-y-1.5">
                <li className="flex items-start gap-2">
                  <span className="text-gray-400 mt-1 flex-shrink-0">&#x2022;</span>
                  <span>You (obviously)</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-gray-400 mt-1 flex-shrink-0">&#x2022;</span>
                  <span>The AI coach (it needs your data to coach you)</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-gray-400 mt-1 flex-shrink-0">&#x2022;</span>
                  <span>System administrators (only for maintenance and support)</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-gray-400 mt-1 flex-shrink-0">&#x2022;</span>
                  <span>Nobody else. Seriously.</span>
                </li>
              </ul>
              <p className="mt-3">
                We don&apos;t share data with third parties, partners, or anyone who asks nicely.
              </p>
            </section>

            {/* 6 */}
            <section>
              <h2 className="text-xl font-bold text-gray-900 mb-3">6. Data Retention</h2>
              <ul className="space-y-1.5">
                <li className="flex items-start gap-2">
                  <span className="text-gray-400 mt-1 flex-shrink-0">&#x2022;</span>
                  <span><strong>Active accounts:</strong> Data retained as long as your account exists</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-gray-400 mt-1 flex-shrink-0">&#x2022;</span>
                  <span><strong>Deleted accounts:</strong> Data removed within 30 days</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-gray-400 mt-1 flex-shrink-0">&#x2022;</span>
                  <span><strong>Chat history:</strong> Retained for coaching continuity, deletable on request</span>
                </li>
              </ul>
              <p className="mt-3">
                Want your data gone? Ask us. We&apos;ll delete it. No 47-step process, no &ldquo;are
                you sure?&rdquo; dialogs. Just gone.
              </p>
            </section>

            {/* 7 */}
            <section>
              <h2 className="text-xl font-bold text-gray-900 mb-3">7. Cookies</h2>
              <p>We use minimal cookies for:</p>
              <ul className="mt-3 space-y-1.5">
                <li className="flex items-start gap-2">
                  <span className="text-gray-400 mt-1 flex-shrink-0">&#x2022;</span>
                  <span>Authentication (keeping you logged in)</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-gray-400 mt-1 flex-shrink-0">&#x2022;</span>
                  <span>Basic analytics (understanding which features people actually use)</span>
                </li>
              </ul>
              <p className="mt-3">
                We don&apos;t use tracking cookies, advertising cookies, or any of those cookie
                consent nightmares that follow you around the internet. Declining our cookie banner
                won&apos;t make us passive-aggressive, but our analytics will be sad.
              </p>
            </section>

            {/* 8 */}
            <section>
              <h2 className="text-xl font-bold text-gray-900 mb-3">8. Your Rights</h2>
              <p>You can:</p>
              <ul className="mt-3 space-y-1.5">
                <li className="flex items-start gap-2">
                  <span className="text-green-500 mt-1 flex-shrink-0">&#x2022;</span>
                  <span><strong>Access</strong> all your data (it&apos;s in your dashboard)</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-green-500 mt-1 flex-shrink-0">&#x2022;</span>
                  <span><strong>Export</strong> your data (ask us, we&apos;ll package it up)</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-green-500 mt-1 flex-shrink-0">&#x2022;</span>
                  <span><strong>Delete</strong> your data (ask us, we&apos;ll nuke it)</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-green-500 mt-1 flex-shrink-0">&#x2022;</span>
                  <span><strong>Correct</strong> inaccurate data (your profile is editable)</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-green-500 mt-1 flex-shrink-0">&#x2022;</span>
                  <span><strong>Withdraw consent</strong> for wearable sync (disconnect anytime)</span>
                </li>
              </ul>
              <p className="mt-3">
                We respect these rights because we&apos;re decent humans, not because a regulation
                forced us to. (Though those regulations are also good.)
              </p>
            </section>

            {/* 9 */}
            <section>
              <h2 className="text-xl font-bold text-gray-900 mb-3">9. Security</h2>
              <ul className="space-y-1.5">
                <li className="flex items-start gap-2">
                  <span className="text-gray-400 mt-1 flex-shrink-0">&#x2022;</span>
                  <span>All data encrypted at rest and in transit (TLS everywhere)</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-gray-400 mt-1 flex-shrink-0">&#x2022;</span>
                  <span>OAuth tokens encrypted with Fernet symmetric encryption</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-gray-400 mt-1 flex-shrink-0">&#x2022;</span>
                  <span>Firebase Authentication for secure login</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-gray-400 mt-1 flex-shrink-0">&#x2022;</span>
                  <span>Cloud SQL with enforced SSL connections</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-gray-400 mt-1 flex-shrink-0">&#x2022;</span>
                  <span>We don&apos;t store passwords (Firebase handles that)</span>
                </li>
              </ul>
              <p className="mt-3">
                Is any system 100% secure? No. Are we doing our best? Yes. Are we more
                secure than that notes app where you keep your passwords? Almost certainly.
              </p>
            </section>

            {/* 10 */}
            <section>
              <h2 className="text-xl font-bold text-gray-900 mb-3">10. Children</h2>
              <p>
                This service is not intended for users under 16. If you&apos;re under 16, please
                go outside and play. You don&apos;t need an AI fitness coach. You have natural
                energy that adults can only dream of.
              </p>
            </section>

            {/* 11 */}
            <section>
              <h2 className="text-xl font-bold text-gray-900 mb-3">11. Changes to This Policy</h2>
              <p>
                If we update this policy, we&apos;ll update the &ldquo;last updated&rdquo; date.
                For major changes, we&apos;ll notify you in-app. For minor wording changes,
                we&apos;ll trust that you weren&apos;t going to re-read it anyway.
              </p>
            </section>

            {/* 12 */}
            <section>
              <h2 className="text-xl font-bold text-gray-900 mb-3">12. Contact</h2>
              <p>
                Privacy questions? Reach out to us. We&apos;ll respond as quickly as our day jobs allow.
              </p>
            </section>
          </div>

          {/* Back to home */}
          <div className="mt-16 pt-8 border-t border-gray-200 text-center">
            <a
              href="/login"
              className="inline-flex items-center gap-2 text-sm font-medium text-blue-600 hover:text-blue-700 transition-colors"
            >
              &larr; Back to Home
            </a>
          </div>
        </div>
      </main>

      {/* Simple footer */}
      <footer className="py-8 bg-gray-900 text-center">
        <p className="text-sm text-gray-500">
          &copy; {new Date().getFullYear()} AI Fitness Coach. Made with caffeine and existential dread.
        </p>
      </footer>
    </div>
  );
}
