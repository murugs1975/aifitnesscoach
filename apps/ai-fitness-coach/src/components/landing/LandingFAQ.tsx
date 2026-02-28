import { useState, useCallback } from 'react';

interface FAQItemData {
  id: number;
  question: string;
  answer: string;
}

const faqItems: FAQItemData[] = [
  {
    id: 1,
    question: 'Can I cancel anytime?',
    answer:
      'Yes. We\'ll miss you, but we\'re not going to pull that "are you SURE?" thing. One click, you\'re out, no guilt trip emails. (Okay, maybe one. It\'ll be tasteful.)',
  },
  {
    id: 2,
    question: 'Do I need equipment?',
    answer:
      'A floor and gravity. Everything else is optional. The AI generates bodyweight programs that work anywhere you have enough room to lie down and question your life choices.',
  },
  {
    id: 3,
    question: 'Is my data private?',
    answer:
      "Yes. We don't sell it, trade it, or use it to train other AI models. Your 2am snack habits are safe with us. Your data stays encrypted and under your control, always.",
  },
  {
    id: 4,
    question: 'Will this actually work?',
    answer:
      "That depends entirely on whether you do the workouts or just read them and feel productive. We provide the science-backed plans. You provide the showing up. It's a team effort, and honestly, you're the harder variable.",
  },
];

function AccordionItem({
  question,
  answer,
  isOpen,
  onToggle,
  id,
}: {
  question: string;
  answer: string;
  isOpen: boolean;
  onToggle: () => void;
  id: string;
}) {
  return (
    <div className="border-b border-gray-200 last:border-b-0">
      <button
        className="w-full py-5 px-6 text-left font-semibold text-gray-900 flex justify-between items-center hover:text-blue-600 transition-colors"
        onClick={onToggle}
        aria-expanded={isOpen}
        aria-controls={`faq-answer-${id}`}
      >
        <span>{question}</span>
        <span
          className={`ml-4 flex-shrink-0 w-7 h-7 rounded-full border border-gray-300 flex items-center justify-center text-gray-400 transition-all ${
            isOpen ? 'rotate-45 border-blue-500 text-blue-500' : ''
          }`}
          aria-hidden="true"
        >
          +
        </span>
      </button>
      <div
        id={`faq-answer-${id}`}
        role="region"
        className={`overflow-hidden transition-all duration-300 ${isOpen ? 'max-h-60 pb-5' : 'max-h-0'}`}
      >
        <div className="px-6 text-gray-500 leading-relaxed">{answer}</div>
      </div>
    </div>
  );
}

export default function LandingFAQ() {
  const [openId, setOpenId] = useState<number | null>(null);

  const handleToggle = useCallback((id: number) => {
    setOpenId((prev) => (prev === id ? null : id));
  }, []);

  return (
    <section id="faq" className="py-20 lg:py-28 bg-white" aria-labelledby="faq-heading">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="text-center max-w-3xl mx-auto">
          <p className="text-sm font-bold tracking-widest text-blue-600 uppercase mb-3">FAQ</p>
          <h2 id="faq-heading" className="text-3xl sm:text-4xl font-extrabold text-gray-900">
            Questions we{' '}
            <span className="bg-gradient-to-r from-blue-600 to-purple-600 bg-clip-text text-transparent">
              actually answer
            </span>
          </h2>
          <p className="mt-4 text-lg text-gray-500">
            No corporate non-answers. Just the truth, with a side of honesty.
          </p>
        </div>
        <div className="mt-16 max-w-3xl mx-auto">
          <div className="rounded-2xl bg-gray-50 border border-gray-100 overflow-hidden">
            {faqItems.map((item) => (
              <AccordionItem
                key={item.id}
                question={item.question}
                answer={item.answer}
                isOpen={openId === item.id}
                onToggle={() => handleToggle(item.id)}
                id={String(item.id)}
              />
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
