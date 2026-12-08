import {
  PieChart as RechartsPieChart,
  Pie,
  Cell,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from 'recharts'
import { CHART_COLOR_PALETTE, defaultChartProps, formatters } from './ChartWrapper'
import { clsx } from 'clsx'

export function PieChart({
  data = [],
  dataKey = 'value',
  nameKey = 'name',
  series = [], // For multiple pie series (donut)
  height = 300,
  className = '',
  title,
  subtitle,
  showLegend = true,
  showTooltip = true,
  tooltipFormatter,
  innerRadius = 60, // 0 for pie, >0 for donut
  outerRadius = 100,
  paddingAngle = 2,
  startAngle = 0,
  endAngle = 360,
  label = true,
  labelLine = true,
  animate = true,
  animationDuration = 800,
  ...props
}) {
  // Single series - use data directly
  const chartData = data.map((item, i) => ({
    ...item,
    fill: item.color || CHART_COLOR_PALETTE[i % CHART_COLOR_PALETTE.length],
  }))

  // Multiple series for donut chart
  const multipleSeries = series.length > 0

  const renderPie = (seriesData, index) => {
    const radius = innerRadius + (index * (outerRadius - innerRadius) / (multipleSeries ? series.length : 1))
    const innerR = innerRadius + (index * (outerRadius - innerRadius) / (multipleSeries ? series.length : 1))

    return (
      <Pie
        key={seriesData.key || index}
        data={seriesData.data || chartData}
        dataKey={seriesData.dataKey || dataKey}
        nameKey={seriesData.nameKey || nameKey}
        cx="50%"
        cy="50%"
        innerRadius={seriesData.innerRadius || (multipleSeries ? innerR : innerRadius)}
        outerRadius={seriesData.outerRadius || (multipleSeries ? radius : outerRadius)}
        paddingAngle={paddingAngle}
        startAngle={startAngle}
        endAngle={endAngle}
        label={label}
        labelLine={labelLine}
        labelFormatter={seriesData.labelFormatter}
        animationDuration={animate ? animationDuration : 0}
      >
        {(seriesData.data || chartData).map((entry, i) => (
          <Cell key={`cell-${index}-${i}`} fill={entry.fill} />
        ))}
      </Pie>
    )
  }

  const total = chartData.reduce((sum, item) => sum + (item[dataKey] || 0), 0)

  return (
    <div className={clsx('bg-white dark:bg-neutral-900 rounded-xl border border-neutral-200 dark:border-neutral-700', className)}>
      {(title || subtitle) && (
        <div className="p-5 border-b border-neutral-200 dark:border-neutral-700">
          {title && <h3 className="text-lg font-semibold text-neutral-900 dark:text-white">{title}</h3>}
          {subtitle && <p className="text-sm text-neutral-500 dark:text-neutral-400 mt-1">{subtitle}</p>}
        </div>
      )}
      <div className="p-5 flex flex-col items-center">
        <ResponsiveContainer width="100%" height={height - (title || subtitle ? 60 : 0)}>
          <RechartsPieChart {...props}>
            {showTooltip && <Tooltip content={defaultChartProps.tooltip.content} formatter={tooltipFormatter} />}
            {showLegend && <Legend wrapper={defaultChartProps.legend.wrapper} />}
            {multipleSeries
              ? series.map((s, i) => renderPie(s, i))
              : renderPie({ data: chartData }, 0)}
          </RechartsPieChart>
        </ResponsiveContainer>

        {/* Center label for donut */}
        {innerRadius > 0 && (
          <div className="absolute flex flex-col items-center justify-center pointer-events-none" style={{ transform: 'translate(-50%, -50%)', top: '50%', left: '50%' }}>
            <span className="text-2xl font-bold text-neutral-900 dark:text-white">
              {formatters.compact(total)}
            </span>
            <span className="text-xs text-neutral-500 dark:text-neutral-400">Total</span>
          </div>
        )}
      </div>
    </div>
  )
}

export default PieChart