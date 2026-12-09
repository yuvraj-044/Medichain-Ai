import { clsx } from 'clsx'
import { formatters } from './ChartWrapper'

// Warm Editorial Sequential Scales (Terracotta / Burgundy, Muted Gold, Restrained Red)
const HEATMAP_COLORS_WARM = [
  '#FAF7F2',
  '#F5EDE3',
  '#F0E5D8',
  '#E5C5B2',
  '#D8A286',
  '#C87555',
  '#A55844',
  '#7D3E3D',
  '#542B35',
]

const HEATMAP_COLORS_GOLD = [
  '#FAF7F2',
  '#FCF8EE',
  '#F8EED8',
  '#F0DCB1',
  '#E5C37E',
  '#D6A34D',
  '#B88735',
  '#946A25',
  '#73511B',
]

const HEATMAP_COLORS_RED = [
  '#FAF7F2',
  '#FBF2F2',
  '#F5E1E1',
  '#EAC2C2',
  '#D99898',
  '#C46868',
  '#A93838',
  '#8F2D2D',
  '#752323',
]

function getScaleColors(colorScheme = 'warm') {
  return (
    {
      warm: HEATMAP_COLORS_WARM,
      gold: HEATMAP_COLORS_GOLD,
      red: HEATMAP_COLORS_RED,
    }[colorScheme] || HEATMAP_COLORS_WARM
  )
}

function getColorScale(min, max, colorScheme = 'warm') {
  const colors = getScaleColors(colorScheme)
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
  className = '',
  title,
  subtitle,
  colorScheme = 'warm',
  cellSize = 34,
  gap = 3,
  borderRadius = 8,
  showValues = true,
  valueFormatter,
  minValue,
  maxValue,
  onCellClick,
  emptyColor = '#FAF7F2',
}) {
  const values = data.map((d) => d[valueKey]).filter((v) => v !== null && v !== undefined && !isNaN(v))
  const min = minValue !== undefined ? minValue : Math.min(0, ...values)
  const max = maxValue !== undefined ? maxValue : Math.max(...values, 1)

  const scaleColors = getScaleColors(colorScheme)
  const getColor = getColorScale(min, max, colorScheme)

  const derivedXLabels = xLabels.length > 0 ? xLabels : [...new Set(data.map((d) => d[xKey]))].sort()
  const derivedYLabels = yLabels.length > 0 ? yLabels : [...new Set(data.map((d) => d[yKey]))].sort()

  const dataMap = new Map()
  data.forEach((d) => {
    dataMap.set(`${d[xKey]}|${d[yKey]}`, d)
  })

  const formatValue = valueFormatter || formatters.number

  return (
    <div className={clsx('bg-white rounded-2xl border border-[#E4D9CB] shadow-sm', className)}>
      {(title || subtitle) && (
        <div className="p-5 border-b border-[#E4D9CB]">
          {title && <h3 className="font-display text-lg font-semibold text-[#221A1D]">{title}</h3>}
          {subtitle && <p className="text-sm text-[#5B5052] mt-1">{subtitle}</p>}
        </div>
      )}
      <div className="p-5 overflow-x-auto">
        <div className="inline-flex" style={{ minWidth: 'fit-content' }}>
          <div className="flex flex-col" style={{ width: '120px', flexShrink: 0 }}>
            {derivedYLabels.map((label) => (
              <div
                key={label}
                className="flex items-center justify-end pr-3 text-xs font-medium text-[#5B5052] truncate"
                style={{ height: `${cellSize}px`, marginBottom: `${gap}px` }}
              >
                {label}
              </div>
            ))}
          </div>

          <div className="flex flex-col">
            <div className="flex" style={{ marginBottom: `${gap}px` }}>
              {derivedXLabels.map((label) => (
                <div
                  key={label}
                  className="flex items-center justify-center text-xs font-medium text-[#5B5052]"
                  style={{ width: `${cellSize}px`, marginRight: `${gap}px` }}
                >
                  {label}
                </div>
              ))}
            </div>

            <div className="flex flex-wrap" style={{ gap: `${gap}px` }}>
              {derivedYLabels.flatMap((yLabel) =>
                derivedXLabels.map((xLabel) => {
                  const cellData = dataMap.get(`${xLabel}|${yLabel}`)
                  const value = cellData?.[valueKey]
                  const hasValue = value !== null && value !== undefined && !isNaN(value)
                  const color = hasValue ? getColor(value) : emptyColor
                  const normalized = hasValue ? Math.max(0, Math.min(1, (value - min) / (max - min) || 0)) : 0
                  const darkText = normalized < 0.55

                  return (
                    <div
                      key={`${xLabel}|${yLabel}`}
                      className={clsx(
                        'flex items-center justify-center text-xs font-medium border border-[#E4D9CB]',
                        onCellClick && 'cursor-pointer',
                        darkText ? 'text-[#221A1D]' : 'text-white'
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

        {/* Discrete Warm Editorial Color Legend (Zero Gradients) */}
        <div className="mt-5 flex items-center gap-2 flex-wrap">
          <span className="text-xs font-medium text-[#766A68]">Low</span>
          <div className="flex items-center gap-1">
            {scaleColors.map((color, i) => (
              <div
                key={i}
                className="w-4 h-3 rounded-sm border border-[#E4D9CB]"
                style={{ backgroundColor: color }}
              />
            ))}
          </div>
          <span className="text-xs font-medium text-[#766A68]">High</span>
          {(minValue !== undefined || maxValue !== undefined) && (
            <span className="text-xs text-[#5B5052] ml-4">
              Range: {formatters.number(min)} – {formatters.number(max)}
            </span>
          )}
        </div>
      </div>
    </div>
  )
}

export default HeatmapChart
