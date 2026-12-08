import { clsx } from 'clsx'

export function Skeleton({
  className = '',
  variant = 'text', // 'text' | 'circular' | 'rectangular' | 'card' | 'table-row' | 'stat'
  width = '100%',
  height,
  count = 1,
  ...props
}) {
  const baseStyles = 'animate-pulse bg-neutral-200 dark:bg-neutral-700 rounded'

  const variants = {
    text: 'h-4',
    circular: 'rounded-full',
    rectangular: 'rounded-lg',
    card: 'rounded-xl',
    'table-row': 'h-12',
    stat: 'h-8',
  }

  const items = Array.from({ length: count }, (_, i) => (
    <div
      key={i}
      className={clsx(baseStyles, variants[variant], className)}
      style={{ width, height }}
      {...props}
    />
  ))

  return <div className="space-y-2">{items}</div>
}

export function CardSkeleton({ className = '', lines = 3, showImage = false, showAction = false }) {
  return (
    <div className={clsx('bg-white dark:bg-neutral-900 border border-neutral-200 dark:border-neutral-700 rounded-xl p-5 space-y-4', className)}>
      {showImage && (
        <div className="animate-pulse bg-neutral-200 dark:bg-neutral-700 rounded-lg h-32 w-full" />
      )}
      <div className="space-y-3">
        <div className="h-6 w-3/4 animate-pulse bg-neutral-200 dark:bg-neutral-700 rounded" />
        {Array.from({ length: lines }, (_, i) => (
          <div key={i} className="h-4 w-full animate-pulse bg-neutral-200 dark:bg-neutral-700 rounded" />
        ))}
      </div>
      {showAction && (
        <div className="flex justify-end pt-2">
          <div className="h-10 w-24 animate-pulse bg-neutral-200 dark:bg-neutral-700 rounded-lg" />
        </div>
      )}
    </div>
  )
}

export function TableSkeleton({ columns = 5, rows = 5, className = '' }) {
  return (
    <div className={clsx('rounded-xl border border-neutral-200 dark:border-neutral-700 overflow-hidden', className)}>
      <div className="bg-neutral-50 dark:bg-neutral-800/50 px-4 py-3 border-b border-neutral-200 dark:border-neutral-700">
        <div className="flex gap-4">
          {Array.from({ length: columns }, (_, i) => (
            <div key={i} className="h-4 w-20 animate-pulse bg-neutral-200 dark:bg-neutral-700 rounded" />
          ))}
        </div>
      </div>
      <div className="divide-y divide-neutral-200 dark:divide-neutral-700">
        {Array.from({ length: rows }, (_, i) => (
          <div key={i} className="px-4 py-3 flex gap-4">
            {Array.from({ length: columns }, (_, j) => (
              <div key={j} className="h-4 flex-1 animate-pulse bg-neutral-200 dark:bg-neutral-700 rounded" />
            ))}
          </div>
        ))}
      </div>
    </div>
  )
}

export function StatCardSkeleton({ className = '' }) {
  return (
    <div className={clsx('bg-white dark:bg-neutral-900 border border-neutral-200 dark:border-neutral-700 rounded-xl p-5 space-y-3', className)}>
      <div className="flex items-center justify-between">
        <div className="space-y-2">
          <div className="h-4 w-3/4 animate-pulse bg-neutral-200 dark:bg-neutral-700 rounded" />
          <div className="h-8 w-1/2 animate-pulse bg-neutral-200 dark:bg-neutral-700 rounded" />
        </div>
        <div className="w-12 h-12 animate-pulse bg-neutral-200 dark:bg-neutral-700 rounded-lg" />
      </div>
      <div className="h-4 w-1/4 animate-pulse bg-neutral-200 dark:bg-neutral-700 rounded" />
    </div>
  )
}

export function ListSkeleton({ items = 5, className = '', showAvatar = false, lines = 2 }) {
  return (
    <div className={clsx('space-y-3', className)}>
      {Array.from({ length: items }, (_, i) => (
        <div key={i} className="flex gap-4 items-start">
          {showAvatar && (
            <div className="w-10 h-10 rounded-full animate-pulse bg-neutral-200 dark:bg-neutral-700 flex-shrink-0" />
          )}
          <div className="flex-1 space-y-2 min-w-0">
            <div className="h-4 w-1/3 animate-pulse bg-neutral-200 dark:bg-neutral-700 rounded" />
            {Array.from({ length: lines }, (_, j) => (
              <div key={j} className="h-3 w-full animate-pulse bg-neutral-200 dark:bg-neutral-700 rounded" />
            ))}
          </div>
        </div>
      ))}
    </div>
  )
}

export function ChartSkeleton({ className = '', height = 300 }) {
  return (
    <div className={clsx('bg-white dark:bg-neutral-900 border border-neutral-200 dark:border-neutral-700 rounded-xl p-5', className)}>
      <div className="space-y-3 mb-4">
        <div className="h-6 w-1/4 animate-pulse bg-neutral-200 dark:bg-neutral-700 rounded" />
        <div className="h-4 w-1/3 animate-pulse bg-neutral-200 dark:bg-neutral-700 rounded" />
      </div>
      <div className="animate-pulse bg-neutral-200 dark:bg-neutral-700 rounded-lg" style={{ height }} />
    </div>
  )
}

export function PageSkeleton({ className = '' }) {
  return (
    <div className={clsx('space-y-6', className)}>
      <div className="flex items-center justify-between">
        <div className="space-y-2">
          <div className="h-8 w-48 animate-pulse bg-neutral-200 dark:bg-neutral-700 rounded" />
          <div className="h-4 w-64 animate-pulse bg-neutral-200 dark:bg-neutral-700 rounded" />
        </div>
        <div className="h-10 w-32 animate-pulse bg-neutral-200 dark:bg-neutral-700 rounded-lg" />
      </div>
      <StatGrid columns={4}>
        <StatCardSkeleton />
        <StatCardSkeleton />
        <StatCardSkeleton />
        <StatCardSkeleton />
      </StatGrid>
      <CardSkeleton lines={4} />
    </div>
  )
}