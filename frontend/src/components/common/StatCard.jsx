import { clsx } from 'clsx'
import { Card } from './Card'
import { Badge } from './Badge'

export function StatCard({
  title,
  value,
  change,
  changeLabel,
  trend, // 'up' | 'down' | 'neutral'
  icon,
  iconColor = 'primary',
  variant = 'default',
  loading = false,
  className = '',
  children,
}) {
  const iconColors = {
    primary: 'bg-primary-100 text-primary-600 dark:bg-primary-900/30 dark:text-primary-400',
    success: 'bg-success-100 text-success-600 dark:bg-success-900/30 dark:text-success-400',
    warning: 'bg-warning-100 text-warning-600 dark:bg-warning-900/30 dark:text-warning-400',
    danger: 'bg-danger-100 text-danger-600 dark:bg-danger-900/30 dark:text-danger-400',
    info: 'bg-info-100 text-info-600 dark:bg-info-900/30 dark:text-info-400',
  }

  const trendColors = {
    up: 'text-success-600 dark:text-success-400',
    down: 'text-danger-600 dark:text-danger-400',
    neutral: 'text-neutral-500 dark:text-neutral-400',
  }

  const trendIcons = {
    up: (
      <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 10l7-7m0 0l7 7m-7-7v18" />
      </svg>
    ),
    down: (
      <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 14l-7 7m0 0l-7-7m7 7V3" />
      </svg>
    ),
    neutral: (
      <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 12h14" />
      </svg>
    ),
  }

  if (loading) {
    return (
      <Card variant={variant} className={className}>
        <div className="flex items-center justify-between">
          <div className="space-y-3">
            <div className="h-4 w-3/4 animate-pulse bg-neutral-200 dark:bg-neutral-700 rounded" />
            <div className="h-8 w-1/2 animate-pulse bg-neutral-200 dark:bg-neutral-700 rounded" />
          </div>
          <div className="w-12 h-12 animate-pulse bg-neutral-200 dark:bg-neutral-700 rounded-lg" />
        </div>
      </Card>
    )
  }

  return (
    <Card variant={variant} className={className}>
      <div className="flex items-center justify-between">
        <div className="min-w-0">
          <p className="text-sm font-medium text-neutral-500 dark:text-neutral-400 truncate">{title}</p>
          <p className="mt-1 text-2xl font-bold text-neutral-900 dark:text-white truncate">{value}</p>
          {(change !== undefined || changeLabel) && (
            <div className="mt-2 flex items-center gap-1">
              {change !== undefined && (
                <span className={clsx('text-sm font-medium flex items-center gap-0.5', trendColors[trend || 'neutral'])}>
                  {trend && trendIcons[trend]}
                  {change >= 0 ? '+' : ''}{change}%
                </span>
              )}
              {changeLabel && (
                <span className="text-sm text-neutral-500 dark:text-neutral-400">{changeLabel}</span>
              )}
            </div>
          )}
        </div>
        {icon && (
          <div className={clsx('w-12 h-12 rounded-lg flex items-center justify-center flex-shrink-0 ml-4', iconColors[iconColor])}>
            {icon}
          </div>
        )}
      </div>
      {children && <div className="mt-4">{children}</div>}
    </Card>
  )
}

export function StatGrid({ children, className = '', columns = 4 }) {
  return (
    <div
      className={clsx(
        'grid gap-4',
        {
          1: 'grid-cols-1',
          2: 'grid-cols-1 sm:grid-cols-2',
          3: 'grid-cols-1 sm:grid-cols-2 lg:grid-cols-3',
          4: 'grid-cols-1 sm:grid-cols-2 lg:grid-cols-4',
          5: 'grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5',
          6: 'grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 2xl:grid-cols-6',
        }[columns] || 'grid-cols-1 sm:grid-cols-2 lg:grid-cols-4',
        className
      )}
    >
      {children}
    </div>
  )
}