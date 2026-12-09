import React from 'react'
import { clsx } from 'clsx'

const TabsContext = React.createContext(null)

function useTabsContext() {
  const context = React.useContext(TabsContext)
  if (!context) {
    throw new Error('Tabs compound components must be used within Tabs')
  }
  return context
}

export function Tabs({ children, defaultValue, value, onChange, className = '', ...props }) {
  const isControlled = value !== undefined
  const [uncontrolledValue, setUncontrolledValue] = React.useState(defaultValue)
  const activeValue = isControlled ? value : uncontrolledValue

  const handleTabChange = React.useCallback(
    (newValue) => {
      if (!isControlled) {
        setUncontrolledValue(newValue)
      }
      onChange?.(newValue)
    },
    [isControlled, onChange]
  )

  const contextValue = React.useMemo(
    () => ({
      activeValue,
      onChange: handleTabChange,
    }),
    [activeValue, handleTabChange]
  )

  return (
    <TabsContext.Provider value={contextValue}>
      <div className={clsx('space-y-4', className)} {...props}>
        {children}
      </div>
    </TabsContext.Provider>
  )
}

export function TabList({ children, className = '', ...props }) {
  return (
    <div
      role="tablist"
      className={clsx(
        'flex flex-wrap gap-1.5 p-1.5 bg-[#F0E5D8] border border-[#E4D4C2] rounded-xl',
        className
      )}
      {...props}
    >
      {children}
    </div>
  )
}

export function Tab({ value, children, disabled = false, className = '', ...props }) {
  const { activeValue, onChange } = useTabsContext()
  const isActive = activeValue === value

  return (
    <button
      role="tab"
      aria-selected={isActive}
      aria-controls={`panel-${value}`}
      id={`tab-${value}`}
      disabled={disabled}
      type="button"
      onClick={() => !disabled && onChange(value)}
      className={clsx(
        'px-4 py-2 text-sm font-medium rounded-xl transition-colors duration-150 focus:outline-none focus-visible:ring-2 focus-visible:ring-[#C87555]',
        isActive
          ? 'bg-white text-[#542B35] font-semibold shadow-sm border border-[#E4D9CB]'
          : 'text-[#5B5052] hover:text-[#221A1D]',
        disabled && 'opacity-50 cursor-not-allowed',
        className
      )}
      {...props}
    >
      {children}
    </button>
  )
}

export function TabPanels({ children, className = '', ...props }) {
  return (
    <div className={clsx('space-y-4', className)} {...props}>
      {children}
    </div>
  )
}

export function TabPanel({ value, children, className = '', ...props }) {
  const { activeValue } = useTabsContext()
  const isActive = activeValue === value

  if (!isActive) {
    return null
  }

  return (
    <div role="tabpanel" aria-labelledby={`tab-${value}`} id={`panel-${value}`} className={className} {...props}>
      {children}
    </div>
  )
}

Tabs.displayName = 'Tabs'
TabList.displayName = 'TabList'
Tab.displayName = 'Tab'
TabPanels.displayName = 'TabPanels'
TabPanel.displayName = 'TabPanel'
