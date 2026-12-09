import React, { forwardRef } from 'react'
import { clsx } from 'clsx'

export const Switch = forwardRef(function Switch(
  {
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
  },
  ref
) {
  const inputId = id || `switch-${Math.random().toString(36).slice(2, 9)}`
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
    sm: 'w-3.5 h-3.5',
    md: 'w-4 h-4',
    lg: 'w-5 h-5',
  }

  const thumbTranslateClasses = {
    sm: 'translate-x-3.5',
    md: 'translate-x-5',
    lg: 'translate-x-7',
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
            'relative inline-flex items-center px-0.5 cursor-pointer transition-colors duration-150 rounded-full border',
            currentChecked
              ? 'bg-[#C87555] border-[#B26244]'
              : 'bg-[#F0E5D8] border-[#D1C3B3]',
            disabled && 'opacity-50 cursor-not-allowed',
            sizeClasses[size]
          )}
        >
          <span
            className={clsx(
              'inline-block rounded-full bg-white shadow-sm transform transition-transform duration-150',
              currentChecked && thumbTranslateClasses[size],
              thumbSizeClasses[size]
            )}
            aria-hidden="true"
          />
        </label>
      </div>
      {(label || description) && (
        <div className="flex-1 min-w-0 pt-0.5">
          {label && (
            <label htmlFor={inputId} className="text-sm font-medium text-[#221A1D]">
              {label}
            </label>
          )}
          {description && (
            <p id={`${inputId}-desc`} className="text-xs text-[#5B5052] mt-0.5">
              {description}
            </p>
          )}
        </div>
      )}
    </div>
  )
})

Switch.displayName = 'Switch'
