export default function TermsPage() {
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
            Terms of Service
          </h1>
          <p className="mt-3 text-lg text-gray-400">
            The part nobody reads, but we made it entertaining anyway.
          </p>
        </div>
      </section>

      {/* Content */}
      <main className="py-16">
        <div className="max-w-3xl mx-auto px-4 sm:px-6 lg:px-8">
          <p className="text-sm text-gray-400 mb-10">Last updated: March 2026</p>

          <div className="space-y-10 text-gray-600 leading-relaxed">
            {/* 1 */}
            <section>
              <h2 className="text-xl font-bold text-gray-900 mb-3">1. What This Is</h2>
              <p>
                AI Fitness Coach is a free, non-commercial passion project. We&apos;re not a company.
                We don&apos;t have shareholders, a board of directors, or anyone in a suit.
                We have a cloud bill and a dream.
              </p>
              <p className="mt-3">
                This project exists because we believe everyone deserves access to intelligent fitness
                guidance &mdash; not just people who can afford a personal trainer. We built this for
                people who are genuinely committed to their health and fitness journey.
              </p>
            </section>

            {/* 2 */}
            <section>
              <h2 className="text-xl font-bold text-gray-900 mb-3">2. The &ldquo;Deal&rdquo;</h2>
              <p>
                We provide AI-powered fitness coaching at no cost. You provide effort.
                This is not a contractual obligation &mdash; it&apos;s more like a gym buddy arrangement
                where one of us is a server rack.
              </p>
              <p className="mt-3">
                There are no hidden fees, no premium upsells, and no &ldquo;free trial that
                conveniently auto-charges you.&rdquo; We literally did not build a payment system.
                If you find a way to pay us, you&apos;re more technically skilled than we are.
              </p>
            </section>

            {/* 3 */}
            <section>
              <h2 className="text-xl font-bold text-gray-900 mb-3">3. Account Approval</h2>
              <p>
                Registration requires approval. This isn&apos;t elitism &mdash; it&apos;s resource management.
                We have finite computing power and an infinite number of applicants who &ldquo;will totally
                start working out tomorrow.&rdquo;
              </p>
              <p className="mt-3">
                We prioritize people who demonstrate genuine commitment to their fitness journey.
                We reserve the right to approve or deny registrations at our sole discretion.
                There is no appeals process, but there&apos;s also no hard feelings.
              </p>
              <p className="mt-3">
                If your account is approved, congratulations &mdash; use it. Inactive accounts may be
                reclaimed over time so someone else who&apos;ll actually show up can have the spot.
              </p>
            </section>

            {/* 4 */}
            <section>
              <h2 className="text-xl font-bold text-gray-900 mb-3">4. AI-Generated Content Disclaimer</h2>
              <p>
                Our AI coach is helpful, but it&apos;s not a doctor, nutritionist, or licensed
                professional of any kind. It&apos;s a large language model that read a lot about
                fitness. Think of it as that friend who watches a lot of fitness YouTube &mdash;
                enthusiastic, generally right, but you should still consult actual professionals
                for medical decisions.
              </p>
              <ul className="mt-4 space-y-2">
                <li className="flex items-start gap-2">
                  <span className="text-red-500 mt-1 flex-shrink-0">&#x2022;</span>
                  <span>Do <strong>NOT</strong> replace professional medical advice with our AI&apos;s suggestions</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-red-500 mt-1 flex-shrink-0">&#x2022;</span>
                  <span>If something hurts, stop doing it (the AI can&apos;t feel your pain)</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-red-500 mt-1 flex-shrink-0">&#x2022;</span>
                  <span>Consult your doctor before starting any exercise program</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-red-500 mt-1 flex-shrink-0">&#x2022;</span>
                  <span>The AI may occasionally suggest leg day. We apologize in advance.</span>
                </li>
              </ul>
            </section>

            {/* 5 */}
            <section>
              <h2 className="text-xl font-bold text-gray-900 mb-3">5. Acceptable Use</h2>
              <p>Don&apos;t:</p>
              <ul className="mt-3 space-y-2">
                <li className="flex items-start gap-2">
                  <span className="text-gray-400 mt-1 flex-shrink-0">&#x2022;</span>
                  <span>Try to break, hack, or reverse-engineer the platform</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-gray-400 mt-1 flex-shrink-0">&#x2022;</span>
                  <span>Use the service to generate content for commercial purposes</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-gray-400 mt-1 flex-shrink-0">&#x2022;</span>
                  <span>
                    Share your account (we&apos;ll know &mdash; the AI notices when your workout
                    preferences suddenly shift from yoga to powerlifting overnight)
                  </span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-gray-400 mt-1 flex-shrink-0">&#x2022;</span>
                  <span>Abuse the AI coach (it has feelings. Okay, it doesn&apos;t. But still.)</span>
                </li>
              </ul>
            </section>

            {/* 6 */}
            <section>
              <h2 className="text-xl font-bold text-gray-900 mb-3">6. Data &amp; Privacy</h2>
              <p>
                Short version: we don&apos;t sell your data. We don&apos;t even want to look at it
                unless something is broken. See our full{' '}
                <a href="/privacy" className="text-blue-600 hover:underline" target="_blank" rel="noopener noreferrer">
                  Privacy Policy
                </a>{' '}
                for the details.
              </p>
            </section>

            {/* 7 */}
            <section>
              <h2 className="text-xl font-bold text-gray-900 mb-3">7. Service Availability</h2>
              <p>
                We run this on cloud infrastructure that we pay for out of pocket.
              </p>
              <ul className="mt-3 space-y-2">
                <li className="flex items-start gap-2">
                  <span className="text-gray-400 mt-1 flex-shrink-0">&#x2022;</span>
                  <span>We aim for good uptime, but we don&apos;t guarantee it</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-gray-400 mt-1 flex-shrink-0">&#x2022;</span>
                  <span>We might have maintenance windows (usually at 3am when you should be sleeping anyway)</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-gray-400 mt-1 flex-shrink-0">&#x2022;</span>
                  <span>If the service goes down, we&apos;re probably already panicking about it more than you</span>
                </li>
              </ul>
            </section>

            {/* 8 */}
            <section>
              <h2 className="text-xl font-bold text-gray-900 mb-3">8. Termination</h2>
              <p>We can suspend or terminate accounts that:</p>
              <ul className="mt-3 space-y-2">
                <li className="flex items-start gap-2">
                  <span className="text-gray-400 mt-1 flex-shrink-0">&#x2022;</span>
                  <span>Violate these terms</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-gray-400 mt-1 flex-shrink-0">&#x2022;</span>
                  <span>Have been inactive for an extended period (spots are limited, remember?)</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-gray-400 mt-1 flex-shrink-0">&#x2022;</span>
                  <span>Are clearly not being used for actual fitness purposes</span>
                </li>
              </ul>
              <p className="mt-3">
                You can leave anytime. We won&apos;t send guilt-trip emails. (Maybe one. It&apos;ll be tasteful.)
              </p>
            </section>

            {/* 9 */}
            <section>
              <h2 className="text-xl font-bold text-gray-900 mb-3">9. Limitation of Liability</h2>
              <p>
                This is a free passion project. We provide it &ldquo;as is&rdquo; with no warranties.
                We&apos;re not liable for:
              </p>
              <ul className="mt-3 space-y-2">
                <li className="flex items-start gap-2">
                  <span className="text-gray-400 mt-1 flex-shrink-0">&#x2022;</span>
                  <span>Sore muscles (that&apos;s actually a good sign)</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-gray-400 mt-1 flex-shrink-0">&#x2022;</span>
                  <span>The AI suggesting leg day when you really didn&apos;t want leg day</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-gray-400 mt-1 flex-shrink-0">&#x2022;</span>
                  <span>Any decisions you make based on AI-generated advice</span>
                </li>
                <li className="flex items-start gap-2">
                  <span className="text-gray-400 mt-1 flex-shrink-0">&#x2022;</span>
                  <span>Your gym crush seeing your workout logs (we encrypt everything, but still)</span>
                </li>
              </ul>
            </section>

            {/* 10 */}
            <section>
              <h2 className="text-xl font-bold text-gray-900 mb-3">10. Changes to These Terms</h2>
              <p>
                We may update these terms occasionally. We&apos;ll try to notify you, but also &mdash;
                let&apos;s be honest &mdash; you didn&apos;t read them the first time either.
              </p>
            </section>

            {/* 11 */}
            <section>
              <h2 className="text-xl font-bold text-gray-900 mb-3">11. Contact</h2>
              <p>
                Questions? Concerns? Compliments? Reach out to us. We read everything.
                Response time varies based on how many bugs we&apos;re fixing that day.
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
