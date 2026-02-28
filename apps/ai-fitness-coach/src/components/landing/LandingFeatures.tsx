interface FeatureCardProps {
  icon: string;
  title: string;
  description: string;
  accentColor: string;
}

const features: FeatureCardProps[] = [
  {
    icon: '\u{1F34E}',
    title: 'Smart Nutrition Plans',
    description:
      'Because tracking macros in a spreadsheet is the real punishment. We do the math so you can focus on the meal prep procrastination.',
    accentColor: 'from-green-400 to-emerald-500',
  },
  {
    icon: '\u{26A1}',
    title: 'AI Workout Generator',
    description:
      "It knows you'll skip Mondays. It plans around it. Dynamic programs that adapt to your schedule, energy, and creative excuses.",
    accentColor: 'from-blue-400 to-cyan-500',
  },
  {
    icon: '\u{1F3A4}',
    title: 'Voice Chat Coach',
    description:
      "Like having a personal trainer, minus the judgment about your last cheat meal. Ask anything, anytime. It's heard worse.",
    accentColor: 'from-purple-400 to-pink-500',
  },
  {
    icon: '\u{23F1}',
    title: 'Health Data Integration',
    description:
      'Syncs with your wearable so we both know you only hit 2,000 steps today. No judgment. Okay, a little judgment.',
    accentColor: 'from-orange-400 to-red-500',
  },
];

function FeatureCard({ icon, title, description, accentColor }: FeatureCardProps) {
  return (
    <div className="group relative p-7 rounded-2xl bg-white border border-gray-100 hover:border-gray-200 hover:shadow-lg transition-all duration-300">
      <div className="absolute top-0 left-0 right-0 h-1 rounded-t-2xl bg-gradient-to-r opacity-0 group-hover:opacity-100 transition-opacity" style={{}} />
      <div
        className={`w-13 h-13 rounded-xl bg-gradient-to-br ${accentColor} flex items-center justify-center text-2xl shadow-sm`}
        style={{ width: 52, height: 52 }}
        aria-hidden="true"
      >
        {icon}
      </div>
      <h3 className="mt-5 text-lg font-bold text-gray-900">{title}</h3>
      <p className="mt-2 text-gray-500 leading-relaxed">{description}</p>
    </div>
  );
}

export default function LandingFeatures() {
  return (
    <section id="features" className="py-20 lg:py-28 bg-gray-50" aria-labelledby="features-heading">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="text-center max-w-3xl mx-auto">
          <p className="text-sm font-bold tracking-widest text-blue-600 uppercase mb-3">Features</p>
          <h2 id="features-heading" className="text-3xl sm:text-4xl font-extrabold text-gray-900">
            Everything you need to{' '}
            <span className="bg-gradient-to-r from-blue-600 to-purple-600 bg-clip-text text-transparent">almost</span>{' '}
            enjoy working out
          </h2>
          <p className="mt-4 text-lg text-gray-500">
            Powered by AI that&apos;s been trained on fitness data, not guilt trips.
          </p>
        </div>
        <div className="mt-16 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          {features.map((feature) => (
            <FeatureCard key={feature.title} {...feature} />
          ))}
        </div>
      </div>
    </section>
  );
}
