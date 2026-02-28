interface TestimonialCardProps {
  rating: number;
  text: string;
  highlight: string;
  disclaimer: string;
  author: string;
  role: string;
  initials: string;
  gradient: string;
}

const testimonials: TestimonialCardProps[] = [
  {
    rating: 5,
    text: 'I {highlight} in 4 months with AI Fitness Coach. The workout plans actually fit my schedule, and the nutrition tracking is genuinely painless.',
    highlight: 'lost 30 lbs',
    disclaimer: '*30 lbs is roughly the weight of a medium-sized dog. We measured.',
    author: 'Marcus R.',
    role: 'Software Engineer',
    initials: 'MR',
    gradient: 'from-indigo-500 to-purple-600',
  },
  {
    rating: 5,
    text: "The voice coach helped me {highlight}. That's a personal record by about 5 months and 3 weeks.",
    highlight: 'stay consistent for 6 months straight',
    disclaimer: "*Individual results vary. We can't make you do the workouts. That part's on you.",
    author: 'Jamie T.',
    role: 'Product Designer',
    initials: 'JT',
    gradient: 'from-pink-500 to-rose-500',
  },
  {
    rating: 4,
    text: "Finally, an app that doesn't shame me for missing a day. It just {highlight}. Like a good therapist, but for burpees.",
    highlight: 'adjusts the plan and moves on',
    disclaimer: "*4 stars because the AI once suggested a 5am workout. We're working on its sense of humor.",
    author: 'Kenji N.',
    role: 'Freelance Writer',
    initials: 'KN',
    gradient: 'from-blue-500 to-cyan-500',
  },
];

function TestimonialCard({ rating, text, highlight, disclaimer, author, role, initials, gradient }: TestimonialCardProps) {
  // Build text with highlighted portion
  const parts = text.split('{highlight}');

  return (
    <div className="p-7 rounded-2xl bg-white border border-gray-100 shadow-sm" role="article">
      <div className="flex items-center gap-0.5 text-yellow-400 mb-4" aria-label={`${rating} out of 5 stars`}>
        {Array.from({ length: 5 }).map((_, i) => (
          <span key={i} aria-hidden="true" className={i < rating ? '' : 'text-gray-200'}>
            &#9733;
          </span>
        ))}
      </div>
      <blockquote className="text-gray-700 leading-relaxed">
        &ldquo;{parts[0]}
        <span className="font-bold text-green-600">{highlight}</span>
        {parts[1]}&rdquo;
      </blockquote>
      <p className="text-xs text-gray-400 italic mt-3 leading-relaxed">{disclaimer}</p>
      <div className="mt-5 flex items-center gap-3">
        <div
          className={`w-10 h-10 rounded-full bg-gradient-to-br ${gradient} flex items-center justify-center text-white text-sm font-bold`}
          aria-hidden="true"
        >
          {initials}
        </div>
        <div>
          <p className="font-semibold text-gray-900 text-sm">{author}</p>
          <p className="text-xs text-gray-400">{role}</p>
        </div>
      </div>
    </div>
  );
}

export default function LandingTestimonials() {
  return (
    <section id="testimonials" className="py-20 lg:py-28 bg-gray-50" aria-labelledby="testimonials-heading">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="text-center max-w-3xl mx-auto">
          <p className="text-sm font-bold tracking-widest text-blue-600 uppercase mb-3">Testimonials</p>
          <h2 id="testimonials-heading" className="text-3xl sm:text-4xl font-extrabold text-gray-900">
            Real people,{' '}
            <span className="bg-gradient-to-r from-blue-600 to-purple-600 bg-clip-text text-transparent">
              real results
            </span>
          </h2>
          <p className="mt-4 text-lg text-gray-500">
            With real footnotes, because transparency is our cardio.
          </p>
        </div>
        <div className="mt-16 grid grid-cols-1 md:grid-cols-3 gap-8">
          {testimonials.map((testimonial) => (
            <TestimonialCard key={testimonial.author} {...testimonial} />
          ))}
        </div>
      </div>
    </section>
  );
}
