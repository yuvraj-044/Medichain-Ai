import { useMemo, useRef } from 'react'
import { clsx } from 'clsx'
import { CHART_COLOR_PALETTE, formatters } from './ChartWrapper'

function computeSankeyLayout(nodes, links, width, height, padding = 20, nodeWidth = 24, nodePadding = 16) {
  const nodeMap = new Map(nodes.map((n, i) => [n.id, { ...n, index: i, sourceLinks: [], targetLinks: [] }]))

  links.forEach((link) => {
    const source = nodeMap.get(link.source)
    const target = nodeMap.get(link.target)
    if (source && target) {
      source.sourceLinks.push(link)
      target.targetLinks.push(link)
    }
  })

  const layers = []
  const visited = new Set()
  const computeLayer = (nodeId, layer = 0) => {
    const node = nodeMap.get(nodeId)
    if (!node || visited.has(nodeId)) return
    visited.add(nodeId)
    while (layers.length <= layer) layers.push([])
    layers[layer].push(nodeId)
    node.sourceLinks.forEach((l) => computeLayer(l.target, layer + 1))
  }

  const rootNodes = nodes.filter((n) => !links.some((l) => l.target === n.id))
  rootNodes.forEach((n) => computeLayer(n.id))
  nodes.forEach((n) => {
    if (!visited.has(n.id)) computeLayer(n.id)
  })

  const layerCount = layers.length
  const layerWidth = (width - 2 * padding - nodeWidth) / Math.max(1, layerCount - 1)

  layers.forEach((layer, layerIndex) => {
    const totalHeight = layer.reduce((sum, id) => sum + (nodeMap.get(id)?.value || 1), 0)
    let y = padding + (height - 2 * padding - totalHeight - (layer.length - 1) * nodePadding) / 2

    layer.forEach((nodeId) => {
      const node = nodeMap.get(nodeId)
      if (node) {
        node.x = padding + layerIndex * layerWidth
        node.y = y
        node.width = nodeWidth
        node.height = Math.max(12, ((node.value || 1) / totalHeight) * (height - 2 * padding - (layer.length - 1) * nodePadding))
        y += node.height + nodePadding
      }
    })
  })

  const linkPaths = links
    .map((link) => {
      const source = nodeMap.get(link.source)
      const target = nodeMap.get(link.target)
      if (!source || !target) return null

      const sourceY = source.y + source.height / 2
      const targetY = target.y + target.height / 2
      const sourceX = source.x + source.width
      const targetX = target.x
      const midX = (sourceX + targetX) / 2

      return {
        ...link,
        path: `M ${sourceX} ${sourceY} C ${midX} ${sourceY}, ${midX} ${targetY}, ${targetX} ${targetY}`,
        sourceX,
        sourceY,
        targetX,
        targetY,
      }
    })
    .filter(Boolean)

  return {
    nodes: Array.from(nodeMap.values()),
    links: linkPaths,
  }
}

export function SankeyChart({
  nodes = [],
  links = [],
  height = 400,
  className = '',
  title,
  subtitle,
  nodeWidth = 24,
  nodePadding = 16,
  padding = 40,
  showValues = true,
  valueFormatter,
  onNodeClick,
  onLinkClick,
}) {
  const svgRef = useRef(null)
  const containerRef = useRef(null)

  const layout = useMemo(() => {
    const width = containerRef.current?.clientWidth || 800
    return computeSankeyLayout(nodes, links, width, height, padding, nodeWidth, nodePadding)
  }, [nodes, links, height, padding, nodeWidth, nodePadding])

  const formatValue = valueFormatter || formatters.number

  const getNodeColor = (node) => {
    if (node?.color) return node.color
    return CHART_COLOR_PALETTE[(node?.index || 0) % CHART_COLOR_PALETTE.length]
  }

  return (
    <div className={clsx('bg-white rounded-2xl border border-[#E4D9CB] shadow-sm', className)}>
      {(title || subtitle) && (
        <div className="p-5 border-b border-[#E4D9CB]">
          {title && <h3 className="font-display text-lg font-semibold text-[#221A1D]">{title}</h3>}
          {subtitle && <p className="text-sm text-[#5B5052] mt-1">{subtitle}</p>}
        </div>
      )}
      <div className="p-5" ref={containerRef}>
        <svg
          ref={svgRef}
          width="100%"
          height={height}
          viewBox={`0 0 ${containerRef.current?.clientWidth || 800} ${height}`}
          preserveAspectRatio="none"
          style={{ maxWidth: '100%', overflow: 'visible' }}
        >
          {/* Solid Flat Links (No Gradients) */}
          <g className="sankey-links">
            {layout.links.map((link, index) => {
              const sourceNode = layout.nodes.find((n) => n.id === link.source)
              return (
                <path
                  key={`${link.source}-${link.target}-${index}`}
                  d={link.path}
                  stroke={getNodeColor(sourceNode)}
                  strokeOpacity={0.35}
                  strokeWidth={Math.max(2, (link.value || 1) * 2)}
                  fill="none"
                  style={{ cursor: onLinkClick ? 'pointer' : 'default' }}
                  onClick={() => onLinkClick?.(link)}
                />
              )
            })}
          </g>

          {/* Solid Editorial Nodes */}
          <g className="sankey-nodes">
            {layout.nodes.map((node) => (
              <g
                key={node.id}
                onClick={() => onNodeClick?.(node)}
                style={{ cursor: onNodeClick ? 'pointer' : 'default' }}
              >
                <rect
                  x={node.x}
                  y={node.y}
                  width={node.width}
                  height={node.height}
                  fill={getNodeColor(node)}
                  rx={6}
                  ry={6}
                />
                {showValues && node.value && (
                  <text
                    x={node.x + node.width / 2}
                    y={node.y + node.height / 2}
                    textAnchor="middle"
                    dominantBaseline="middle"
                    fill="#FFFFFF"
                    fontSize="11"
                    fontWeight="600"
                    fontFamily="DM Sans, sans-serif"
                    pointerEvents="none"
                  >
                    {formatValue(node.value)}
                  </text>
                )}
                <text
                  x={node.x + node.width + 8}
                  y={node.y + node.height / 2}
                  dominantBaseline="middle"
                  fill="#221A1D"
                  fontSize="12"
                  fontWeight="500"
                  fontFamily="DM Sans, sans-serif"
                  pointerEvents="none"
                  style={{ userSelect: 'none' }}
                >
                  {node.name}
                </text>
              </g>
            ))}
          </g>
        </svg>
      </div>
    </div>
  )
}

export default SankeyChart
