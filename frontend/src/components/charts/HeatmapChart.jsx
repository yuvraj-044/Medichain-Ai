import { clsx } from 'clsx'
import { formatters } from './ChartWrapper'

// Color scale for heatmap
const HEATMAP_COLORS = [
  '#f0fdf4', // green-50
  '#dcfce7', // green-100
  '#bbf7d0', // green-200
  '#86efac', // green-300
  '#4ade80', // green-400
  '#22c55e', // green-500
  '#16a34a', // green-600
  '#15803d', // green-700
  '#166534', // green-800
  '#14532d', // green-900
]

const HEATMAP_COLORS_RED = [
  '#fef2f2', // red-50
  '#fee2e2', // red-100
  '#fecaca', // red-200
  '#fca5a5', // red-300
  '#f87171', // red-400
  '#ef4444', // red-500
  '#dc2626', // red-600
  '#b91c1c', // red-700
  '#991b1b', // red-800
  '#7f1d1d', // red-900
]

const HEATMAP_COLORS_BLUE = [
  '#eff6ff', // blue-50
  '#dbeafe', // blue-100
  '#bfdbfe', // blue-200
  '#93c5fd', // blue-300
  '#60a5fa', // blue-400
  '#3b82f6', // blue-500
  '#2563eb', // blue-600
  '#1d4ed8', // blue-700
  '#1e40af', // blue-800
  '#1e3a8a', // blue-900
]

function getColorScale(min, max, colorScheme = 'green') {
  const colors = {
    green: HEATMAP_COLORS,
    red: HEATMAP_COLORS_RED,
    blue: HEATMAP_COLORS_BLUE,
  }[colorScheme]

  return (value) => {
    if (value === null || value === undefined || isNaN(value)) return colors[0]
    const normalized = Math.max(0, Math.min(1, (value - min) / (max - min) || 0))
    const index = Math.floor(normalized * (colors.length - 1))
    return colors[index]
  }
}

export function HeatmapChart({
  data = [],
  xKey = 'x',
  yKey = 'y',
  valueKey = 'value',
  xLabels = [],
  yLabels = [],
  height = 300,
  className = '',
  title,
  subtitle,
  showTooltip = true,
  tooltipFormatter,
  colorScheme = 'green', // 'green' | 'red' | 'blue'
  cellSize = 32,
  gap = 2,
  borderRadius = 4,
  showValues = true,
  valueFormatter,
  minValue,
  maxValue,
  onCellClick,
  emptyColor = '#f1f5f9',
  ...props
}) {
  // Calculate min/max from data if not provided
  const values = data.map(d => d[valueKey]).filter(v => v !== null && v !== undefined && !isNaN(v))
  const min = minValue !== undefined ? minValue : Math.min(0, ...values)
  const max = maxValue !== undefined ? maxValue : Math.max(...values, 1)

  const getColor = getColorScale(min, max, colorScheme)

  // Derive labels from data if not provided
  const derivedXLabels = xLabels.length > 0 ? xLabels : [...new Set(data.map(d => d[xKey]))].sort()
  const derivedYLabels = yLabels.length > 0 ? yLabels : [...new Set(data.map(d => d[yKey]))].sort()

  // Create lookup map for O(1) access
  const dataMap = new Map()
  data.forEach(d => {
    dataMap.set(`${d[xKey]}|${d[yKey]}`, d)
  })

  const formatValue = valueFormatter || formatters.number

  return (
    <div className={clsx('bg-white dark:bg-neutral-900 rounded-xl border border-neutral-200 dark:border-neutral-700', className)}>
      {(title || subtitle) && (
        <div className="p-5 border-b border-neutral-200 dark:border-neutral-700">
          {title && <h3 className="text-lg font-semibold text-neutral-900 dark:text-white">{title}</h3>}
          {subtitle && <p className="text-sm text-neutral-500 dark:text-neutral-400 mt-1">{subtitle}</p>}
        </div>
      )}
      <div className="p-5 overflow-x-auto">
        <div className="inline-flex" style={{ minWidth: 'fit-content' }}>
          {/* Y-axis labels */}
          <div className="flex flex-col" style={{ width: '120px', flexShrink: 0 }}>
            <div className="w-120" />
            {derivedYLabels.map((label, i) => (
              <div
                key={label}
                className="flex items-center justify-end pr-2 text-xs font-medium text-neutral-600 dark:text-neutral-400 truncate"
                style={{ height: `${cellSize}px`, marginBottom: `${gap}px` }}
              >
                {label}
              </div>
            ))}
          </div>

          {/* Heatmap grid */}
          <div className="flex flex-col">
            {/* X-axis labels */}
            <div className="flex" style={{ marginBottom: `${gap}px` }}>
              <div className="w-120" />
              {derivedXLabels.map((label, i) => (
                <div
                  key={label}
                  className="flex items-center justify-center text-xs font-medium text-neutral-600 dark:text-neutral-400"
                  style={{
                    width: `${cellSize}px`,
                    marginRight: `${gap}px`,
                    transform: 'rotate(-45deg)',
                    transformOrigin: 'center right',
                  }}
                >
                  <span style={{ display: 'inline-block', transform: 'rotate(45deg)' }}>{label}</span>
                </div>
              ))}
            </div>

            {/* Cells */}
            <div className="flex">
              <div className="w-120" />
              <div className="flex flex-wrap" style={{ gap: `${gap}px` }}>
                {derivedYLabels.flatMap((yLabel, yIndex) =>
                  derivedXLabels.map((xLabel, xIndex) => {
                    const cellData = dataMap.get(`${xLabel}|${yLabel}`)
                    const value = cellData?.[valueKey]
                    const hasValue = value !== null && value !== undefined && !isNaN(value)
                    const color = hasValue ? getColor(value) : emptyColor

                    return (
                      <div
                        key={`${xLabel}|${yLabel}`}
                        className={clsx(
                          'flex items-center justify-center text-xs font-medium transition-all duration-150',
                          onCellClick && 'cursor-pointer hover:scale-105',
                          hasValue ? 'text-white' : 'text-neutral-400'
                        )}
                        style={{
                          width: `${cellSize}px`,
                          height: `${cellSize}px`,
                          backgroundColor: color,
                          borderRadius: `${borderRadius}px`,
                        }}
                        onClick={() => onCellClick?.(cellData, xLabel, yLabel)}
                        title={cellData ? `${xLabel}, ${yLabel}: ${formatValue(value)}` : `${xLabel}, ${yLabel}: No data`}
                      >
                        {showValues && hasValue && formatValue(value)}
                      </div>
                    )
                  })
                )}
              </div>
            </div>
          </div>
        </div>

        {/* Color legend */}
        <div className="mt-4 flex items-center gap-2 flex-wrap">
          <span className="text-xs text-neutral-500 dark:text-neutral-400">Low</span>
          <div className="flex" style={{ height: '16px' }}>
            {HEATMAP_COLORS.map((color, i) => (
              <div
                key={i}
                className="flex-1"
                style={{
                  background: `linear-gradient(90deg, ${color} 0%, ${HEATMAP_COLORS[Math.min(i + 1, HEATMAP_COLORS.length - 1)]} 100%)`,
                }}
              />
            ))}
          </div>
          <span className="text-xs text-neutral-500 dark:text-neutral-400">High</span>
          {minValue !== undefined || maxValue !== undefined ? (
            <span className="text-xs text-neutral-500 dark:text-neutral-400 ml-4">
              Range: {formatters.number(min)} - {formatters.number(max)}
            </span>
          ) : null}
        </div>
      </div>
    </div>
  )
}

export default HeatmapChart