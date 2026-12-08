import { clsx } from 'clsx'
import { X } from 'lucide-react'

const VARIANT_CLASSES = {
  default: 'bg-neutral-50 dark:bg-neutral-900 border-neutral-200 dark:border-neutral-700 text-neutral-800 dark:text-neutral-200',
  info: 'bg-info-50 dark:bg-info-900/30 border-info-200 dark:border-info-800 text-info-800 dark:text-info-200',
  success: 'bg-success-50 dark:bg-success-900/30 border-success-200 dark:border-success-800 text-success-800 dark:text-success-200',
  warning: 'bg-warning-50 dark:bg-warning-900/30 border-warning-200 dark:border-warning-800 text-warning-800 dark:text-warning-200',
  danger: 'bg-danger-50 dark:bg-danger-900/30 border-danger-200 dark:border-danger-800 text-danger-800 dark:text-danger-200',
}

const ICON_VARIANTS = {
  default: 'AlertCircle',
  info: 'Info',
  success: 'CheckCircle',
  warning: 'AlertTriangle',
  danger: 'AlertCircle',
}

/**
 * Alert component for displaying important messages
 * Supports different variants and optional close button
 */
export function Alert({
  children,
  variant = 'default',
  title,
  description,
  onClose,
  className = '',
  icon,
  ...props
}) {
  const variantClass = VARIANT_CLASSES[variant] || VARIANT_CLASSES.default

  return (
    <div
      className={clsx(
        'relative flex gap-3 p-4 rounded-lg border',
        variantClass,
        className
      )}
      role="alert"
      {...props}
    >
      <div className="flex-shrink-0 flex items-start pt-0.5">
        {icon || (
          <svg
            className="w-5 h-5 text-current"
            fill="none"
            stroke="currentColor"
            viewBox="0 0 24 24"
            aria-hidden="true"
          >
            {ICON_VARIANTS[variant] === 'CheckCircle' && (
              <>
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
              </>
            )}
            {ICON_VARIANTS[variant] === 'AlertCircle' && (
              <>
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
              </>
            )}
            {ICON_VARIANTS[variant] === 'Info' && (
              <>
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
              </>
            )}
            {ICON_VARIANTS[variant] === 'AlertTriangle' && (
              <>
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
              </>
            )}
          </svg>
        )}
      </div>
      <div className="flex-1 min-w-0">
        {title && (
          <h4 className="font-medium text-current">{title}</h4>
        )}
        {description && (
          <p className="mt-1 text-sm text-current/90">{description}</p>
        )}
        {children && !title && !description && (
          <div className="text-current">{children}</div>
        )}
      </div>
      {onClose && (
        <button
          type="button"
          onClick={onClose}
          className="flex-shrink-0 p-1 rounded text-current/50 hover:text-current/70 focus:outline-none focus:ring-2 focus:ring-current/50"
          aria-label="Dismiss alert"
        >
          <X className="w-4 h-4" />
        </button>
      )}
    </div>
  )
}

/**
 * AlertTitle - accessible title for alerts
 */
export function AlertTitle({ children, className = '' }) {
  return <h4 className={clsx('font-medium', className)}>{children}</h4>
}

/**
 * AlertDescription - accessible description for alerts
 */
export function AlertDescription({ children, className = '' }) {
  return <p className={clsx('mt-1 text-sm text-current/90', className)}>{children}</p>
}

Alert.displayName = 'Alert'
AlertTitle.displayName = 'AlertTitle'
AlertDescription.displayName = 'AlertDescription'