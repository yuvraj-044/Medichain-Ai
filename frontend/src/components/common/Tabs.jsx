import { clsx } from 'clsx'

/**
 * Tabs - A compound component for tabbed interfaces
 * Usage:
 * <Tabs defaultValue="tab1" onChange={handleChange}>
 *   <TabList>
 *     <Tab value="tab1">Tab 1</Tab>
 *     <Tab value="tab2">Tab 2</Tab>
 *   </TabList>
 *   <TabPanels>
 *     <TabPanel value="tab1">Content 1</TabPanel>
 *     <TabPanel value="tab2">Content 2</TabPanel>
 *   </TabPanels>
 * </Tabs>
 */

const TabsContext = React.createContext(null)

function useTabsContext() {
  const context = React.useContext(TabsContext)
  if (!context) {
    throw new Error('Tabs compound components must be used within Tabs')
  }
  return context
}

/**
 * Main Tabs component - manages state and provides context
 */
export function Tabs({ children, defaultValue, value, onChange, className = '', ...props }) {
  const isControlled = value !== undefined
  const [uncontrolledValue, setUncontrolledValue] = React.useState(defaultValue)
  const activeValue = isControlled ? value : uncontrolledValue

  const handleTabChange = React.useCallback((newValue) => {
    if (!isControlled) {
      setUncontrolledValue(newValue)
    }
    onChange?.(newValue)
  }, [isControlled, onChange])

  const contextValue = React.useMemo(() => ({
    activeValue,
    onChange: handleTabChange,
  }), [activeValue, handleTabChange])

  return (
    <TabsContext.Provider value={contextValue}>
      <div className={clsx('space-y-4', className)} {...props}>
        {children}
      </div>
    </TabsContext.Provider>
  )
}

/**
 * TabList - Container for Tab triggers
 */
export function TabList({ children, className = '', ...props }) {
  return (
    <div
      role="tablist"
      className={clsx(
        'flex flex-wrap gap-1 p-1 bg-neutral-100 dark:bg-neutral-800 rounded-lg',
        className
      )}
      {...props}
    >
      {children}
    </div>
  )
}

/**
 * Tab - Individual tab trigger
 */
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
        'px-4 py-2 text-sm font-medium rounded-md transition-all duration-150 focus:outline-none focus-visible:ring-2 focus-visible:ring-primary-500 focus-visible:ring-offset-2 dark:focus-visible:ring-offset-neutral-950',
        isActive
          ? 'bg-white dark:bg-neutral-900 text-primary-600 dark:text-primary-400 shadow-sm'
          : 'text-neutral-600 dark:text-neutral-400 hover:text-neutral-900 dark:hover:text-white',
        disabled && 'opacity-50 cursor-not-allowed',
        className
      )}
      {...props}
    >
      {children}
    </button>
  )
}

/**
 * TabPanels - Container for TabPanel components
 */
export function TabPanels({ children, className = '', ...props }) {
  return (
    <div className={clsx('space-y-4', className)} {...props}>
      {children}
    </div>
  )
}

/**
 * TabPanel - Individual tab content panel
 */
export function TabPanel({ value, children, className = '', ...props }) {
  const { activeValue } = useTabsContext()
  const isActive = activeValue === value

  if (!isActive) {
    return null
  }

  return (
    <div
      role="tabpanel"
      aria-labelledby={`tab-${value}`}
      id={`panel-${value}`}
      className={clsx('animate-in', className)}
      {...props}
    >
      {children}
    </div>
  )
}

Tabs.displayName = 'Tabs'
TabList.displayName = 'TabList'
Tab.displayName = 'Tab'
TabPanels.displayName = 'TabPanels'
TabPanel.displayName = 'TabPanel'