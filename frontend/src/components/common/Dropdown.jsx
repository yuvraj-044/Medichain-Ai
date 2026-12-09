import React, { useState, useRef, useEffect, useCallback } from 'react'
import { ChevronDown } from 'lucide-react'
import { clsx } from 'clsx'

export function Dropdown({ children, className = '' }) {
  const [isOpen, setIsOpen] = useState(false)
  const containerRef = useRef(null)

  const toggle = useCallback(() => setIsOpen((prev) => !prev), [])
  const close = useCallback(() => setIsOpen(false), [])

  useEffect(() => {
    function handleClickOutside(event) {
      if (containerRef.current && !containerRef.current.contains(event.target)) {
        close()
      }
    }
    if (isOpen) {
      document.addEventListener('mousedown', handleClickOutside)
    }
    return () => document.removeEventListener('mousedown', handleClickOutside)
  }, [isOpen, close])

  useEffect(() => {
    function handleEscape(event) {
      if (event.key === 'Escape') close()
    }
    if (isOpen) {
      document.addEventListener('keydown', handleEscape)
    }
    return () => document.removeEventListener('keydown', handleEscape)
  }, [isOpen, close])

  const childArray = React.Children.toArray(children)
  const trigger = childArray.find((child) => child?.type === DropdownTrigger)
  const content = childArray.find((child) => child?.type !== DropdownTrigger)

  if (!trigger || !content) return null

  return (
    <div className={clsx('relative inline-block', className)} ref={containerRef}>
      {React.cloneElement(trigger, { isOpen, onClick: toggle })}
      {isOpen && (
        <div
          className={clsx(
            'dropdown-menu absolute right-0 top-full mt-2 z-50',
            content.props?.className
          )}
          role="menu"
          onClick={(e) => {
            if (e.target.closest('a, [role="menuitem"]')) {
              close()
            }
          }}
        >
          {content.props?.children}
        </div>
      )}
    </div>
  )
}

export function DropdownTrigger({
  children,
  asChild = false,
  className = '',
  isOpen,
  onClick,
  ...props
}) {
  if (asChild && React.isValidElement(children)) {
    return React.cloneElement(children, {
      onClick: (e) => {
        children.props?.onClick?.(e)
        onClick?.(e)
      },
      'aria-haspopup': true,
      'aria-expanded': isOpen,
      ...props,
    })
  }

  return (
    <button
      type="button"
      className={clsx(
        'inline-flex items-center gap-1.5 px-3 py-2 text-sm font-medium rounded-lg transition-colors',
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
}

export function DropdownItem({
  children,
  onClick,
  className = '',
  asChild = false,
  disabled = false,
  ...props
}) {
  const handleClick = (e) => {
    if (disabled) return
    onClick?.(e)
  }

  if (asChild && React.isValidElement(children)) {
    return React.cloneElement(children, {
      onClick: (e) => {
        children.props?.onClick?.(e)
        handleClick(e)
      },
      className: clsx('dropdown-item w-full', children.props?.className, className),
      role: 'menuitem',
      ...props,
    })
  }

  return (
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
}

export function DropdownDivider({ className = '' }) {
  return <div className={clsx('dropdown-divider', className)} role="separator" />
}

export function DropdownHeader({ children, className = '' }) {
  return (
    <div className={clsx('px-4 py-2 text-xs font-semibold uppercase tracking-wider opacity-60', className)}>
      {children}
    </div>
  )
}

DropdownTrigger.displayName = 'DropdownTrigger'
DropdownItem.displayName = 'DropdownItem'
DropdownDivider.displayName = 'DropdownDivider'
DropdownHeader.displayName = 'DropdownHeader'
