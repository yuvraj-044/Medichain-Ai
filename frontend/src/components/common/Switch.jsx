import { clsx } from 'clsx'
import { forwardRef } from 'react'

/**
 * Switch component - a toggle switch for boolean values
 */
export const Switch = forwardRef(function Switch({
  checked,
  defaultChecked,
  onChange,
  disabled = false,
  required = false,
  name,
  value,
  id,
  className = '',
  label,
  description,
  size = 'md',
  ...props
}, ref) {
  const inputId = id || `switch-${Math.random().toString(36).substr(2, 9)}`
  const [isChecked, setIsChecked] = React.useState(defaultChecked || false)
  const controlled = checked !== undefined

  const handleChange = (event) => {
    const newChecked = event.target.checked
    if (!controlled) {
      setIsChecked(newChecked)
    }
    onChange?.(newChecked, event)
  }

  const currentChecked = controlled ? checked : isChecked

  const sizeClasses = {
    sm: 'w-8 h-5',
    md: 'w-11 h-6',
    lg: 'w-14 h-7',
  }

  const thumbSizeClasses = {
    sm: 'w-4 h-4',
    md: 'w-5 h-5',
    lg: 'w-6 h-6',
  }

  const thumbTranslateClasses = {
    sm: 'translate-x-4',
    md: 'translate-x-5',
    lg: 'translate-x-6',
  }

  return (
    <div className={clsx('flex items-start gap-3', className)}>
      <div className="relative flex items-center">
        <input
          ref={ref}
          type="checkbox"
          id={inputId}
          name={name}
          value={value}
          checked={currentChecked}
          defaultChecked={!controlled ? defaultChecked : undefined}
          onChange={handleChange}
          disabled={disabled}
          required={required}
          className="peer absolute opacity-0 w-0 h-0 pointer-events-none"
          aria-describedby={description ? `${inputId}-desc` : undefined}
          {...props}
        />
        <label
          htmlFor={inputId}
          className={clsx(
            'relative inline-flex items-center cursor-pointer transition-colors duration-200',
            'rounded-full border-2',
            currentChecked
              ? 'bg-primary-500 border-primary-500'
              : 'bg-neutral-200 dark:bg-neutral-700 border-neutral-300 dark:border-neutral-600',
            disabled && 'opacity-50 cursor-not-allowed',
            sizeClasses[size]
          )}
        >
          <span
            className={clsx(
              'inline-block rounded-full bg-white shadow-lg transform transition-transform duration-200',
              currentChecked && thumbTranslateClasses[size],
              thumbSizeClasses[size]
            )}
            aria-hidden="true"
          />
        </label>
      </div>
      {(label || description) && (
        <div className="flex-1 min-w-0 pt-1">
          {label && (
            <label htmlFor={inputId} className="text-sm font-medium text-neutral-900 dark:text-white">
              {label}
            </label>
          )}
          {description && (
            <p id={`${inputId}-desc`} className="text-sm text-neutral-500 dark:text-neutral-400 mt-0.5">
              {description}
            </p>
          )}
        </div>
      )}
    </div>
  )
})

Switch.displayName = 'Switch'