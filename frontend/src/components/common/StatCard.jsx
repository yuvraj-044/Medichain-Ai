import { clsx } from 'clsx'
import { ArrowUp, ArrowDown, Minus } from 'lucide-react'
import { Card } from './Card'

export function StatCard({
  title,
  value,
  change,
  changeLabel,
  trend,
  icon,
  iconColor = 'primary',
  variant = 'default',
  loading = false,
  className = '',
  children,
}) {
  const iconColors = {
    primary: 'bg-[#F0E5D8] text-[#542B35]',
    success: 'bg-[#F0E5D8] text-[#542B35]',
    warning: 'bg-[#FCF8EE] text-[#7F5B1B] border border-[#F0DCB1]',
    danger: 'bg-[#FBF2F2] text-[#A93838] border border-[#EAC2C2]',
    info: 'bg-[#F7E7DF] text-[#773E29]',
  }

  const trendColors = {
    up: 'text-[#542B35]',
    down: 'text-[#A93838]',
    neutral: 'text-[#766A68]',
  }

  const trendIcons = {
    up: <ArrowUp className="w-3.5 h-3.5" />,
    down: <ArrowDown className="w-3.5 h-3.5" />,
    neutral: <Minus className="w-3.5 h-3.5" />,
  }

  if (loading) {
    return (
      <Card variant={variant} className={className}>
        <div className="flex items-center justify-between">
          <div className="space-y-3 flex-1">
            <div className="h-4 w-3/4 animate-pulse bg-[#F0E5D8] rounded-xl" />
            <div className="h-8 w-1/2 animate-pulse bg-[#F0E5D8] rounded-xl" />
          </div>
          <div className="w-12 h-12 animate-pulse bg-[#F0E5D8] rounded-xl" />
        </div>
      </Card>
    )
  }

  return (
    <Card variant={variant} className={className}>
      <div className="flex items-center justify-between gap-3">
        <div className="min-w-0">
          <p className="text-xs font-semibold uppercase tracking-wider text-[#766A68] truncate">
            {title}
          </p>
          <p className="mt-1.5 font-display text-2xl font-bold text-[#221A1D] tabular-nums truncate">
            {value}
          </p>
          {(change !== undefined || changeLabel) && (
            <div className="mt-2 flex items-center gap-1.5">
              {change !== undefined && (
                <span
                  className={clsx(
                    'text-xs font-semibold flex items-center gap-0.5 tabular-nums',
                    trendColors[trend || 'neutral']
                  )}
                >
                  {trend && trendIcons[trend]}
                  {change >= 0 ? '+' : ''}
                  {change}%
                </span>
              )}
              {changeLabel && <span className="text-xs text-[#766A68]">{changeLabel}</span>}
            </div>
          )}
        </div>
        {icon && (
          <div
            className={clsx(
              'w-12 h-12 rounded-xl flex items-center justify-center flex-shrink-0',
              iconColors[iconColor] || iconColors.primary
            )}
          >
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
        'grid gap-5',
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
