interface PricingTier {
  name: string;
  tagline: string;
  originalPrice: string | null;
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
    originalPrice: null,
    price: '$0',
    period: '/ forever',
    periodNote: 'Always was free. Always will be.',
    features: [
      '3 AI workouts per week',
      'Basic nutrition guidance',
      'Community access',
      'Progress tracking',
    ],
    ctaText: 'Apply for Access',
    isPopular: false,
    fineprint: 'No gotcha screens. No credit card. No catch. Well, one catch \u2014 see below.',
  },
  {
    name: 'Premium',
    tagline: "For people who own at least one piece of gym equipment that isn't a clothes hanger",
    originalPrice: '$9',
    price: '$0',
    period: '/ forever',
    periodNote: "Was $9/mo. But we're not a business, so...",
    features: [
      'Unlimited AI workouts',
      'Full nutrition plans & recipes',
      'Voice Chat Coach',
      'Wearable integrations',
      'Custom program builder',
    ],
    ctaText: 'Apply for Access',
    isPopular: true,
    fineprint: '*Still no motivation included. That\u2019s on you.',
  },
  {
    name: 'Pro',
    tagline: 'For people who actually meal prep on Sundays',
    originalPrice: '$19',
    price: '$0',
    period: '/ forever',
    periodNote: "Was $19/mo. We never even built a payment system.",
    features: [
      'Everything in Premium',
      'Priority AI responses',
      'Advanced analytics dashboard',
      '1-on-1 plan reviews',
      'Early access to new features',
      'Custom meal plan generation',
    ],
    ctaText: 'Apply for Access',
    isPopular: false,
    fineprint: "All features. Zero dollars. We genuinely believe in you this time.",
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
        {tier.originalPrice && (
          <span className="text-2xl font-bold text-gray-300 line-through mr-3">{tier.originalPrice}</span>
        )}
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
            We had prices here once. Then we remembered we&apos;re not a company.
          </p>
        </div>
        <div className="mt-16 grid grid-cols-1 md:grid-cols-3 gap-8 max-w-5xl mx-auto">
          {pricingTiers.map((tier) => (
            <PricingCard key={tier.name} tier={tier} />
          ))}
        </div>

        {/* The fine print — approval process callout */}
        <div className="mt-16 max-w-3xl mx-auto">
          <div className="relative p-8 sm:p-10 rounded-2xl bg-gradient-to-br from-gray-50 to-blue-50 border border-blue-100">
            <h3 className="text-xl font-bold text-gray-900 text-center">
              Okay, the one catch.
            </h3>
            <p className="mt-4 text-gray-600 leading-relaxed text-center">
              This is not a commercial product &mdash; it&apos;s a passion project built by engineers who&apos;d
              rather write code than pitch investors. We run this on real cloud infrastructure that costs
              real money (our money), and with our limited resources, we want to make sure every spot goes
              to someone who&apos;s firmly committed to their fitness.
            </p>
            <div className="mt-6 flex flex-col sm:flex-row items-center justify-center gap-3 text-sm font-medium text-gray-700">
              <span className="px-4 py-2 bg-white rounded-full border border-gray-200 shadow-sm">Register</span>
              <span className="text-gray-400">&rarr;</span>
              <span className="px-4 py-2 bg-white rounded-full border border-gray-200 shadow-sm">We review</span>
              <span className="text-gray-400">&rarr;</span>
              <span className="px-4 py-2 bg-white rounded-full border border-blue-200 shadow-sm text-blue-700">Welcome aboard</span>
            </div>
            <p className="mt-6 text-sm text-gray-500 text-center leading-relaxed">
              If you seem like someone who&apos;ll actually use this and not just sign up and forget about it
              in 3 days &mdash; you&apos;re in. Our cloud bill is our problem, not yours.
              But if you&apos;re not going to actually work out&hellip; let someone else have the spot.
            </p>
          </div>
        </div>
      </div>
    </section>
  );
}
