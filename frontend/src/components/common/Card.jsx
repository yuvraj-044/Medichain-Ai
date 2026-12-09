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
    default: 'bg-white border border-[#E4D9CB] shadow-sm',
    elevated: 'bg-white border border-[#E4D9CB] shadow-md',
    outlined: 'bg-white border border-[#D1C3B3]',
    filled: 'bg-[#F0E5D8] border border-[#E4D4C2]',
  }

  const paddings = {
    none: '',
    sm: 'p-4',
    md: 'p-6',
    lg: 'p-7',
  }

  return (
    <div
      ref={ref}
      className={clsx(
        'rounded-2xl transition-colors duration-150',
        variants[variant] || variants.default,
        paddings[padding] || paddings.md,
        hover && 'hover:border-[#C87555] cursor-pointer',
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
    <div className={clsx('mb-5 flex items-start justify-between gap-4', className)}>
      <div>
        {title && <h3 className="font-display text-lg font-semibold text-[#221A1D]">{title}</h3>}
        {subtitle && <p className="mt-1 text-sm text-[#5B5052]">{subtitle}</p>}
      </div>
      {action && <div className="flex-shrink-0">{action}</div>}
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
        'mt-5 pt-4 flex items-center justify-end gap-3',
        divided && 'border-t border-[#E4D9CB]',
        className
      )}
    >
      {children}
    </div>
  )
}

Card.Header = CardHeader
Card.Content = CardContent
Card.Footer = CardFooter

export { Card }
