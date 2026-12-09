import { forwardRef } from 'react'
import { clsx } from 'clsx'

const Textarea = forwardRef(function Textarea(
  {
    label,
    error,
    hint,
    className = '',
    rows = 4,
    id,
    ...props
  },
  ref
) {
  const textareaId = id || label?.toLowerCase().replace(/\s+/g, '-')

  return (
    <div className={clsx('w-full', className)}>
      {label && (
        <label
          htmlFor={textareaId}
          className="block text-xs font-semibold uppercase tracking-wider text-[#5B5052] mb-1.5"
        >
          {label}
          {props.required && <span className="text-[#A93838] ml-1" aria-hidden="true">*</span>}
        </label>
      )}
      <textarea
        ref={ref}
        id={textareaId}
        rows={rows}
        className={clsx(
          'w-full rounded-xl border transition-colors duration-150 resize-y bg-white text-[#221A1D]',
          'placeholder:text-[#9A8E88]',
          'focus:outline-none focus:ring-2 focus:ring-[#C87555]/25 focus:border-[#C87555]',
          'disabled:bg-[#F5EDE3] disabled:text-[#766A68] disabled:cursor-not-allowed',
          error
            ? 'border-[#A93838] focus:ring-[#A93838]/25 focus:border-[#A93838]'
            : 'border-[#D1C3B3] hover:border-[#B89F84]',
          'p-3.5 text-sm'
        )}
        aria-invalid={error ? 'true' : 'false'}
        aria-describedby={error ? `${textareaId}-error` : hint ? `${textareaId}-hint` : undefined}
        {...props}
      />
      {error && (
        <p id={`${textareaId}-error`} className="mt-1.5 text-xs font-medium text-[#A93838]" role="alert">
          {error}
        </p>
      )}
      {hint && !error && (
        <p id={`${textareaId}-hint`} className="mt-1.5 text-xs text-[#766A68]">
          {hint}
        </p>
      )}
    </div>
  )
})

Textarea.displayName = 'Textarea'

export { Textarea }
