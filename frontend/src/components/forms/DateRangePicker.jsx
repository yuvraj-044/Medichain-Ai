import { useState, useRef, useEffect } from 'react'
import { Controller, useFormContext } from 'react-hook-form'
import { clsx } from 'clsx'
import { Calendar, ChevronLeft, ChevronRight, X } from 'lucide-react'
import { createPortal } from 'react-dom'
import { Button } from '../common/Button'

// Preset ranges
export const DATE_PRESETS = [
  { key: 'today', label: 'Today', getRange: () => [new Date(), new Date()] },
  { key: 'yesterday', label: 'Yesterday', getRange: () => {
    const d = new Date()
    d.setDate(d.getDate() - 1)
    return [d, d]
  }},
  { key: 'last7', label: 'Last 7 days', getRange: () => {
    const end = new Date()
    const start = new Date()
    start.setDate(start.getDate() - 6)
    return [start, end]
  }},
  { key: 'last30', label: 'Last 30 days', getRange: () => {
    const end = new Date()
    const start = new Date()
    start.setDate(start.getDate() - 29)
    return [start, end]
  }},
  { key: 'thisMonth', label: 'This month', getRange: () => {
    const now = new Date()
    return [new Date(now.getFullYear(), now.getMonth(), 1), new Date(now.getFullYear(), now.getMonth() + 1, 0)]
  }},
  { key: 'lastMonth', label: 'Last month', getRange: () => {
    const now = new Date()
    return [new Date(now.getFullYear(), now.getMonth() - 1, 1), new Date(now.getFullYear(), now.getMonth(), 0)]
  }},
  { key: 'thisYear', label: 'This year', getRange: () => {
    const now = new Date()
    return [new Date(now.getFullYear(), 0, 1), new Date(now.getFullYear(), 11, 31)]
  }},
]

function formatDate(date) {
  if (!date) return ''
  return date.toISOString().split('T')[0]
}

function parseDate(str) {
  if (!str) return null
  const [year, month, day] = str.split('-').map(Number)
  return new Date(year, month - 1, day)
}

function isSameDay(d1, d2) {
  return d1 && d2 && d1.getFullYear() === d2.getFullYear() &&
    d1.getMonth() === d2.getMonth() && d1.getDate() === d2.getDate()
}

function isInRange(date, start, end) {
  if (!date || !start || !end) return false
  const d = new Date(date)
  d.setHours(0, 0, 0, 0)
  const s = new Date(start)
  s.setHours(0, 0, 0, 0)
  const e = new Date(end)
  e.setHours(0, 0, 0, 0)
  return d >= s && d <= e
}

function addMonths(date, months) {
  const d = new Date(date)
  d.setMonth(d.getMonth() + months)
  return d
}

function getMonthDays(date) {
  const year = date.getFullYear()
  const month = date.getMonth()
  const firstDay = new Date(year, month, 1).getDay()
  const daysInMonth = new Date(year, month + 1, 0).getDate()
  const daysInPrevMonth = new Date(year, month, 0).getDate()

  const days = []
  // Previous month days
  for (let i = firstDay - 1; i >= 0; i--) {
    days.push({ day: daysInPrevMonth - i, currentMonth: false, date: new Date(year, month - 1, daysInPrevMonth - i) })
  }
  // Current month days
  for (let i = 1; i <= daysInMonth; i++) {
    days.push({ day: i, currentMonth: true, date: new Date(year, month, i) })
  }
  // Next month days
  const remaining = 42 - days.length
  for (let i = 1; i <= remaining; i++) {
    days.push({ day: i, currentMonth: false, date: new Date(year, month + 1, i) })
  }
  return days
}

export function DateRangePicker({
  name,
  label,
  placeholder = 'Select date range',
  presets = DATE_PRESETS,
  showPresets = true,
  showTime = false,
  minDate,
  maxDate,
  required = false,
  disabled = false,
  error,
  hint,
  className = '',
  inputClassName = '',
  defaultValue,
  validate,
  onChange,
  format = 'MMM d, yyyy',
  separator = ' - ',
  ...props
}) {
  const { control, formState: { errors }, watch } = useFormContext()
  const fieldError = error || errors[name]?.message

  const [isOpen, setIsOpen] = useState(false)
  const [hoverDate, setHoverDate] = useState(null)
  const [startMonth, setStartMonth] = useState(() => {
    const val = watch(name)
    return val?.start ? new Date(val.start) : new Date()
  })
  const [endMonth, setEndMonth] = useState(() => {
    const val = watch(name)
    return val?.end ? new Date(val.end) : addMonths(new Date(), 1)
  })

  const inputRef = useRef(null)
  const popperRef = useRef(null)

  // Get current value from form
  const value = watch(name) || { start: null, end: null }
  const { start, end } = value

  // Sync months with values
  useEffect(() => {
    if (start) setStartMonth(new Date(start))
  }, [start])

  useEffect(() => {
    if (end) setEndMonth(new Date(end))
  }, [end])

  // Handle click outside
  useEffect(() => {
    const handleClickOutside = (e) => {
      if (inputRef.current && !inputRef.current.contains(e.target) &&
          popperRef.current && !popperRef.current.contains(e.target)) {
        setIsOpen(false)
      }
    }
    document.addEventListener('mousedown', handleClickOutside)
    return () => document.removeEventListener('mousedown', handleClickOutside)
  }, [])

  const openPicker = () => {
    if (!disabled) setIsOpen(true)
  }

  const closePicker = () => setIsOpen(false)

  const handleSelectDate = (date) => {
    const newStart = start ? new Date(start) : null
    const newEnd = end ? new Date(end) : null

    if (!newStart || (newStart && newEnd)) {
      // Start new range
      control.control._fields[name]?.onChange({ start: date, end: null })
      onChange?.({ start: date, end: null })
    } else if (date < newStart) {
      // Selected date is before start
      control.control._fields[name]?.onChange({ start: date, end: newStart })
      onChange?.({ start: date, end: newStart })
    } else {
      // Complete range
      control.control._fields[name]?.onChange({ start: newStart, end: date })
      onChange?.({ start: newStart, end: date })
      closePicker()
    }
    setHoverDate(null)
  }

  const handlePresetClick = (preset) => {
    const [presetStart, presetEnd] = preset.getRange()
    control.control._fields[name]?.onChange({ start: presetStart, end: presetEnd })
    onChange?.({ start: presetStart, end: presetEnd })
    setStartMonth(presetStart)
    setEndMonth(presetEnd)
    closePicker()
  }

  const clearDates = () => {
    control.control._fields[name]?.onChange({ start: null, end: null })
    onChange?.({ start: null, end: null })
    closePicker()
  }

  const applyDates = () => {
    if (start && end) {
      closePicker()
    }
  }

  const formatDisplay = (date) => {
    if (!date) return ''
    return new Date(date).toLocaleDateString('en-US', {
      month: 'short',
      day: 'numeric',
      year: 'numeric',
    })
  }

  const startMonthDays = getMonthDays(startMonth)
  const endMonthDays = getMonthDays(endMonth)

  const renderCalendar = (month, monthDays, onMonthChange) => (
    <div className="bg-white dark:bg-neutral-900 p-3">
      <div className="flex items-center justify-between mb-3">
        <button
          onClick={() => onMonthChange(addMonths(month, -1))}
          className="p-1 rounded hover:bg-neutral-100 dark:hover:bg-neutral-800"
          aria-label="Previous month"
        >
          <ChevronLeft className="w-5 h-5" />
        </button>
        <span className="font-medium text-neutral-900 dark:text-white">
          {month.toLocaleDateString('en-US', { month: 'long', year: 'numeric' })}
        </span>
        <button
          onClick={() => onMonthChange(addMonths(month, 1))}
          className="p-1 rounded hover:bg-neutral-100 dark:hover:bg-neutral-800"
          aria-label="Next month"
        >
          <ChevronRight className="w-5 h-5" />
        </button>
      </div>
      <div className="grid grid-cols-7 gap-0.5 text-center text-xs font-medium text-neutral-500 dark:text-neutral-400 mb-1">
        {['Su', 'Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa'].map(d => <div key={d}>{d}</div>)}
      </div>
      <div className="grid grid-cols-7 gap-0.5">
        {monthDays.map(({ day, currentMonth, date }) => {
          const isStart = isSameDay(date, start)
          const isEnd = isSameDay(date, end)
          const inRange = isInRange(date, start, end)
          const isHovered = hoverDate && isInRange(date, start, hoverDate)
          const isDisabled = (minDate && date < minDate) || (maxDate && date > maxDate)

          return (
            <button
              key={date.toISOString()}
              type="button"
              onClick={() => !isDisabled && handleSelectDate(date)}
              onMouseEnter={() => !isDisabled && setHoverDate(date)}
              onMouseLeave={() => setHoverDate(null)}
              disabled={isDisabled || !currentMonth}
              className={clsx(
                'relative w-full h-9 rounded-lg text-sm font-medium transition-colors',
                !currentMonth && 'text-neutral-300 dark:text-neutral-600',
                isDisabled && 'text-neutral-300 dark:text-neutral-600 cursor-not-allowed',
                isStart && isEnd && 'bg-primary-600 text-white',
                isStart && !isEnd && 'bg-primary-600 text-white rounded-r-none',
                isEnd && !isStart && 'bg-primary-600 text-white rounded-l-none',
                (inRange || isHovered) && !isStart && !isEnd && 'bg-primary-100 dark:bg-primary-900/30 text-primary-700 dark:text-primary-400',
                !inRange && !isStart && !isEnd && 'text-neutral-700 dark:text-neutral-300 hover:bg-neutral-100 dark:hover:bg-neutral-800',
                isHovered && 'bg-primary-100 dark:bg-primary-900/30'
              )}
              aria-label={date.toLocaleDateString()}
              aria-selected={isStart || isEnd}
            >
              {day}
            </button>
          )
        })}
      </div>
    </div>
  )

  const displayValue = start && end
    ? `${formatDisplay(start)}${separator}${formatDisplay(end)}`
    : start
      ? `${formatDisplay(start)}${separator}...`
      : ''

  return (
    <Controller
      name={name}
      control={control}
      defaultValue={defaultValue || { start: null, end: null }}
      rules={validate ? { validate } : undefined}
      render={({ field }) => (
        <div className={clsx('w-full', className)} ref={inputRef}>
          {label && (
            <label className="block text-sm font-medium text-neutral-700 dark:text-neutral-300 mb-1.5">
              {label}
              {required && <span className="text-danger-500 ml-1" aria-hidden="true">*</span>}
            </label>
          )}
          <div className="relative">
            <button
              type="button"
              onClick={openPicker}
              className={clsx(
                'w-full flex items-center justify-between px-4 py-2.5 rounded-lg border transition-colors',
                'bg-white dark:bg-neutral-800',
                'text-left text-neutral-900 dark:text-white',
                'placeholder:text-neutral-400 dark:placeholder:text-neutral-500',
                'focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent',
                disabled && 'bg-neutral-100 dark:bg-neutral-800 cursor-not-allowed',
                fieldError
                  ? 'border-danger-500'
                  : 'border-neutral-300 dark:border-neutral-600 hover:border-neutral-400 dark:hover:border-neutral-500'
              )}
              disabled={disabled}
              aria-haspopup="dialog"
              aria-expanded={isOpen}
            >
              <span className="flex-1 truncate">
                {displayValue || placeholder}
              </span>
              <Calendar className="w-5 h-5 text-neutral-400 flex-shrink-0 ml-2" />
            </button>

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

          {isOpen && createPortal(
            <div
              ref={popperRef}
              className="fixed z-50 mt-1 bg-white dark:bg-neutral-900 border border-neutral-300 dark:border-neutral-600 rounded-xl shadow-xl p-2 min-w-[600px]"
              style={{
                top: inputRef.current?.getBoundingClientRect().bottom + window.scrollY,
                left: inputRef.current?.getBoundingClientRect().left + window.scrollX,
              }}
              role="dialog"
              aria-label="Date range picker"
            >
              <div className="flex gap-2">
                {/* Presets */}
                {showPresets && (
                  <div className="w-40 border-r border-neutral-200 dark:border-neutral-700 pr-2">
                    <p className="px-2 py-1 text-xs font-medium text-neutral-500 dark:text-neutral-400 uppercase">Quick select</p>
                    <div className="space-y-1">
                      {presets.map(preset => (
                        <button
                          key={preset.key}
                          type="button"
                          onClick={() => handlePresetClick(preset)}
                          className={clsx(
                            'w-full text-left px-2 py-1.5 rounded-lg text-sm transition-colors',
                            'text-neutral-700 dark:text-neutral-300 hover:bg-neutral-100 dark:hover:bg-neutral-800'
                          )}
                        >
                          {preset.label}
                        </button>
                      ))}
                    </div>
                  </div>
                )}

                {/* Calendars */}
                <div className="flex-1 flex gap-2">
                  <div className="flex-1">
                    <p className="px-2 py-1 text-xs font-medium text-neutral-500 dark:text-neutral-400 uppercase">Start date</p>
                    {renderCalendar(startMonth, startMonthDays, setStartMonth)}
                  </div>
                  <div className="flex-1">
                    <p className="px-2 py-1 text-xs font-medium text-neutral-500 dark:text-neutral-400 uppercase">End date</p>
                    {renderCalendar(endMonth, endMonthDays, setEndMonth)}
                  </div>
                </div>
              </div>

              {/* Footer */}
              <div className="flex items-center justify-between mt-2 pt-2 border-t border-neutral-200 dark:border-neutral-700">
                <div className="flex items-center gap-2">
                  {(start || end) && (
                    <Button variant="ghost" size="sm" onClick={clearDates}>
                      <X className="w-3.5 h-3.5 mr-1" />
                      Clear
                    </Button>
                  )}
                </div>
                <Button variant="primary" size="sm" onClick={applyDates} disabled={!start || !end}>
                  Apply
                </Button>
              </div>
            </div>,
            document.body
          )}
        </div>
      )}
    />
  )
}

// Standalone version without React Hook Form
export function StandaloneDateRangePicker({
  value,
  onChange,
  ...props
}) {
  const [isOpen, setIsOpen] = useState(false)
  // ... similar implementation with local state
  return <div className="w-full" />
}