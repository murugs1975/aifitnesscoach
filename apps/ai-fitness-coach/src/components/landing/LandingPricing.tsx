interface PricingTier {
  name: string;
  tagline: string;
  price: string;
  period: string;
  periodNote: string;
  features: string[];
  ctaText: string;
  isPopular: boolean;
  fineprint: string;
}

const pricingTiers: PricingTier[] = [
  {
    name: 'Couch Potato',
    tagline: '(with love)',
    price: '$0',
    period: '/ forever',
    periodNote: 'No trial. No bait. Actually free.',
    features: [
      '3 AI workouts per week',
      'Basic nutrition guidance',
      'Community access',
      'Progress tracking',
    ],
    ctaText: 'Start Free',
    isPopular: false,
    fineprint: 'Free forever. We mean it. No "gotcha" upgrade screens.',
  },
  {
    name: 'Premium',
    tagline: "For people who own at least one piece of gym equipment that isn't a clothes hanger",
    price: '$9',
    period: '/ mo',
    periodNote: 'Cancel whenever. Seriously.',
    features: [
      'Unlimited AI workouts',
      'Full nutrition plans & recipes',
      'Voice Chat Coach',
      'Wearable integrations',
      'Custom program builder',
    ],
    ctaText: 'Get Premium',
    isPopular: true,
    fineprint: '*Motivation sold separately',
  },
  {
    name: 'Pro',
    tagline: 'For people who actually meal prep on Sundays',
    price: '$19',
    period: '/ mo',
    periodNote: 'For the truly committed.',
    features: [
      'Everything in Premium',
      'Priority AI responses',
      'Advanced analytics dashboard',
      '1-on-1 plan reviews',
      'Early access to new features',
      'Custom meal plan generation',
    ],
    ctaText: 'Go Pro',
    isPopular: false,
    fineprint: "We believe in you. That's not sarcasm this time.",
  },
];

function PricingCard({ tier }: { tier: PricingTier }) {
  return (
    <div
      className={`relative p-8 rounded-2xl transition-all duration-300 hover:-translate-y-1 ${
        tier.isPopular
          ? 'bg-gradient-to-b from-blue-50 to-white border-2 border-blue-500 shadow-xl shadow-blue-500/10'
          : 'bg-white border border-gray-200 hover:shadow-lg hover:border-gray-300'
      }`}
      role="article"
      aria-label={`${tier.name} pricing plan`}
    >
      {tier.isPopular && (
        <div className="absolute -top-3.5 left-1/2 -translate-x-1/2 px-4 py-1 bg-gradient-to-r from-blue-500 to-purple-600 text-white text-xs font-bold rounded-full uppercase tracking-wider">
          Most Popular
        </div>
      )}

      <h3 className="text-lg font-bold text-gray-900">{tier.name}</h3>
      <p className="mt-1 text-sm text-gray-400 min-h-[40px] leading-snug">{tier.tagline}</p>

      <div className="mt-5">
        <span className="text-4xl font-extrabold text-gray-900">{tier.price}</span>
        <span className="text-base text-gray-400 ml-1">{tier.period}</span>
      </div>
      <p className="text-sm text-gray-400 mt-1">{tier.periodNote}</p>

      <ul className="mt-6 space-y-3">
        {tier.features.map((feature) => (
          <li key={feature} className="flex items-start gap-2.5 text-sm text-gray-600">
            <svg className="w-5 h-5 text-green-500 flex-shrink-0 mt-0.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2.5} d="M5 13l4 4L19 7" />
            </svg>
            {feature}
          </li>
        ))}
      </ul>

      <a
        href="#hero"
        className={`mt-8 block w-full py-3.5 text-center font-semibold rounded-xl transition-all ${
          tier.isPopular
            ? 'text-white bg-gradient-to-r from-blue-500 to-purple-600 hover:from-blue-600 hover:to-purple-700 shadow-lg shadow-blue-500/20'
            : 'text-gray-700 border border-gray-300 hover:border-gray-400 hover:bg-gray-50'
        }`}
      >
        {tier.ctaText}
      </a>

      <p className="text-xs text-gray-400 italic text-center mt-4">{tier.fineprint}</p>
    </div>
  );
}

export default function LandingPricing() {
  return (
    <section id="pricing" className="py-20 lg:py-28 bg-white" aria-labelledby="pricing-heading">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="text-center max-w-3xl mx-auto">
          <p className="text-sm font-bold tracking-widest text-blue-600 uppercase mb-3">Pricing</p>
          <h2 id="pricing-heading" className="text-3xl sm:text-4xl font-extrabold text-gray-900">
            Plans for every{' '}
            <span className="bg-gradient-to-r from-blue-600 to-purple-600 bg-clip-text text-transparent">
              commitment level
            </span>
          </h2>
          <p className="mt-4 text-lg text-gray-500">
            From &ldquo;I&apos;ll start Monday&rdquo; to &ldquo;I already started Monday.&rdquo;
          </p>
        </div>
        <div className="mt-16 grid grid-cols-1 md:grid-cols-3 gap-8 max-w-5xl mx-auto">
          {pricingTiers.map((tier) => (
            <PricingCard key={tier.name} tier={tier} />
          ))}
        </div>
      </div>
    </section>
  );
}
