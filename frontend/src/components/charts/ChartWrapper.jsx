import { clsx } from 'clsx'
import { ResponsiveContainer } from 'recharts'

export function CustomTooltip({ active, payload, label, formatter, color }) {
  if (!active || !payload?.length) return null

  return (
    <div className="bg-white border border-[#E4D9CB] rounded-xl shadow-md p-3 min-w-[180px]">
      <p className="text-xs font-semibold text-[#542B35] mb-2">{label}</p>
      {payload.map((entry, index) => (
        <div key={index} className="flex items-center gap-2 text-xs py-0.5">
          <div
            className="w-2.5 h-2.5 rounded-full flex-shrink-0"
            style={{ backgroundColor: entry.color || color || '#C87555' }}
          />
          <span className="text-[#5B5052]">{entry.name}:</span>
          <span className="font-semibold text-[#221A1D] tabular-nums ml-auto">
            {formatter ? formatter(entry.value, entry.name) : entry.value}
          </span>
        </div>
      ))}
    </div>
  )
}

export function CustomLegend({ payload }) {
  if (!payload?.length) return null
  return (
    <div className="flex flex-wrap gap-4 mt-3">
      {payload.map((entry, index) => (
        <div key={index} className="flex items-center gap-2 text-xs font-medium">
          <div
            className="w-3 h-3 rounded-sm"
            style={{ backgroundColor: entry.color }}
          />
          <span className="text-[#5B5052]">{entry.value}</span>
        </div>
      ))}
    </div>
  )
}

// Strict Warm Editorial Chart Palette (zero green, blue, cyan, purple, rainbow)
export const CHART_COLORS = {
  primary: '#C87555',      // Terracotta
  secondary: '#542B35',    // Deep Burgundy
  success: '#542B35',      // Deep Burgundy
  warning: '#D6A34D',      // Muted Gold
  danger: '#A93838',       // Restrained Red
  info: '#8C6D62',         // Warm Umber
  sand: '#B89F84',         // Deeper Warm Sand
  neutral: '#766A68',      // Warm Neutral Grey
}

export const CHART_COLOR_PALETTE = [
  CHART_COLORS.primary,    // Terracotta
  CHART_COLORS.secondary,  // Deep Burgundy
  CHART_COLORS.warning,    // Muted Gold
  CHART_COLORS.info,       // Warm Umber
  CHART_COLORS.danger,     // Restrained Red
  CHART_COLORS.sand,       // Warm Sand Deep
]

export const defaultChartProps = {
  margin: { top: 10, right: 24, left: 0, bottom: 0 },
  tooltip: { content: <CustomTooltip /> },
  legend: { wrapper: CustomLegend },
}

export const formatters = {
  number: (value) => new Intl.NumberFormat().format(value),
  currency: (value) => new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' }).format(value),
  percentage: (value) => `${Number(value).toFixed(1)}%`,
  compact: (value) => new Intl.NumberFormat('en-US', { notation: 'compact' }).format(value),
  days: (value) => `${value} day${value !== 1 ? 's' : ''}`,
  quantity: (value) => `${new Intl.NumberFormat().format(value)} units`,
}

export function ChartContainer({ children, className = '', height = 300, ...props }) {
  return (
    <div className={clsx('w-full min-w-0', className)} style={{ height, minHeight: height }}>
      <ResponsiveContainer width="100%" height={height} minWidth={0} {...props}>
        {children}
      </ResponsiveContainer>
    </div>
  )
}

export const axisStyles = {
  axisLine: { stroke: '#E4D9CB', strokeWidth: 1 },
  tickLine: { stroke: '#E4D9CB', strokeWidth: 1 },
  tick: { fill: '#766A68', fontSize: 11, fontFamily: 'DM Sans, system-ui, sans-serif' },
  tickTextFill: '#766A68',
}

export const gridStyles = {
  strokeDasharray: '4 4',
  stroke: '#EAE0D3',
  vertical: false,
}
