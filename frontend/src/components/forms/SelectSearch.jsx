import { useState, useRef, useEffect, useCallback } from 'react'
import { Controller, useFormContext } from 'react-hook-form'
import { clsx } from 'clsx'
import { Search, X, ChevronDown, Loader2 } from 'lucide-react'
import { createPortal } from 'react-dom'

export function SelectSearch({
  name,
  label,
  placeholder = 'Search and select...',
  options = [],
  fetchOptions, // async function(search) => Promise<options[]>
  valueKey = 'id',
  labelKey = 'name',
  multiple = false,
  clearable = true,
  required = false,
  disabled = false,
  error,
  hint,
  className = '',
  inputClassName = '',
  debounceMs = 300,
  minSearchLength = 0,
  noOptionsMessage = 'No options found',
  loadingMessage = 'Loading...',
  renderOption,
  renderSelected,
  onChange,
  defaultValue,
  validate,
  ...props
}) {
  const { control, formState: { errors } } = useFormContext()
  const fieldError = error || errors[name]?.message

  const [isOpen, setIsOpen] = useState(false)
  const [searchTerm, setSearchTerm] = useState('')
  const [filteredOptions, setFilteredOptions] = useState(options)
  const [loading, setLoading] = useState(false)
  const [highlightedIndex, setHighlightedIndex] = useState(-1)

  const inputRef = useRef(null)
  const dropdownRef = useRef(null)
  const optionsRef = useRef([])

  // Get current value from form
  const { watch } = useFormContext()
  const value = watch(name)

  // Filter options locally when no fetch function
  useEffect(() => {
    if (!fetchOptions) {
      let result = options
      if (searchTerm) {
        const term = searchTerm.toLowerCase()
        result = options.filter(opt =>
          opt[labelKey]?.toLowerCase().includes(term)
        )
      }
      // Remove already selected options if single select
      if (!multiple) {
        const selectedValues = Array.isArray(value) ? value : value ? [value] : []
        result = result.filter(opt => !selectedValues.includes(opt[valueKey]))
      }
      setFilteredOptions(result)
    }
  }, [options, searchTerm, value, fetchOptions, multiple])

  // Debounced fetch
  useEffect(() => {
    if (!fetchOptions) return

    const timer = setTimeout(async () => {
      if (searchTerm.length < minSearchLength) {
        setFilteredOptions([])
        return
      }

      setLoading(true)
      try {
        const fetched = await fetchOptions(searchTerm)
        // Remove already selected
        const selectedValues = Array.isArray(value) ? value : value ? [value] : []
        const filtered = fetched.filter(opt => !selectedValues.includes(opt[valueKey]))
        setFilteredOptions(filtered)
      } catch (err) {
        console.error('Failed to fetch options:', err)
        setFilteredOptions([])
      } finally {
        setLoading(false)
      }
    }, debounceMs)

    return () => clearTimeout(timer)
  }, [searchTerm, fetchOptions, debounceMs, minSearchLength, value])

  // Handle keyboard navigation
  useEffect(() => {
    const handleKeyDown = (e) => {
      if (!isOpen) return

      switch (e.key) {
        case 'ArrowDown':
          e.preventDefault()
          setHighlightedIndex(prev => Math.min(prev + 1, filteredOptions.length - 1))
          break
        case 'ArrowUp':
          e.preventDefault()
          setHighlightedIndex(prev => Math.max(prev - 1, -1))
          break
        case 'Enter':
          e.preventDefault()
          if (highlightedIndex >= 0) {
            selectOption(filteredOptions[highlightedIndex])
          }
          break
        case 'Escape':
          closeDropdown()
          break
        case 'Tab':
          closeDropdown()
          break
      }
    }

    document.addEventListener('keydown', handleKeyDown)
    return () => document.removeEventListener('keydown', handleKeyDown)
  }, [isOpen, filteredOptions, highlightedIndex])

  // Scroll highlighted option into view
  useEffect(() => {
    if (highlightedIndex >= 0 && optionsRef.current[highlightedIndex]) {
      optionsRef.current[highlightedIndex].scrollIntoView({ block: 'nearest' })
    }
  }, [highlightedIndex])

  const closeDropdown = () => {
    setIsOpen(false)
    setSearchTerm('')
    setHighlightedIndex(-1)
    inputRef.current?.blur()
  }

  const openDropdown = () => {
    if (!disabled) {
      setIsOpen(true)
      setHighlightedIndex(-1)
    }
  }

  const toggleDropdown = () => {
    if (isOpen) closeDropdown()
    else openDropdown()
  }

  const selectOption = (option) => {
    const optionValue = option[valueKey]
    const optionLabel = option[labelKey]

    if (multiple) {
      const currentValues = Array.isArray(value) ? value : value ? [value] : []
      const newValues = currentValues.includes(optionValue)
        ? currentValues.filter(v => v !== optionValue)
        : [...currentValues, optionValue]
      control.control._fields[name]?.onChange(newValues)
      onChange?.(newValues)
    } else {
      control.control._fields[name]?.onChange(optionValue)
      onChange?.(optionValue)
      closeDropdown()
    }
    setSearchTerm('')
  }

  const removeValue = (valueToRemove, e) => {
    e.stopPropagation()
    const currentValues = Array.isArray(value) ? value : value ? [value] : []
    const newValues = currentValues.filter(v => v !== valueToRemove)
    control.control._fields[name]?.onChange(newValues.length > 0 ? newValues : undefined)
    onChange?.(newValues.length > 0 ? newValues : undefined)
  }

  const getSelectedOptions = () => {
    const currentValues = Array.isArray(value) ? value : value ? [value] : []
    return currentValues.map(v => options.find(opt => opt[valueKey] === v)).filter(Boolean)
  }

  const selectedOptions = getSelectedOptions()

  // Portal for dropdown
  const dropdownContent = isOpen ? createPortal(
    <div
      ref={dropdownRef}
      className="fixed z-50 mt-1 w-full max-h-60 overflow-auto bg-white dark:bg-neutral-900 border border-neutral-300 dark:border-neutral-600 rounded-lg shadow-lg"
      style={{ width: inputRef.current?.offsetWidth }}
    >
      {loading && (
        <div className="flex items-center justify-center p-4">
          <Loader2 className="w-5 h-5 animate-spin text-primary-500 mr-2" />
          <span className="text-sm text-neutral-500 dark:text-neutral-400">{loadingMessage}</span>
        </div>
      )}
      {!loading && filteredOptions.length === 0 && (
        <div className="p-4 text-center text-sm text-neutral-500 dark:text-neutral-400">
          {noOptionsMessage}
        </div>
      )}
      <ul className="py-1" role="listbox">
        {filteredOptions.map((option, index) => (
          <li
            key={option[valueKey]}
            ref={el => { optionsRef.current[index] = el }}
            role="option"
            aria-selected={index === highlightedIndex}
            className={clsx(
              'px-4 py-2 cursor-pointer',
              index === highlightedIndex && 'bg-primary-50 dark:bg-primary-900/30',
              'hover:bg-neutral-100 dark:hover:bg-neutral-800'
            )}
            onClick={() => selectOption(option)}
            onMouseEnter={() => setHighlightedIndex(index)}
          >
            {renderOption ? renderOption(option) : option[labelKey]}
          </li>
        ))}
      </ul>
    </div>,
    document.body
  ) : null

  // Use Controller for React Hook Form integration
  return (
    <Controller
      name={name}
      control={control}
      defaultValue={defaultValue}
      rules={validate ? { validate } : undefined}
      render={({ field }) => (
        <div className={clsx('w-full', className)}>
          {label && (
            <label className="block text-sm font-medium text-neutral-700 dark:text-neutral-300 mb-1.5">
              {label}
              {required && <span className="text-danger-500 ml-1" aria-hidden="true">*</span>}
            </label>
          )}
          <div className="relative">
            <div
              className={clsx(
                'flex flex-wrap items-center gap-1.5 min-h-[42px] px-3 py-2 rounded-lg border transition-colors',
                'bg-white dark:bg-neutral-800',
                disabled ? 'bg-neutral-100 dark:bg-neutral-800 cursor-not-allowed' : '',
                fieldError
                  ? 'border-danger-500 focus-within:ring-2 focus-within:ring-danger-500 focus-within:border-transparent'
                  : 'border-neutral-300 dark:border-neutral-600 hover:border-neutral-400 dark:hover:border-neutral-500 focus-within:ring-2 focus-within:ring-primary-500 focus-within:border-transparent'
              )}
              onClick={toggleDropdown}
            >
              {/* Selected values as tags */}
              {selectedOptions.map((option, index) => (
                <span
                  key={index}
                  className="inline-flex items-center gap-1.5 px-2 py-1 bg-primary-100 dark:bg-primary-900/30 text-primary-700 dark:text-primary-400 text-sm rounded-full"
                >
                  {renderSelected ? renderSelected(option) : option[labelKey]}
                  {clearable && !disabled && (
                    <button
                      type="button"
                      onClick={e => removeValue(option[valueKey], e)}
                      className="p-0.5 hover:bg-primary-200 dark:hover:bg-primary-800 rounded-full"
                      aria-label={`Remove ${option[labelKey]}`}
                    >
                      <X className="w-3.5 h-3.5" />
                    </button>
                  )}
                </span>
              ))}

              {/* Search input */}
              {!multiple || selectedOptions.length === 0 ? (
                <input
                  ref={inputRef}
                  type="text"
                  placeholder={selectedOptions.length > 0 ? '' : placeholder}
                  value={searchTerm}
                  onChange={e => {
                    setSearchTerm(e.target.value)
                    setHighlightedIndex(-1)
                  }}
                  onFocus={openDropdown}
                  onBlur={e => {
                    // Delay to allow click on options
                    setTimeout(() => closeDropdown(), 200)
                  }}
                  className="flex-1 min-w-[120px] bg-transparent border-none outline-none text-sm text-neutral-900 dark:text-white placeholder:text-neutral-400"
                  disabled={disabled}
                  aria-autocomplete="list"
                  aria-expanded={isOpen}
                  aria-controls={isOpen ? 'dropdown' : undefined}
                />
              ) : null}

              {/* Chevron/Loading */}
              <div className="flex items-center ml-1">
                {loading ? (
                  <Loader2 className="w-4 h-4 animate-spin text-neutral-400" />
                ) : (
                  <ChevronDown
                    className={clsx(
                      'w-4 h-4 text-neutral-400 transition-transform',
                      isOpen && 'rotate-180'
                    )}
                  />
                )}
              </div>
            </div>

            {fieldError && (
              <p className="mt-1.5 text-sm text-danger-600 dark:text-danger-400" role="alert">
                {fieldError}
              </p>
            )}
            {hint && !fieldError && (
              <p className="mt-1.5 text-sm text-neutral-500 dark:text-neutral-400">
                {hint}
              </p>
            )}
          </div>
          {dropdownContent}
        </div>
      )}
    />
  )
}

// Static select search (without React Hook Form)
export function StandaloneSelectSearch({
  value,
  onChange,
  options = [],
  fetchOptions,
  ...props
}) {
  const [isOpen, setIsOpen] = useState(false)
  const [searchTerm, setSearchTerm] = useState('')
  const [filteredOptions, setFilteredOptions] = useState(options)
  const [loading, setLoading] = useState(false)
  const [highlightedIndex, setHighlightedIndex] = useState(-1)
  const inputRef = useRef(null)
  const optionsRef = useRef([])

  // ... similar implementation but using local state
  // Simplified version for standalone use
  return (
    <div className="w-full">
      {/* Implementation omitted for brevity - similar to above but with local state */}
    </div>
  )
}