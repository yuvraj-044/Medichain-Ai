import { forwardRef } from 'react'
import { clsx } from 'clsx'

const Card = forwardRef(function Card(
  {
    children,
    className = '',
    variant = 'default',
    padding = 'md',
    hover = false,
    ...props
  },
  ref
) {
  const variants = {
    default: 'bg-white dark:bg-neutral-900 border border-neutral-200 dark:border-neutral-700',
    elevated: 'bg-white dark:bg-neutral-900 shadow-lg border-none',
    outlined: 'bg-white dark:bg-neutral-900 border-2 border-neutral-300 dark:border-neutral-600',
    filled: 'bg-neutral-50 dark:bg-neutral-800/50 border-none',
  }

  const paddings = {
    none: '',
    sm: 'p-4',
    md: 'p-5',
    lg: 'p-6',
  }

  return (
    <div
      ref={ref}
      className={clsx(
        'rounded-xl transition-shadow duration-200',
        variants[variant],
        paddings[padding],
        hover && 'hover:shadow-lg cursor-pointer',
        className
      )}
      {...props}
    >
      {children}
    </div>
  )
})

Card.displayName = 'Card'

export function CardHeader({ children, className = '', title, subtitle, action }) {
  return (
    <div className={clsx('mb-4 flex items-start justify-between', className)}>
      <div>
        {title && <h3 className="text-lg font-semibold text-neutral-900 dark:text-white">{title}</h3>}
        {subtitle && <p className="mt-0.5 text-sm text-neutral-500 dark:text-neutral-400">{subtitle}</p>}
      </div>
      {action && <div className="flex-shrink-0 ml-4">{action}</div>}
    </div>
  )
}

export function CardContent({ children, className = '' }) {
  return <div className={clsx(className)}>{children}</div>
}

export function CardFooter({ children, className = '', divided = true }) {
  return (
    <div
      className={clsx(
        'mt-4 pt-4 flex items-center justify-end gap-3',
        divided && 'border-t border-neutral-200 dark:border-neutral-700',
        className
      )}
    >
      {children}
    </div>
  )
}

export { Card }