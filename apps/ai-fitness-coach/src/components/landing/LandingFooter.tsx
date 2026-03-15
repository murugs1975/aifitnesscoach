const linkCategories = [
  {
    title: 'Product',
    links: [
      { text: 'Features', href: '#features' },
      { text: 'Pricing', href: '#pricing' },
      { text: 'Integrations', href: '#' },
      { text: 'Changelog', href: '#' },
    ],
  },
  {
    title: 'Company',
    links: [
      { text: 'About', href: '#' },
      { text: 'Blog', href: '#' },
      { text: 'Careers', href: '#' },
      { text: 'Press', href: '#' },
    ],
  },
  {
    title: 'Support',
    links: [
      { text: 'FAQ', href: '#faq' },
      { text: 'Contact', href: '#' },
      { text: 'Help Center', href: '#' },
    ],
  },
  {
    title: 'Legal',
    links: [
      { text: 'Privacy Policy', href: '#privacy' },
      { text: 'Terms of Service', href: '#terms' },
      { text: 'Cookie Policy', href: '#' },
    ],
  },
];

export default function LandingFooter() {
  return (
    <footer className="py-12 bg-gray-900 text-gray-400" role="contentinfo">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="grid grid-cols-2 md:grid-cols-5 gap-8">
          {/* Brand column */}
          <div className="col-span-2 md:col-span-1">
            <div className="flex items-center gap-2">
              <div className="w-7 h-7 bg-gradient-to-br from-blue-500 to-purple-600 rounded-lg flex items-center justify-center">
                <span className="text-white font-bold text-xs">AF</span>
              </div>
              <span className="text-sm font-bold text-white">AI Fitness Coach</span>
            </div>
            <p className="mt-3 text-sm text-gray-500 leading-relaxed">
              AI-powered fitness coaching that meets you where you are. Even if where you are is the couch.
            </p>
          </div>

          {linkCategories.map((category) => (
            <div key={category.title}>
              <h4 className="font-semibold text-white text-sm mb-4">{category.title}</h4>
              <ul className="space-y-2" aria-label={`${category.title} links`}>
                {category.links.map((link) => (
                  <li key={link.text}>
                    <a
                      href={link.href}
                      className="text-sm hover:text-white transition-colors"
                      {...('newTab' in link && link.newTab ? { target: '_blank', rel: 'noopener noreferrer' } : {})}
                    >
                      {link.text}
                    </a>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>

        <div className="mt-12 pt-8 border-t border-gray-800 flex flex-col sm:flex-row items-center justify-between gap-4">
          <p className="text-sm">&copy; {new Date().getFullYear()} AI Fitness Coach. All rights reserved.</p>
          <p className="text-sm italic text-gray-500">Made with caffeine and existential dread</p>
        </div>
      </div>
    </footer>
  );
}
