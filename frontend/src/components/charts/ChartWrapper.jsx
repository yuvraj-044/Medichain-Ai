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
      className="bg-neutral-0 dark:bg-neutral-900 border border-neutral-200 dark:border-neutral-700 rounded-md shadow-lg p-3 min-w-[180px]"
      style={{ animationDuration: '150ms' }}
    >
      <p className="font-mono text-xs font-semibold text-neutral-900 dark:text-white mb-2">{label}</p>
      {payload.map((entry, index) => (
        <div key={index} className="flex items-center gap-2 text-xs">
          <div
            className="w-2 h-2 rounded-full"
            style={{ backgroundColor: entry.color || color }}
          />
          <span className="text-neutral-600 dark:text-neutral-400">{entry.name}:</span>
          <span className="font-mono font-semibold text-neutral-900 dark:text-white">
            {formatter ? formatter(entry.value, entry.name) : entry.value}
          </span>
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
  primary: '#0a5c4a',      // Surgical Viridian
  secondary: '#1d4e89',    // Prussian Blueprint
  success: '#0f8a66',      // Phosphor Jade
  warning: '#c97a10',      // Amber Ochre
  danger: '#d64227',       // Signal Vermilion
  info: '#1d4e89',
  purple: '#6b4c9a',
  pink: '#b83b5e',
  orange: '#d64227',
  neutral: '#8c8678',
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
  axisLine: { stroke: '#d6d0c4', strokeWidth: 1 },
  tickLine: { stroke: '#d6d0c4', strokeWidth: 1 },
  tick: { fill: '#8c8678', fontSize: 11, fontFamily: 'JetBrains Mono' },
  tickTextFill: '#8c8678',
}

export const gridStyles = {
  strokeDasharray: '4 4',
  stroke: '#d6d0c4',
  vertical: false,
}