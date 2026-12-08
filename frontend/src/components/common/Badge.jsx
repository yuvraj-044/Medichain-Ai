import { clsx } from 'clsx'

const variants = {
  default: 'bg-neutral-100 text-neutral-700 dark:bg-neutral-700 dark:text-neutral-300',
  primary: 'bg-primary-100 text-primary-700 dark:bg-primary-900/30 dark:text-primary-400',
  success: 'bg-success-100 text-success-700 dark:bg-success-900/30 dark:text-success-400',
  warning: 'bg-warning-100 text-warning-700 dark:bg-warning-900/30 dark:text-warning-400',
  danger: 'bg-danger-100 text-danger-700 dark:bg-danger-900/30 dark:text-danger-400',
  info: 'bg-info-100 text-info-700 dark:bg-info-900/30 dark:text-info-400',
  low: 'bg-success-100 text-success-700 dark:bg-success-900/30 dark:text-success-400',
  medium: 'bg-warning-100 text-warning-700 dark:bg-warning-900/30 dark:text-warning-400',
  high: 'bg-danger-100 text-danger-700 dark:bg-danger-900/30 dark:text-danger-400',
  critical: 'bg-danger-100 text-danger-700 dark:bg-danger-900/30 dark:text-danger-400 animate-pulse',
  neutral: 'bg-neutral-100 text-neutral-700 dark:bg-neutral-700 dark:text-neutral-300',
}

const sizes = {
  sm: 'px-2 py-0.5 text-xs',
  md: 'px-2.5 py-1 text-xs',
  lg: 'px-3 py-1 text-sm',
}

export function Badge({
  children,
  variant = 'default',
  size = 'md',
  className = '',
  dot = false,
  dotColor,
  ...props
}) {
  return (
    <span
      className={clsx(
        'inline-flex items-center font-medium rounded-full',
        variants[variant],
        sizes[size],
        className
      )}
      {...props}
    >
      {dot && (
        <span
          className={clsx(
            'w-1.5 h-1.5 rounded-full mr-1.5 flex-shrink-0',
            dotColor || {
              default: 'bg-neutral-400',
              primary: 'bg-primary-500',
              success: 'bg-success-500',
              warning: 'bg-warning-500',
              danger: 'bg-danger-500',
              info: 'bg-info-500',
              low: 'bg-success-500',
              medium: 'bg-warning-500',
              high: 'bg-danger-500',
              critical: 'bg-danger-500 animate-pulse',
              neutral: 'bg-neutral-400',
            }[variant]
          )}
        />
      )}
      {children}
    </span>
  )
}

export function StatusBadge({ status, ...props }) {
  const statusConfig = {
    active: { label: 'Active', variant: 'success' },
    inactive: { label: 'Inactive', variant: 'neutral' },
    pending: { label: 'Pending', variant: 'warning' },
    approved: { label: 'Approved', variant: 'success' },
    rejected: { label: 'Rejected', variant: 'danger' },
    draft: { label: 'Draft', variant: 'neutral' },
    completed: { label: 'Completed', variant: 'primary' },
    running: { label: 'Running', variant: 'info' },
    failed: { label: 'Failed', variant: 'danger' },
    cancelled: { label: 'Cancelled', variant: 'neutral' },
    critical: { label: 'Critical', variant: 'critical' },
    high: { label: 'High', variant: 'high' },
    medium: { label: 'Medium', variant: 'medium' },
    low: { label: 'Low', variant: 'low' },
  }

  const config = statusConfig[status?.toLowerCase()] || { label: status, variant: 'default' }
  return <Badge variant={config.variant} {...props}>{config.label}</Badge>
}