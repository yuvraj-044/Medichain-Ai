import { useState, useRef, useEffect, useCallback } from 'react'
import { createPortal } from 'react-dom'
import { X, ChevronDown } from 'lucide-react'
import { clsx } from 'clsx'

/**
 * Dropdown container component
 * Manages open/close state and renders trigger + content via portal
 */
export function Dropdown({ children, className = '' }) {
  const [isOpen, setIsOpen] = useState(false)
  const triggerRef = useRef(null)
  const contentRef = useRef(null)

  const toggle = useCallback(() => setIsOpen(prev => !prev), [])
  const close = useCallback(() => setIsOpen(false), [])
  const open = useCallback(() => setIsOpen(true), [])

  // Close on outside click
  useEffect(() => {
    function handleClickOutside(event) {
      if (triggerRef.current && !triggerRef.current.contains(event.target) &&
          contentRef.current && !contentRef.current.contains(event.target)) {
        close()
      }
    }

    if (isOpen) {
      document.addEventListener('mousedown', handleClickOutside)
    }
    return () => document.removeEventListener('mousedown', handleClickOutside)
  }, [isOpen, close])

  // Close on Escape key
  useEffect(() => {
    function handleEscape(event) {
      if (event.key === 'Escape') {
        close()
      }
    }

    if (isOpen) {
      document.addEventListener('keydown', handleEscape)
    }
    return () => document.removeEventListener('keydown', handleEscape)
  }, [isOpen, close])

  // Find trigger and content from children
  const trigger = children.find(child => child.type === DropdownTrigger)
  const content = children.find(child => child.type !== DropdownTrigger)

  if (!trigger || !content) {
    console.warn('Dropdown requires DropdownTrigger and content children')
    return null
  }

  return (
    <div className={clsx('relative inline-block', className)} ref={triggerRef}>
      {React.cloneElement(trigger, { isOpen, onClick: toggle })}
      {isOpen && createPortal(
        <div
          ref={contentRef}
          className={clsx('dropdown-menu', content.props.className)}
          role="menu"
        >
          {content.props.children}
        </div>,
        document.body
      )}
    </div>
  )
}

/**
 * DropdownTrigger - wraps the trigger element
 * Renders as a button by default, or uses asChild prop to render child directly
 */
export function DropdownTrigger({ children, asChild = false, className = '', isOpen, onClick, ...props }) {
  const triggerContent = asChild
    ? React.Children.only(children)
    : (
      <button
        type="button"
        className={clsx(
          'inline-flex items-center gap-1.5 px-3 py-2 text-sm font-medium',
          'text-neutral-700 dark:text-neutral-300',
          'hover:bg-neutral-100 dark:hover:bg-neutral-800',
          'rounded-lg transition-colors',
          className
        )}
        onClick={onClick}
        aria-haspopup="true"
        aria-expanded={isOpen}
        {...props}
      >
        {children}
        <ChevronDown
          className={clsx('w-4 h-4 flex-shrink-0 transition-transform', isOpen && 'rotate-180')}
        />
      </button>
    )

  return React.cloneElement(triggerContent, {
    onClick: asChild ? onClick : undefined,
    'aria-haspopup': asChild ? true : undefined,
    'aria-expanded': asChild ? isOpen : undefined,
    ...props,
  })
}

/**
 * DropdownItem - individual menu item
 */
export function DropdownItem({ children, onClick, className = '', asChild = false, disabled = false, ...props }) {
  const handleClick = (e) => {
    if (disabled) return
    onClick?.(e)
  }

  const itemContent = asChild
    ? React.Children.only(children)
    : (
      <button
        type="button"
        className={clsx(
          'dropdown-item w-full',
          disabled && 'opacity-50 cursor-not-allowed',
          className
        )}
        onClick={handleClick}
        disabled={disabled}
        role="menuitem"
        {...props}
      >
        {children}
      </button>
    )

  return React.cloneElement(itemContent, {
    onClick: asChild ? handleClick : undefined,
    disabled: asChild ? disabled : undefined,
    role: asChild ? 'menuitem' : undefined,
    ...props,
  })
}

/**
 * DropdownDivider - visual separator
 */
export function DropdownDivider({ className = '' }) {
  return <div className={clsx('dropdown-divider', className)} role="separator" />
}

/**
 * DropdownHeader - section header within dropdown
 */
export function DropdownHeader({ children, className = '' }) {
  return (
    <div className={clsx('px-4 py-2 text-xs font-semibold uppercase tracking-wider text-neutral-500 dark:text-neutral-400', className)}>
      {children}
    </div>
  )
}

DropdownTrigger.displayName = 'DropdownTrigger'
DropdownItem.displayName = 'DropdownItem'
DropdownDivider.displayName = 'DropdownDivider'
DropdownHeader.displayName = 'DropdownHeader'