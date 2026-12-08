import {
  BarChart as RechartsBarChart,
  Bar,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
  ResponsiveContainer,
  ReferenceLine,
  Cell,
} from 'recharts'
import { ChartContainer, CHART_COLOR_PALETTE, defaultChartProps, axisStyles, gridStyles, formatters } from './ChartWrapper'
import { clsx } from 'clsx'

export function BarChart({
  data = [],
  xKey = 'name',
  series = [], // [{ key, name, color, radius, maxBarSize, minPointSize }]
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
  layout = 'vertical', // 'vertical' | 'horizontal'
  stacked = false,
  barGap = 6,
  barCategoryGap = '20%',
  maxBarSize = 50,
  referenceLines = [],
  ...props
}) {
  const renderedSeries = series.map((s, i) => {
    const color = s.color || CHART_COLOR_PALETTE[i % CHART_COLOR_PALETTE.length]

    return (
      <Bar
        key={s.key}
        dataKey={s.key}
        name={s.name}
        stackId={stacked ? 'stack' : undefined}
        fill={color}
        radius={s.radius || [4, 4, 0, 0]}
        maxBarSize={s.maxBarSize || maxBarSize}
        minPointSize={s.minPointSize}
        animationDuration={animate ? animationDuration : 0}
        yAxisId={s.yAxisId || 'left'}
      >
        {s.gradient && (
          <Cell fill={`url(#gradient-${s.key})`} />
        )}
      </Bar>
    )
  })

  // Gradient defs for bars with gradient
  const gradientDefs = series
    .filter(s => s.gradient)
    .map((s, i) => (
      <defs key={s.key}>
        <linearGradient id={`gradient-${s.key}`} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor={s.color || CHART_COLOR_PALETTE[i % CHART_COLOR_PALETTE.length]} stopOpacity={1} />
          <stop offset="100%" stopColor={s.color || CHART_COLOR_PALETTE[i % CHART_COLOR_PALETTE.length]} stopOpacity={0.3} />
        </linearGradient>
      </defs>
    ))

  const isHorizontal = layout === 'horizontal'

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
          {gradientDefs}
          <RechartsBarChart
            data={data}
            layout={isHorizontal ? 'horizontal' : 'vertical'}
            margin={defaultChartProps.margin}
            barGap={barGap}
            barCategoryGap={barCategoryGap}
            {...props}
          >
            {showGrid && <CartesianGrid {...gridStyles} vertical={isHorizontal} />}
            {referenceLines.map((line, i) => (
              <ReferenceLine key={i} {...line} />
            ))}
            {showXAxis && (
              <XAxis
                dataKey={isHorizontal ? undefined : xKey}
                type={isHorizontal ? 'number' : 'category'}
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
                  type={isHorizontal ? 'category' : 'number'}
                  dataKey={isHorizontal ? xKey : undefined}
                  tickFormatter={yAxisConfig.tickFormatter || formatters.number}
                  tickCount={yAxisConfig.tickCount || 5}
                  {...axisStyles}
                  width={isHorizontal ? 120 : undefined}
                  {...yAxisConfig}
                />
                {series.some(s => s.yAxisId === 'right') && (
                  <YAxis
                    yAxisId="right"
                    orientation="right"
                    type={isHorizontal ? 'category' : 'number'}
                    dataKey={isHorizontal ? xKey : undefined}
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
          </RechartsBarChart>
        </ChartContainer>
      </div>
    </div>
  )
}

export default BarChart