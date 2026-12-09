import { forwardRef } from 'react'
import { clsx } from 'clsx'

const Input = forwardRef(function Input(
  {
    label,
    error,
    hint,
    className = '',
    leftIcon,
    rightIcon,
    id,
    ...props
  },
  ref
) {
  const inputId = id || label?.toLowerCase().replace(/\s+/g, '-')

  return (
    <div className={clsx('w-full', className)}>
      {label && (
        <label
          htmlFor={inputId}
          className="block text-xs font-semibold uppercase tracking-wider text-[#5B5052] mb-1.5"
        >
          {label}
          {props.required && <span className="text-[#A93838] ml-1" aria-hidden="true">*</span>}
        </label>
      )}
      <div className="relative">
        {leftIcon && (
          <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none text-[#766A68]">
            {leftIcon}
          </div>
        )}
        <input
          ref={ref}
          id={inputId}
          className={clsx(
            'w-full rounded-xl border transition-colors duration-150 bg-white text-[#221A1D]',
            'placeholder:text-[#9A8E88]',
            'focus:outline-none focus:ring-2 focus:ring-[#C87555]/25 focus:border-[#C87555]',
            'disabled:bg-[#F5EDE3] disabled:text-[#766A68] disabled:cursor-not-allowed',
            error
              ? 'border-[#A93838] focus:ring-[#A93838]/25 focus:border-[#A93838]'
              : 'border-[#D1C3B3] hover:border-[#B89F84]',
            leftIcon ? 'pl-10' : 'pl-4',
            rightIcon ? 'pr-10' : 'pr-4',
            'py-2.5 text-sm'
          )}
          aria-invalid={error ? 'true' : 'false'}
          aria-describedby={error ? `${inputId}-error` : hint ? `${inputId}-hint` : undefined}
          {...props}
        />
        {rightIcon && (
          <div className="absolute inset-y-0 right-0 pr-3.5 flex items-center text-[#766A68]">
            {rightIcon}
          </div>
        )}
      </div>
      {error && (
        <p id={`${inputId}-error`} className="mt-1.5 text-xs font-medium text-[#A93838]" role="alert">
          {error}
        </p>
      )}
      {hint && !error && (
        <p id={`${inputId}-hint`} className="mt-1.5 text-xs text-[#766A68]">
          {hint}
        </p>
      )}
    </div>
  )
})

Input.displayName = 'Input'

export { Input }
