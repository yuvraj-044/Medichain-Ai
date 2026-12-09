import { clsx } from 'clsx'
import { StatGrid } from './StatCard'

export function Skeleton({
  className = '',
  variant = 'text',
  width = '100%',
  height,
  count = 1,
  ...props
}) {
  const baseStyles = 'animate-pulse bg-[#F0E5D8] rounded-xl'

  const variants = {
    text: 'h-4',
    circular: 'rounded-full',
    rectangular: 'rounded-xl',
    card: 'rounded-2xl',
    'table-row': 'h-12',
    stat: 'h-8',
  }

  const items = Array.from({ length: count }, (_, i) => (
    <div
      key={i}
      className={clsx(baseStyles, variants[variant] || variants.text, className)}
      style={{ width, height }}
      {...props}
    />
  ))

  return <div className="space-y-2">{items}</div>
}

export function CardSkeleton({ className = '', lines = 3, showImage = false, showAction = false }) {
  return (
    <div className={clsx('bg-white border border-[#E4D9CB] rounded-2xl p-6 space-y-4', className)}>
      {showImage && <div className="animate-pulse bg-[#F0E5D8] rounded-xl h-32 w-full" />}
      <div className="space-y-3">
        <div className="h-6 w-3/4 animate-pulse bg-[#F0E5D8] rounded-xl" />
        {Array.from({ length: lines }, (_, i) => (
          <div key={i} className="h-4 w-full animate-pulse bg-[#F0E5D8] rounded-xl" />
        ))}
      </div>
      {showAction && (
        <div className="flex justify-end pt-2">
          <div className="h-10 w-24 animate-pulse bg-[#F0E5D8] rounded-xl" />
        </div>
      )}
    </div>
  )
}

export function TableSkeleton({ columns = 5, rows = 5, className = '' }) {
  return (
    <div className={clsx('rounded-2xl border border-[#E4D9CB] bg-white overflow-hidden', className)}>
      <div className="bg-[#F0E5D8]/70 px-4 py-3 border-b border-[#E4D9CB]">
        <div className="flex gap-4">
          {Array.from({ length: columns }, (_, i) => (
            <div key={i} className="h-4 w-20 animate-pulse bg-[#E4D4C2] rounded-xl" />
          ))}
        </div>
      </div>
      <div className="divide-y divide-[#EFE7DC]">
        {Array.from({ length: rows }, (_, i) => (
          <div key={i} className="px-4 py-3.5 flex gap-4">
            {Array.from({ length: columns }, (_, j) => (
              <div key={j} className="h-4 flex-1 animate-pulse bg-[#F0E5D8] rounded-xl" />
            ))}
          </div>
        ))}
      </div>
    </div>
  )
}

export function StatCardSkeleton({ className = '' }) {
  return (
    <div className={clsx('bg-white border border-[#E4D9CB] rounded-2xl p-6 space-y-3', className)}>
      <div className="flex items-center justify-between">
        <div className="space-y-2 flex-1">
          <div className="h-4 w-3/4 animate-pulse bg-[#F0E5D8] rounded-xl" />
          <div className="h-8 w-1/2 animate-pulse bg-[#F0E5D8] rounded-xl" />
        </div>
        <div className="w-12 h-12 animate-pulse bg-[#F0E5D8] rounded-xl" />
      </div>
      <div className="h-4 w-1/4 animate-pulse bg-[#F0E5D8] rounded-xl" />
    </div>
  )
}

export function ListSkeleton({ items = 5, className = '', showAvatar = false, lines = 2 }) {
  return (
    <div className={clsx('space-y-3', className)}>
      {Array.from({ length: items }, (_, i) => (
        <div key={i} className="flex gap-4 items-start">
          {showAvatar && (
            <div className="w-10 h-10 rounded-full animate-pulse bg-[#F0E5D8] flex-shrink-0" />
          )}
          <div className="flex-1 space-y-2 min-w-0">
            <div className="h-4 w-1/3 animate-pulse bg-[#F0E5D8] rounded-xl" />
            {Array.from({ length: lines }, (_, j) => (
              <div key={j} className="h-3 w-full animate-pulse bg-[#F0E5D8] rounded-xl" />
            ))}
          </div>
        </div>
      ))}
    </div>
  )
}

export function ChartSkeleton({ className = '', height = 300 }) {
  return (
    <div className={clsx('bg-white border border-[#E4D9CB] rounded-2xl p-6', className)}>
      <div className="space-y-3 mb-4">
        <div className="h-6 w-1/4 animate-pulse bg-[#F0E5D8] rounded-xl" />
        <div className="h-4 w-1/3 animate-pulse bg-[#F0E5D8] rounded-xl" />
      </div>
      <div className="animate-pulse bg-[#F0E5D8] rounded-xl" style={{ height }} />
    </div>
  )
}

export function PageSkeleton({ className = '' }) {
  return (
    <div className={clsx('space-y-6', className)}>
      <div className="flex items-center justify-between">
        <div className="space-y-2">
          <div className="h-8 w-48 animate-pulse bg-[#F0E5D8] rounded-xl" />
          <div className="h-4 w-64 animate-pulse bg-[#F0E5D8] rounded-xl" />
        </div>
        <div className="h-10 w-32 animate-pulse bg-[#F0E5D8] rounded-xl" />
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
