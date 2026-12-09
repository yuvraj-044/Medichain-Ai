import {
  BarChart as RechartsBarChart,
  Bar,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
  ReferenceLine,
} from 'recharts'
import { ChartContainer, CHART_COLOR_PALETTE, defaultChartProps, axisStyles, gridStyles, formatters } from './ChartWrapper'
import { clsx } from 'clsx'

export function BarChart({
  data = [],
  xKey = 'name',
  series = [],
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
  animate = false,
  animationDuration = 0,
  layout = 'vertical', // 'vertical' = column chart (Recharts horizontal), 'horizontal' = horizontal bar chart (Recharts vertical)
  stacked = false,
  barGap = 6,
  barCategoryGap = '22%',
  maxBarSize = 48,
  referenceLines = [],
  ...props
}) {
  const isHorizontalBars = layout === 'horizontal'

  const renderedSeries = series.map((s, i) => {
    const color = s.color || CHART_COLOR_PALETTE[i % CHART_COLOR_PALETTE.length]

    return (
      <Bar
        key={s.key}
        dataKey={s.key}
        name={s.name}
        stackId={stacked ? 'stack' : undefined}
        fill={color}
        radius={s.radius || (isHorizontalBars ? [0, 6, 6, 0] : [6, 6, 0, 0])}
        maxBarSize={s.maxBarSize || maxBarSize}
        minPointSize={s.minPointSize}
        isAnimationActive={animate}
        animationDuration={animationDuration}
        yAxisId={isHorizontalBars ? undefined : (s.yAxisId || 'left')}
      />
    )
  })

  return (
    <div className={clsx('w-full min-w-0', className)}>
      {(title || subtitle) && (
        <div className="mb-3">
          {title && <h3 className="font-display text-base font-semibold text-[#221A1D]">{title}</h3>}
          {subtitle && <p className="text-xs text-[#5B5052] mt-0.5">{subtitle}</p>}
        </div>
      )}
      <ChartContainer height={height}>
        <RechartsBarChart
          data={data}
          layout={isHorizontalBars ? 'vertical' : 'horizontal'}
          margin={isHorizontalBars ? { top: 10, right: 24, left: 16, bottom: 5 } : defaultChartProps.margin}
          barGap={barGap}
          barCategoryGap={barCategoryGap}
          {...props}
        >
          {showGrid && <CartesianGrid {...gridStyles} vertical={isHorizontalBars} horizontal={!isHorizontalBars} />}
          {referenceLines.map((line, i) => (
            <ReferenceLine key={i} {...line} />
          ))}
          {showXAxis && (
            <XAxis
              dataKey={isHorizontalBars ? undefined : xKey}
              type={isHorizontalBars ? 'number' : 'category'}
              tickFormatter={xAxisConfig.tickFormatter || (isHorizontalBars ? formatters.compact : undefined)}
              interval={xAxisConfig.interval ?? (isHorizontalBars ? undefined : 0)}
              angle={xAxisConfig.angle ?? 0}
              {...axisStyles}
              {...xAxisConfig}
            />
          )}
          {showYAxis && (
            <>
              <YAxis
                yAxisId={isHorizontalBars ? undefined : 'left'}
                type={isHorizontalBars ? 'category' : 'number'}
                dataKey={isHorizontalBars ? xKey : undefined}
                tickFormatter={yAxisConfig.tickFormatter || (isHorizontalBars ? undefined : formatters.compact)}
                tickCount={isHorizontalBars ? undefined : (yAxisConfig.tickCount || 5)}
                width={isHorizontalBars ? 140 : 52}
                {...axisStyles}
                {...yAxisConfig}
              />
              {!isHorizontalBars && series.some((s) => s.yAxisId === 'right') && (
                <YAxis
                  yAxisId="right"
                  orientation="right"
                  type="number"
                  tickFormatter={yAxisConfig.rightTickFormatter || formatters.compact}
                  tickCount={yAxisConfig.rightTickCount || 5}
                  {...axisStyles}
                  {...yAxisConfig.rightAxis}
                />
              )}
            </>
          )}
          {showTooltip && <Tooltip content={defaultChartProps.tooltip.content} formatter={tooltipFormatter} />}
          {showLegend && <Legend content={defaultChartProps.legend.wrapper} />}
          {renderedSeries}
        </RechartsBarChart>
      </ChartContainer>
    </div>
  )
}

export default BarChart
