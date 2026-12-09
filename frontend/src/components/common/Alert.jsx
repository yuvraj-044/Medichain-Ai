import { clsx } from 'clsx'
import { X, AlertCircle, Info, CheckCircle, AlertTriangle } from 'lucide-react'

const VARIANT_CLASSES = {
  default: 'bg-[#F0E5D8] border-[#DFCBB5] text-[#221A1D]',
  info: 'bg-[#FAF7F2] border-[#E4D9CB] text-[#542B35]',
  success: 'bg-[#F5EDE3] border-[#DFCBB5] text-[#542B35]',
  warning: 'bg-[#FCF8EE] border-[#F0DCB1] text-[#7F5B1B]',
  danger: 'bg-[#FBF2F2] border-[#EAC2C2] text-[#8F2D2D]',
}

const DEFAULT_ICONS = {
  default: AlertCircle,
  info: Info,
  success: CheckCircle,
  warning: AlertTriangle,
  danger: AlertCircle,
}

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
  const IconComp = DEFAULT_ICONS[variant] || AlertCircle

  return (
    <div
      className={clsx(
        'relative flex gap-3 p-4 rounded-xl border',
        variantClass,
        className
      )}
      role="alert"
      {...props}
    >
      <div className="flex-shrink-0 flex items-start pt-0.5">
        {icon || <IconComp className="w-5 h-5 text-current" aria-hidden="true" />}
      </div>
      <div className="flex-1 min-w-0">
        {title && <h4 className="font-display text-sm font-semibold text-current">{title}</h4>}
        {description && <p className="mt-1 text-sm text-current/90">{description}</p>}
        {children && !title && !description && <div className="text-sm text-current">{children}</div>}
      </div>
      {onClose && (
        <button
          type="button"
          onClick={onClose}
          className="flex-shrink-0 p-1 rounded-lg text-current/60 hover:text-current focus:outline-none focus:ring-2 focus:ring-[#C87555]"
          aria-label="Dismiss alert"
        >
          <X className="w-4 h-4" />
        </button>
      )}
    </div>
  )
}

export function AlertTitle({ children, className = '' }) {
  return <h4 className={clsx('font-display text-sm font-semibold', className)}>{children}</h4>
}

export function AlertDescription({ children, className = '' }) {
  return <p className={clsx('mt-1 text-sm text-current/90', className)}>{children}</p>
}

Alert.displayName = 'Alert'
AlertTitle.displayName = 'AlertTitle'
AlertDescription.displayName = 'AlertDescription'
