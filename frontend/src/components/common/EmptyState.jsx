import { clsx } from 'clsx'
import { Button } from './Button'

const defaultIcons = {
  default: (
    <svg className="w-16 h-16 text-neutral-300 dark:text-neutral-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
    </svg>
  ),
  search: (
    <svg className="w-16 h-16 text-neutral-300 dark:text-neutral-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
    </svg>
  ),
  filter: (
    <svg className="w-16 h-16 text-neutral-300 dark:text-neutral-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M3 4a1 1 0 011-1h16a1 1 0 011 1v2.586a1 1 0 01-.293.707l-6.414 6.414a1 1 0 00-.293.707V17l-4 4v-6.586a1 1 0 00-.293-.707L3.293 7.293A1 1 0 013 6.586V4z" />
    </svg>
  ),
  data: (
    <svg className="w-16 h-16 text-neutral-300 dark:text-neutral-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 17v-2m3 2v-4m3 4v-6m2 10H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
    </svg>
  ),
  network: (
    <svg className="w-16 h-16 text-neutral-300 dark:text-neutral-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M13.828 10.172a4 4 0 00-5.656 0l-4 4a4 4 0 105.656 5.656l1.102-1.101m-.758-4.899a4 4 0 005.656 0l4-4a4 4 0 00-5.656-5.656l-1.1 1.1" />
    </svg>
  ),
  medicine: (
    <svg className="w-16 h-16 text-neutral-300 dark:text-neutral-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10" />
    </svg>
  ),
  hospital: (
    <svg className="w-16 h-16 text-neutral-300 dark:text-neutral-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M19 21V5a2 2 0 00-2-2H7a2 2 0 00-2 2v16m14 0h2m-2 0h-5m-9 0H3m2 0h5M9 7h1m-1 4h1m4-4h1m-1 4h1m-5 10v-5a1 1 0 011-1h2a1 1 0 011 1v5m-4 0h4" />
    </svg>
  ),
  user: (
    <svg className="w-16 h-16 text-neutral-300 dark:text-neutral-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M12 4.354a4 4 0 110 5.292M15 21H3v-1a6 6 0 0112 0v1zm0 0h6v-1a6 6 0 00-9-5.197M13 7a4 4 0 11-8 0 4 4 0 018 0z" />
    </svg>
  ),
  transfer: (
    <svg className="w-16 h-16 text-neutral-300 dark:text-neutral-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M8 7h12m0 0l-4-4m4 4l-4 4m0 6H4m0 0l4 4m-4-4l4-4" />
    </svg>
  ),
  forecast: (
    <svg className="w-16 h-16 text-neutral-300 dark:text-neutral-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
    </svg>
  ),
  expiry: (
    <svg className="w-16 h-16 text-neutral-300 dark:text-neutral-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
    </svg>
  ),
  procurement: (
    <svg className="w-16 h-16 text-neutral-300 dark:text-neutral-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M16 11V7a4 4 0 00-8 0v4M5 9h14l1 12H4L5 9z" />
    </svg>
  ),
  simulation: (
    <svg className="w-16 h-16 text-neutral-300 dark:text-neutral-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M10 20l4-16m4 4l4 4-4 4M6 16l-4-4 4-4" />
    </svg>
  ),
  ai: (
    <svg className="w-16 h-16 text-neutral-300 dark:text-neutral-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9.75 17L9 20l-1 1h8l-1-1-.75-3M3 13h18M5 17h14a2 2 0 002-2V5a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
    </svg>
  ),
  report: (
    <svg className="w-16 h-16 text-neutral-300 dark:text-neutral-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 17v-2m3 2v-4m3 4v-6m2 10H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
    </svg>
  ),
}

export function EmptyState({
  icon,
  iconType = 'default', // key from defaultIcons
  title = 'No data found',
  description = 'Get started by creating your first item.',
  action,
  secondaryAction,
  className = '',
  size = 'md', // 'sm' | 'md' | 'lg' | 'full'
  illustration,
}) {
  const sizes = {
    sm: 'py-8 px-4',
    md: 'py-12 px-6',
    lg: 'py-16 px-8',
    full: 'flex-1 flex items-center justify-center p-8',
  }

  const iconSizes = {
    sm: 'w-10 h-10',
    md: 'w-16 h-16',
    lg: 'w-24 h-24',
    full: 'w-24 h-24',
  }

  const content = (
    <div className={clsx('text-center', sizes[size])}>
      {illustration ? (
        <div className={clsx('mx-auto mb-6', iconSizes[size])}>{illustration}</div>
      ) : (
        <div className={clsx('mx-auto mb-6', iconSizes[size])}>
          {icon || defaultIcons[iconType] || defaultIcons.default}
        </div>
      )}
      <h3 className="text-lg font-semibold text-neutral-900 dark:text-white mb-2">{title}</h3>
      <p className="text-neutral-500 dark:text-neutral-400 mb-6 max-w-sm mx-auto">{description}</p>
      <div className="flex flex-col sm:flex-row items-center justify-center gap-3">
        {action && (
          <Button {...action} className={clsx('w-full sm:w-auto', action.className)}>
            {action.children}
          </Button>
        )}
        {secondaryAction && (
          <Button variant="secondary" {...secondaryAction} className={clsx('w-full sm:w-auto', secondaryAction.className)}>
            {secondaryAction.children}
          </Button>
        )}
      </div>
    </div>
  )

  if (size === 'full') {
    return <div className={clsx('flex flex-col items-center justify-center', className)}>{content}</div>
  }

  return (
    <div className={clsx('bg-white dark:bg-neutral-900 border border-neutral-200 dark:border-neutral-700 rounded-xl', className)}>
      {content}
    </div>
  )
}

// Convenience components for common empty states
export function EmptySearch({ onClear, ...props }) {
  return (
    <EmptyState
      iconType="search"
      title="No results found"
      description="Try adjusting your search or filters to find what you're looking for."
      action={onClear ? { children: 'Clear filters', onClick: onClear } : undefined}
      {...props}
    />
  )
}

export function EmptyData({ onCreate, createLabel = 'Add item', ...props }) {
  return (
    <EmptyState
      iconType="data"
      title="No items yet"
      description="Get started by adding your first item."
      action={onCreate ? { children: createLabel, onClick: onCreate } : undefined}
      {...props}
    />
  )
}

export function EmptyNetwork({ onAddHospital, ...props }) {
  return (
    <EmptyState
      iconType="network"
      title="No hospitals in network"
      description="Add hospitals to start building your medicine supply network."
      action={onAddHospital ? { children: 'Add Hospital', onClick: onAddHospital } : undefined}
      {...props}
    />
  )
}

export function EmptyMedicines({ onAddMedicine, ...props }) {
  return (
    <EmptyState
      iconType="medicine"
      title="No medicines tracked"
      description="Add medicines to begin monitoring inventory and consumption."
      action={onAddMedicine ? { children: 'Add Medicine', onClick: onAddMedicine } : undefined}
      {...props}
    />
  )
}

export function EmptyTransfers({ onCreateTransfer, ...props }) {
  return (
    <EmptyState
      iconType="transfer"
      title="No transfers recorded"
      description="Create transfers to move medicine between hospitals in your network."
      action={onCreateTransfer ? { children: 'Create Transfer', onClick: onCreateTransfer } : undefined}
      {...props}
    />
  )
}

export function EmptyForecasts({ onGenerate, ...props }) {
  return (
    <EmptyState
      iconType="forecast"
      title="No forecasts available"
      description="Generate forecasts to predict medicine demand and prevent stockouts."
      action={onGenerate ? { children: 'Generate Forecast', onClick: onGenerate } : undefined}
      {...props}
    />
  )
}

export function EmptyExpiry({ ...props }) {
  return (
    <EmptyState
      iconType="expiry"
      title="No expiry risks detected"
      description="All tracked medicines have adequate shelf life remaining."
      {...props}
    />
  )
}

export function EmptyProcurement({ onCreateOrder, ...props }) {
  return (
    <EmptyState
      iconType="procurement"
      title="No procurement orders"
      description="Create procurement orders to restock medicines from suppliers."
      action={onCreateOrder ? { children: 'Create Order', onClick: onCreateOrder } : undefined}
      {...props}
    />
  )
}

export function EmptySimulation({ onRunSimulation, ...props }) {
  return (
    <EmptyState
      iconType="simulation"
      title="No simulations run"
      description="Run emergency scenario simulations to test your network's resilience."
      action={onRunSimulation ? { children: 'Run Simulation', onClick: onRunSimulation } : undefined}
      {...props}
    />
  )
}

export function EmptyAIAssistant({ ...props }) {
  return (
    <EmptyState
      iconType="ai"
      title="Ask the AI Assistant"
      description="Get insights about your medicine supply network. Try asking about shortages, expiries, or redistribution opportunities."
      {...props}
    />
  )
}

export function EmptyReports({ onGenerateReport, ...props }) {
  return (
    <EmptyState
      iconType="report"
      title="No reports generated"
      description="Generate custom reports to analyze your network's performance."
      action={onGenerateReport ? { children: 'Generate Report', onClick: onGenerateReport } : undefined}
      {...props}
    />
  )
}