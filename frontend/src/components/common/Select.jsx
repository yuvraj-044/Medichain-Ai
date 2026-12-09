import { forwardRef } from 'react'
import { clsx } from 'clsx'
import { ChevronDown, X } from 'lucide-react'

const Select = forwardRef(function Select(
  {
    label,
    error,
    hint,
    options = [],
    placeholder = 'Select an option',
    className = '',
    id,
    multiple = false,
    clearable = false,
    ...props
  },
  ref
) {
  const selectId = id || label?.toLowerCase().replace(/\s+/g, '-')

  const handleClear = (e) => {
    e.stopPropagation()
    if (props.onChange) {
      props.onChange({ target: { value: multiple ? [] : '' } })
    }
  }

  return (
    <div className={clsx('w-full', className)}>
      {label && (
        <label
          htmlFor={selectId}
          className="block text-xs font-semibold uppercase tracking-wider text-[#5B5052] mb-1.5"
        >
          {label}
          {props.required && <span className="text-[#A93838] ml-1" aria-hidden="true">*</span>}
        </label>
      )}
      <div className="relative">
        <select
          ref={ref}
          id={selectId}
          multiple={multiple}
          className={clsx(
            'w-full rounded-xl border transition-colors duration-150 appearance-none bg-white text-[#221A1D]',
            'focus:outline-none focus:ring-2 focus:ring-[#C87555]/25 focus:border-[#C87555]',
            'disabled:bg-[#F5EDE3] disabled:text-[#766A68] disabled:cursor-not-allowed',
            error
              ? 'border-[#A93838] focus:ring-[#A93838]/25 focus:border-[#A93838]'
              : 'border-[#D1C3B3] hover:border-[#B89F84]',
            'pr-10 pl-4 py-2.5 text-sm'
          )}
          aria-invalid={error ? 'true' : 'false'}
          aria-describedby={error ? `${selectId}-error` : hint ? `${selectId}-hint` : undefined}
          {...props}
        >
          {!multiple && (
            <option value="" disabled>
              {placeholder}
            </option>
          )}
          {options.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>
        <div className="absolute inset-y-0 right-0 flex items-center pr-3 pointer-events-none text-[#766A68]">
          <ChevronDown className="w-4 h-4" />
        </div>
        {clearable && props.value && (
          <button
            type="button"
            onClick={handleClear}
            className="absolute right-8 top-1/2 -translate-y-1/2 text-[#766A68] hover:text-[#221A1D]"
            aria-label="Clear selection"
          >
            <X className="w-4 h-4" />
          </button>
        )}
      </div>
      {error && (
        <p id={`${selectId}-error`} className="mt-1.5 text-xs font-medium text-[#A93838]" role="alert">
          {error}
        </p>
      )}
      {hint && !error && (
        <p id={`${selectId}-hint`} className="mt-1.5 text-xs text-[#766A68]">
          {hint}
        </p>
      )}
    </div>
  )
})

Select.displayName = 'Select'

export { Select }
