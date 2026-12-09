import {
  ComposedChart as RechartsComposedChart,
  Line,
  Area,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
  ReferenceLine,
  ReferenceArea,
} from 'recharts'
import { ChartContainer, CHART_COLOR_PALETTE, defaultChartProps, axisStyles, gridStyles, formatters } from './ChartWrapper'
import { clsx } from 'clsx'

export function LineChart({
  data = [],
  xKey = 'date',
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
  referenceLines = [],
  referenceAreas = [],
  yAxisId = 'left',
  stacked = false,
  connectNulls = true,
  ...props
}) {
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
          fill={color}
          fillOpacity={0.12}
          strokeWidth={s.strokeWidth || 2.25}
          dot={s.dot ? { r: 2.5, strokeWidth: 2, stroke: color, fill: '#FFFFFF' } : false}
          activeDot={{ r: 5, strokeWidth: 2, stroke: color, fill: '#FFFFFF' }}
          connectNulls={connectNulls}
          isAnimationActive={animate}
          animationDuration={animationDuration}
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
        strokeWidth={s.strokeWidth || 2.25}
        dot={s.dot !== false ? { r: 3, strokeWidth: 2, stroke: color, fill: '#FFFFFF' } : false}
        activeDot={{ r: 5, strokeWidth: 2, stroke: color, fill: '#FFFFFF' }}
        connectNulls={connectNulls}
        isAnimationActive={animate}
        animationDuration={animationDuration}
        yAxisId={s.yAxisId || yAxisId}
        strokeDasharray={s.dashArray}
      />
    )
  })

  return (
    <div className={clsx('w-full', className)}>
      {(title || subtitle) && (
        <div className="mb-3">
          {title && <h3 className="font-display text-base font-semibold text-[#221A1D]">{title}</h3>}
          {subtitle && <p className="text-xs text-[#5B5052] mt-0.5">{subtitle}</p>}
        </div>
      )}
      <ChartContainer height={height}>
        <RechartsComposedChart data={data} margin={defaultChartProps.margin} {...props}>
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
              {series.some((s) => s.yAxisId === 'right') && (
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
          {showLegend && <Legend content={defaultChartProps.legend.wrapper} />}
          {renderedSeries}
        </RechartsComposedChart>
      </ChartContainer>
    </div>
  )
}

export default LineChart
