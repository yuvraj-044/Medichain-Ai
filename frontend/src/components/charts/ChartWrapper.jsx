import { clsx } from 'clsx'
import {
  ResponsiveContainer,
  Tooltip,
  Legend,
  CartesianGrid,
  XAxis,
  YAxis,
} from 'recharts'

// Custom tooltip content
export function CustomTooltip({ active, payload, label, formatter, color }) {
  if (!active || !payload?.length) return null

  return (
    <div
      className="bg-white dark:bg-neutral-900 border border-neutral-200 dark:border-neutral-700 rounded-lg shadow-lg p-3 min-w-[180px]"
      style={{ animationDuration: '150ms' }}
    >
      <p className="text-sm font-medium text-neutral-900 dark:text-white mb-2">{label}</p>
      {payload.map((entry, index) => (
        <div key={index} className="flex items-center gap-2 text-sm">
          <div
            className="w-2 h-2 rounded-full"
            style={{ backgroundColor: entry.color || color }}
          />
          <span className="text-neutral-600 dark:text-neutral-400">{entry.name}:</span>
          <span className="font-medium text-neutral-900 dark:text-white">
            {formatter ? formatter(entry.value, entry.name) : entry.value}
          </span>
          {entry.payload?.unit && (
            <span className="text-neutral-500 dark:text-neutral-500">{entry.payload.unit}</span>
          )}
        </div>
      ))}
    </div>
  )
}

// Custom legend
export function CustomLegend({ payload }) {
  return (
    <div className="flex flex-wrap gap-4 mt-3">
      {payload.map((entry, index) => (
        <div key={index} className="flex items-center gap-2 text-sm">
          <div
            className="w-3 h-3 rounded"
            style={{ backgroundColor: entry.color }}
          />
          <span className="text-neutral-600 dark:text-neutral-400">{entry.value}</span>
        </div>
      ))}
    </div>
  )
}

// Chart color palette from design system
export const CHART_COLORS = {
  primary: '#0d9488',      // teal-600
  secondary: '#0891b2',    // cyan-600
  success: '#16a34a',      // green-600
  warning: '#ca8a04',      // yellow-600
  danger: '#dc2626',       // red-600
  info: '#2563eb',         // blue-600
  purple: '#9333ea',       // purple-600
  pink: '#db2777',         // pink-600
  orange: '#ea580c',       // orange-600
  neutral: '#64748b',      // slate-500
}

export const CHART_COLOR_PALETTE = [
  CHART_COLORS.primary,
  CHART_COLORS.secondary,
  CHART_COLORS.success,
  CHART_COLORS.warning,
  CHART_COLORS.danger,
  CHART_COLORS.info,
  CHART_COLORS.purple,
  CHART_COLORS.pink,
  CHART_COLORS.orange,
  CHART_COLORS.neutral,
]

// Gradient definitions for area charts
export const CHART_GRADIENTS = CHART_COLOR_PALETTE.map((color, i) => ({
  id: `colorGradient${i}`,
  color,
  opacity: 0.3,
}))

// Default chart configuration
export const defaultChartProps = {
  margin: { top: 10, right: 30, left: 0, bottom: 0 },
  tooltip: { content: <CustomTooltip /> },
  legend: { wrapper: CustomLegend },
}

// Formatters
export const formatters = {
  number: (value) => new Intl.NumberFormat().format(value),
  currency: (value) => new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' }).format(value),
  percentage: (value) => `${value.toFixed(1)}%`,
  compact: (value) => new Intl.NumberFormat('en-US', { notation: 'compact' }).format(value),
  days: (value) => `${value} day${value !== 1 ? 's' : ''}`,
  quantity: (value) => `${new Intl.NumberFormat().format(value)} units`,
}

// ResponsiveContainer wrapper with consistent styling
export function ChartContainer({ children, className = '', height = 300, ...props }) {
  return (
    <div className={clsx('w-full', className)} style={{ height }}>
      <ResponsiveContainer width="100%" height="100%" {...props}>
        {children}
      </ResponsiveContainer>
    </div>
  )
}

// Common axis configurations
export const axisStyles = {
  axisLine: { stroke: '#e2e8f0', strokeWidth: 1 },
  tickLine: { stroke: '#e2e8f0', strokeWidth: 1 },
  tick: { fill: '#64748b', fontSize: 11, fontFamily: 'Inter' },
  tickTextFill: '#64748b',
}

export const gridStyles = {
  strokeDasharray: '4 4',
  stroke: '#e2e8f0',
  vertical: false,
}