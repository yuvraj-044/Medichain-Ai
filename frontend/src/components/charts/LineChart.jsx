import {
  LineChart as RechartsLineChart,
  Line,
  Area,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
  ResponsiveContainer,
  ReferenceLine,
  ReferenceArea,
} from 'recharts'
import { ChartContainer, CHART_COLOR_PALETTE, defaultChartProps, axisStyles, gridStyles, formatters } from './ChartWrapper'
import { clsx } from 'clsx'

export function LineChart({
  data = [],
  xKey = 'date',
  series = [], // [{ key, name, color, type: 'line' | 'area', strokeWidth, dot, yAxisId, dashArray }]
  xAxisConfig = {},
  yAxisConfig = {},
  height = 300,
  className = '',
  title,
  subtitle,
  showLegend = true,
  showGrid = true,
  showXAxis = true,
  showYAxis = true,
  showTooltip = true,
  tooltipFormatter,
  animate = true,
  animationDuration = 500,
  referenceLines = [],
  referenceAreas = [],
  yAxisId = 'left',
  stacked = false,
  connectNulls = true,
  ...props
}) {
  // Generate gradient defs for area charts (passed via defs prop)
  const gradientDefs = series
    .filter(s => s.type === 'area')
    .map((s, i) => {
      const color = s.color || CHART_COLOR_PALETTE[i % CHART_COLOR_PALETTE.length]
      return (
        <linearGradient key={s.key} id={`gradient-${s.key}`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor={color} stopOpacity={0.3} />
          <stop offset="100%" stopColor={color} stopOpacity={0} />
        </linearGradient>
      )
    })

  const renderedSeries = series.map((s, i) => {
    const color = s.color || CHART_COLOR_PALETTE[i % CHART_COLOR_PALETTE.length]
    const isArea = s.type === 'area'

    if (isArea) {
      return (
        <Area
          key={s.key}
          type="monotone"
          dataKey={s.key}
          name={s.name}
          stackId={stacked ? 'stack' : undefined}
          stroke={color}
          fill={`url(#gradient-${s.key})`}
          strokeWidth={s.strokeWidth || 2}
          dot={s.dot !== false ? { r: 3, strokeWidth: 2, stroke: color, fill: '#fff' } : false}
          activeDot={{ r: 5, strokeWidth: 2, stroke: color, fill: '#fff' }}
          connectNulls
          animationDuration={animate ? animationDuration : 0}
          yAxisId={s.yAxisId || yAxisId}
        />
      )
    }

    return (
      <Line
        key={s.key}
        type="monotone"
        dataKey={s.key}
        name={s.name}
        stroke={color}
        strokeWidth={s.strokeWidth || 2}
        dot={s.dot !== false ? { r: 3, strokeWidth: 2, stroke: color, fill: '#fff' } : false}
        activeDot={{ r: 5, strokeWidth: 2, stroke: color, fill: '#fff' }}
        connectNulls
        animationDuration={animate ? animationDuration : 0}
        yAxisId={s.yAxisId || yAxisId}
        strokeDasharray={s.dashArray}
      />
    )
  })

  return (
    <div className={clsx('bg-white dark:bg-neutral-900 rounded-xl border border-neutral-200 dark:border-neutral-700', className)}>
      {(title || subtitle) && (
        <div className="p-5 border-b border-neutral-200 dark:border-neutral-700">
          {title && <h3 className="text-lg font-semibold text-neutral-900 dark:text-white">{title}</h3>}
          {subtitle && <p className="text-sm text-neutral-500 dark:text-neutral-400 mt-1">{subtitle}</p>}
        </div>
      )}
      <div className="p-5">
        <ChartContainer height={height - (title || subtitle ? 60 : 0)}>
          <RechartsLineChart
            data={data}
            margin={defaultChartProps.margin}
            defs={gradientDefs.length > 0 ? <defs>{gradientDefs}</defs> : undefined}
            {...props}
          >
            {showGrid && <CartesianGrid {...gridStyles} />}
            {referenceAreas.map((area, i) => (
              <ReferenceArea key={i} {...area} />
            ))}
            {referenceLines.map((line, i) => (
              <ReferenceLine key={i} {...line} />
            ))}
            {showXAxis && (
              <XAxis
                dataKey={xKey}
                tickFormatter={xAxisConfig.tickFormatter}
                interval={xAxisConfig.interval || 'preserveStartEnd'}
                tickCount={xAxisConfig.tickCount}
                {...axisStyles}
                {...xAxisConfig}
              />
            )}
            {showYAxis && (
              <>
                <YAxis
                  yAxisId="left"
                  tickFormatter={yAxisConfig.tickFormatter || formatters.number}
                  tickCount={yAxisConfig.tickCount || 5}
                  {...axisStyles}
                  {...yAxisConfig}
                />
                {series.some(s => s.yAxisId === 'right') && (
                  <YAxis
                    yAxisId="right"
                    orientation="right"
                    tickFormatter={yAxisConfig.rightTickFormatter || formatters.number}
                    tickCount={yAxisConfig.rightTickCount || 5}
                    {...axisStyles}
                    {...yAxisConfig.rightAxis}
                  />
                )}
              </>
            )}
            {showTooltip && <Tooltip content={defaultChartProps.tooltip.content} formatter={tooltipFormatter} />}
            {showLegend && <Legend wrapper={defaultChartProps.legend.wrapper} />}
            {renderedSeries}
          </RechartsLineChart>
        </ChartContainer>
      </div>
    </div>
  )
}

export default LineChart