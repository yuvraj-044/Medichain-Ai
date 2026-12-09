import { clsx } from 'clsx'

const variants = {
  default: 'bg-[#F0E5D8] text-[#542B35] border border-[#E4D4C2]',
  primary: 'bg-[#F7E7DF] text-[#773E29] border border-[#EECCBC]',
  success: 'bg-[#F5EDE3] text-[#542B35] border border-[#DFCBB5]',
  warning: 'bg-[#FCF8EE] text-[#7F5B1B] border border-[#F0DCB1]',
  danger: 'bg-[#FBF2F2] text-[#8F2D2D] border border-[#EAC2C2]',
  info: 'bg-[#FAF7F2] text-[#5B5052] border border-[#E4D9CB]',
  low: 'bg-[#F5EDE3] text-[#542B35] border border-[#E4D9CB]',
  medium: 'bg-[#F0E5D8] text-[#773E29] border border-[#E4D4C2]',
  high: 'bg-[#FCF8EE] text-[#7F5B1B] border border-[#F0DCB1]',
  critical: 'bg-[#FBF2F2] text-[#8F2D2D] border border-[#EAC2C2] font-semibold',
  neutral: 'bg-[#FAF7F2] text-[#5B5052] border border-[#E4D9CB]',
}

const sizes = {
  sm: 'px-2.5 py-0.5 text-xs',
  md: 'px-3 py-1 text-xs',
  lg: 'px-3.5 py-1 text-sm',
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
        'inline-flex items-center font-medium rounded-xl',
        variants[variant] || variants.default,
        sizes[size] || sizes.md,
        className
      )}
      {...props}
    >
      {dot && (
        <span
          className={clsx(
            'w-1.5 h-1.5 rounded-full mr-1.5 flex-shrink-0',
            dotColor ||
              {
                default: 'bg-[#542B35]',
                primary: 'bg-[#C87555]',
                success: 'bg-[#542B35]',
                warning: 'bg-[#D6A34D]',
                danger: 'bg-[#A93838]',
                info: 'bg-[#766A68]',
                low: 'bg-[#542B35]',
                medium: 'bg-[#C87555]',
                high: 'bg-[#D6A34D]',
                critical: 'bg-[#A93838]',
                neutral: 'bg-[#766A68]',
              }[variant] || 'bg-[#766A68]'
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
    pending_approval: { label: 'Pending Approval', variant: 'warning' },
    approved: { label: 'Approved', variant: 'primary' },
    dispatched: { label: 'Dispatched', variant: 'medium' },
    in_transit: { label: 'In Transit', variant: 'medium' },
    received: { label: 'Received', variant: 'success' },
    rejected: { label: 'Rejected', variant: 'danger' },
    draft: { label: 'Draft', variant: 'neutral' },
    completed: { label: 'Completed', variant: 'success' },
    running: { label: 'Running', variant: 'warning' },
    failed: { label: 'Failed', variant: 'danger' },
    cancelled: { label: 'Cancelled', variant: 'neutral' },
    critical: { label: 'Critical', variant: 'critical' },
    high: { label: 'High', variant: 'high' },
    medium: { label: 'Medium', variant: 'medium' },
    low: { label: 'Low', variant: 'low' },
  }

  const config = statusConfig[status?.toLowerCase()] || { label: status, variant: 'default' }
  return (
    <Badge variant={config.variant} {...props}>
      {config.label}
    </Badge>
  )
}
