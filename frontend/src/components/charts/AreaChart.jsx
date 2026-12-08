import { LineChart } from './LineChart'

// AreaChart is a convenience wrapper around LineChart with area type default
export function AreaChart({
  series = [],
  ...props
}) {
  const areaSeries = series.map(s => ({ ...s, type: s.type || 'area' }))
  return <LineChart series={areaSeries} {...props} />
}

export default AreaChart