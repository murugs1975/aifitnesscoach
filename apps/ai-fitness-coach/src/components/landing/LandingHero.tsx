import { useState, useEffect } from 'react';

export default function LandingHero() {
  const [spots, setSpots] = useState(3);

  // Fake urgency: occasionally flicker between 3 and 2
  useEffect(() => {
    const interval = setInterval(() => {
      setSpots(2);
      const timer = setTimeout(() => setSpots(3), 3000 + Math.random() * 4000);
      return () => clearTimeout(timer);
    }, 10000 + Math.random() * 15000);
    return () => clearInterval(interval);
  }, []);

  return (
    <div className="max-w-xl">
      <h1 className="text-4xl sm:text-5xl font-extrabold text-white leading-tight tracking-tight">
        Your AI coach that{' '}
        <span className="bg-gradient-to-r from-blue-400 to-purple-400 bg-clip-text text-transparent">
          won&apos;t judge you
        </span>{' '}
        for skipping leg day
      </h1>
      <p className="mt-6 text-lg text-gray-300 leading-relaxed">
        Personalized workouts, nutrition plans, and a voice coach that&apos;s somehow both
        supportive and realistic about your relationship with carbs.
      </p>
      <div className="mt-8 flex flex-col sm:flex-row items-start gap-4">
        <a
          href="#hero"
          className="w-full sm:w-auto px-8 py-4 text-lg font-semibold text-white bg-gradient-to-r from-blue-500 to-purple-600 rounded-xl hover:from-blue-600 hover:to-purple-700 transition-all shadow-lg shadow-blue-500/25 text-center"
        >
          Start Free
        </a>
        <a
          href="#features"
          className="w-full sm:w-auto px-8 py-4 text-lg font-semibold text-gray-200 bg-white/10 rounded-xl border border-white/20 hover:bg-white/15 hover:border-white/30 transition-all text-center backdrop-blur-sm"
        >
          See How It Works
        </a>
      </div>
      <div className="mt-8">
        <div className="inline-flex items-center gap-2 bg-red-500/10 border border-red-500/20 text-red-300 px-4 py-2 rounded-full text-sm font-semibold animate-pulse">
          <span className="w-2 h-2 bg-red-400 rounded-full" />
          Only {spots} spots left in the free beta
        </div>
      </div>
      <div className="mt-6 flex items-center gap-6 text-sm text-gray-400">
        <div className="flex items-center gap-1">
          <span className="text-yellow-400" aria-hidden="true">&#9733;&#9733;&#9733;&#9733;&#9733;</span>
          <span>4.8/5 Rating</span>
        </div>
        <div>12,847 users</div>
      </div>
    </div>
  );
}
