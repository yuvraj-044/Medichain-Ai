import { useMemo, useRef, useEffect } from 'react'
import { clsx } from 'clsx'
import { formatters } from './ChartWrapper'

// Simple Sankey layout algorithm
function computeSankeyLayout(nodes, links, width, height, padding = 20, nodeWidth = 24, nodePadding = 16) {
  // Create node map
  const nodeMap = new Map(nodes.map((n, i) => [n.id, { ...n, index: i, sourceLinks: [], targetLinks: [] }]))

  // Assign links to nodes
  links.forEach(link => {
    const source = nodeMap.get(link.source)
    const target = nodeMap.get(link.target)
    if (source && target) {
      source.sourceLinks.push(link)
      target.targetLinks.push(link)
    }
  })

  // Compute node layers (topological sort)
  const layers = []
  const visited = new Set()
  const computeLayer = (nodeId, layer = 0) => {
    const node = nodeMap.get(nodeId)
    if (!node || visited.has(nodeId)) return
    visited.add(nodeId)
    while (layers.length <= layer) layers.push([])
    layers[layer].push(nodeId)
    node.sourceLinks.forEach(l => computeLayer(l.target, layer + 1))
  }

  // Find root nodes (no incoming links)
  const rootNodes = nodes.filter(n => !links.some(l => l.target === n.id))
  rootNodes.forEach(n => computeLayer(n.id))

  // Add any unvisited nodes
  nodes.forEach(n => {
    if (!visited.has(n.id)) computeLayer(n.id)
  })

  // Position nodes
  const layerCount = layers.length
  const layerWidth = (width - 2 * padding - nodeWidth) / Math.max(1, layerCount - 1)

  layers.forEach((layer, layerIndex) => {
    const totalHeight = layer.reduce((sum, id) => sum + (nodeMap.get(id)?.value || 1), 0)
    let y = padding + (height - 2 * padding - totalHeight - (layer.length - 1) * nodePadding) / 2

    layer.forEach(nodeId => {
      const node = nodeMap.get(nodeId)
      if (node) {
        node.x = padding + layerIndex * layerWidth
        node.y = y
        node.width = nodeWidth
        node.height = Math.max(8, (node.value || 1) / totalHeight * (height - 2 * padding - (layer.length - 1) * nodePadding))
        y += node.height + nodePadding
      }
    })
  })

  // Compute link paths
  const linkPaths = links.map(link => {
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
  }).filter(Boolean)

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
  colorScheme = 'default',
  showValues = true,
  valueFormatter,
  onNodeClick,
  onLinkClick,
  animate = true,
  ...props
}) {
  const svgRef = useRef(null)
  const containerRef = useRef(null)

  const layout = useMemo(() => {
    const width = containerRef.current?.clientWidth || 800
    return computeSankeyLayout(nodes, links, width, height, padding, nodeWidth, nodePadding)
  }, [nodes, links, height, padding, nodeWidth, nodePadding])

  const formatValue = valueFormatter || formatters.number

  // Node colors
  const getNodeColor = (node) => {
    if (node.color) return node.color
    const colors = ['#0d9488', '#0891b2', '#16a34a', '#ca8a04', '#dc2626', '#2563eb', '#9333ea']
    return colors[node.index % colors.length]
  }

  // Link colors (gradient from source to target)
  const getLinkGradient = (link, index) => {
    const sourceColor = getNodeColor(layout.nodes.find(n => n.id === link.source))
    const targetColor = getNodeColor(layout.nodes.find(n => n.id === link.target))
    return `url(#link-gradient-${index})`
  }

  return (
    <div className={clsx('bg-white dark:bg-neutral-900 rounded-xl border border-neutral-200 dark:border-neutral-700', className)}>
      {(title || subtitle) && (
        <div className="p-5 border-b border-neutral-200 dark:border-neutral-700">
          {title && <h3 className="text-lg font-semibold text-neutral-900 dark:text-white">{title}</h3>}
          {subtitle && <p className="text-sm text-neutral-500 dark:text-neutral-400 mt-1">{subtitle}</p>}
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
          <defs>
            {/* Link gradients */}
            {layout.links.map((link, index) => {
              const sourceNode = layout.nodes.find(n => n.id === link.source)
              const targetNode = layout.nodes.find(n => n.id === link.target)
              const sourceColor = getNodeColor(sourceNode)
              const targetColor = getNodeColor(targetNode)
              return (
                <linearGradient key={index} id={`link-gradient-${index}`} gradientUnits="userSpaceOnUse"
                  x1={link.sourceX} y1={link.sourceY} x2={link.targetX} y2={link.targetY}
                >
                  <stop offset="0%" stopColor={sourceColor} stopOpacity={0.6} />
                  <stop offset="100%" stopColor={targetColor} stopOpacity={0.6} />
                </linearGradient>
              )
            })}

            {/* Node gradients for depth */}
            {layout.nodes.map(node => (
              <linearGradient key={node.id} id={`node-gradient-${node.id}`} x1="0%" y1="0%" x2="100%" y2="0%">
                <stop offset="0%" stopColor={getNodeColor(node)} stopOpacity={1} />
                <stop offset="100%" stopColor={getNodeColor(node)} stopOpacity={0.7} />
              </linearGradient>
            ))}
          </defs>

          {/* Links */}
          <g className="sankey-links">
            {layout.links.map((link, index) => (
              <path
                key={link.source + '-' + link.target + '-' + index}
                d={link.path}
                stroke={getLinkGradient(link, index)}
                strokeWidth={Math.max(2, (link.value || 1) * 2)}
                fill="none"
                style={{
                  cursor: onLinkClick ? 'pointer' : 'default',
                  transition: animate ? 'stroke-width 0.2s, opacity 0.2s' : 'none',
                }}
                onMouseEnter={e => animate && (e.target.style.opacity = '0.8')}
                onMouseLeave={e => animate && (e.target.style.opacity = '1')}
                onClick={() => onLinkClick?.(link)}
              />
            ))}
          </g>

          {/* Nodes */}
          <g className="sankey-nodes">
            {layout.nodes.map(node => (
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
                  fill={`url(#node-gradient-${node.id})`}
                  rx={4}
                  ry={4}
                  style={{
                    transition: animate ? 'filter 0.2s' : 'none',
                  }}
                  onMouseEnter={e => animate && (e.target.style.filter = 'brightness(1.1)')}
                  onMouseLeave={e => animate && (e.target.style.filter = 'none')}
                />
                {showValues && node.value && (
                  <text
                    x={node.x + node.width / 2}
                    y={node.y + node.height / 2}
                    textAnchor="middle"
                    dominantBaseline="middle"
                    fill="white"
                    fontSize="11"
                    fontWeight="600"
                    fontFamily="Inter, sans-serif"
                    pointerEvents="none"
                  >
                    {formatValue(node.value)}
                  </text>
                )}
                {/* Node label */}
                <text
                  x={node.x + node.width + 8}
                  y={node.y + node.height / 2}
                  dominantBaseline="middle"
                  fill="#334155"
                  fontSize="12"
                  fontWeight="500"
                  fontFamily="Inter, sans-serif"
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