import clsx from 'clsx';

/** Animated skeleton placeholder that mimics a StatsCard. */
export function SkeletonCard({ className }: { className?: string }) {
  return (
    <div className={clsx('bg-white rounded-xl border border-gray-200 p-4 animate-pulse', className)}>
      <div className="flex items-center gap-3 mb-3">
        <div className="w-9 h-9 rounded-lg bg-gray-200" />
        <div className="h-3.5 w-20 rounded bg-gray-200" />
      </div>
      <div className="h-7 w-16 rounded bg-gray-200 mb-1.5" />
      <div className="h-3 w-24 rounded bg-gray-100" />
    </div>
  );
}
