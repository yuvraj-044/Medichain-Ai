import { useState, useMemo, useEffect } from 'react'
import { clsx } from 'clsx'
import { Button } from './Button'
import { Input } from './Input'
import { Select } from './Select'
import { Badge } from './Badge'
import {
  ChevronUp,
  ChevronDown,
  ChevronsUpDown,
  Search,
  Filter,
  X,
  ChevronLeft,
  ChevronRight,
  MoreHorizontal,
} from 'lucide-react'

export function DataTable({
  columns = [],
  data = [],
  keyField = 'id',
  sortable = true,
  filterable = true,
  pagination = true,
  pageSize: initialPageSize = 10,
  pageSizeOptions = [10, 25, 50, 100],
  searchable = true,
  searchPlaceholder = 'Search...',
  searchFields = [],
  rowKey,
  onRowClick,
  selectionMode = 'none', // 'none' | 'single' | 'multiple'
  selectedRows = [],
  onSelectionChange,
  loading = false,
  emptyMessage = 'No data available',
  emptyIcon,
  className = '',
  striped = true,
  hoverable = true,
  showHeader = true,
  caption,
}) {
  const [currentPage, setCurrentPage] = useState(1)
  const [pageSize, setPageSize] = useState(initialPageSize)
  const [sortConfig, setSortConfig] = useState({ key: null, direction: 'asc' })
  const [searchTerm, setSearchTerm] = useState('')
  const [filters, setFilters] = useState({})

  // Derive searchFields from columns if not provided
  const effectiveSearchFields = searchFields.length > 0 ? searchFields : columns.map(c => c.key)

  // Filter data
  const filteredData = useMemo(() => {
    let result = [...data]

    // Search
    if (searchTerm) {
      const term = searchTerm.toLowerCase()
      result = result.filter(row =>
        effectiveSearchFields.some(field => {
          const value = getNestedValue(row, field)
          return value?.toString().toLowerCase().includes(term)
        })
      )
    }

    // Column filters
    Object.entries(filters).forEach(([key, value]) => {
      if (value !== '' && value !== null && value !== undefined) {
        result = result.filter(row => {
          const rowValue = getNestedValue(row, key)
          if (Array.isArray(value)) {
            return value.includes(rowValue)
          }
          return rowValue?.toString().toLowerCase().includes(value.toString().toLowerCase())
        })
      }
    })

    // Sort
    if (sortConfig.key) {
      result.sort((a, b) => {
        const aVal = getNestedValue(a, sortConfig.key)
        const bVal = getNestedValue(b, sortConfig.key)
        if (aVal === bVal) return 0
        const direction = sortConfig.direction === 'asc' ? 1 : -1
        return aVal > bVal ? direction : -direction
      })
    }

    return result
  }, [data, searchTerm, filters, sortConfig, effectiveSearchFields])

  // Pagination
  const paginatedData = useMemo(() => {
    if (!pagination) return filteredData
    const start = (currentPage - 1) * pageSize
    return filteredData.slice(start, start + pageSize)
  }, [filteredData, currentPage, pageSize, pagination])

  const totalPages = Math.ceil(filteredData.length / pageSize) || 1

  // Reset to first page when filters/search change
  useEffect(() => {
    setCurrentPage(1)
  }, [searchTerm, filters, data.length])

  const handleSort = (key) => {
    if (!sortable) return
    setSortConfig(prev => ({
      key,
      direction: prev.key === key && prev.direction === 'asc' ? 'desc' : 'asc',
    }))
  }

  const handleFilterChange = (key, value) => {
    setFilters(prev => ({ ...prev, [key]: value }))
  }

  const clearFilters = () => {
    setFilters({})
    setSearchTerm('')
  }

  const hasActiveFilters = Object.values(filters).some(v => v !== '' && v !== null && v !== undefined) || searchTerm

  const getRowKey = (row) => rowKey ? getNestedValue(row, rowKey) : row[keyField]

  const isSelected = (row) => selectedRows.includes(getRowKey(row))

  const handleRowClick = (row, e) => {
    if (selectionMode !== 'none' && !e.target.closest('button, a, input, select')) {
      const key = getRowKey(row)
      if (selectionMode === 'single') {
        onSelectionChange?.([key])
      } else {
        onSelectionChange?.(isSelected(row) ? selectedRows.filter(k => k !== key) : [...selectedRows, key])
      }
    }
    onRowClick?.(row)
  }

  const handleSelectAll = () => {
    if (selectedRows.length === paginatedData.length) {
      onSelectionChange?.([])
    } else {
      onSelectionChange?.(paginatedData.map(getRowKey))
    }
  }

  if (loading) {
    return (
      <div className={clsx('overflow-x-auto', className)}>
        <table className="w-full" role="grid">
          <thead>
            <tr>
              {columns.map(col => (
                <th key={col.key} className="px-4 py-3 text-left text-xs font-medium text-neutral-500 dark:text-neutral-400 uppercase tracking-wider">
                  <div className="h-4 w-3/4 animate-pulse bg-neutral-200 dark:bg-neutral-700 rounded" />
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {[...Array(5)].map((_, i) => (
              <tr key={i}>
                {columns.map(col => (
                  <td key={col.key} className="px-4 py-3">
                    <div className="h-4 w-full animate-pulse bg-neutral-200 dark:bg-neutral-700 rounded" />
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    )
  }

  return (
    <div className={clsx('overflow-x-auto', className)}>
      {(searchable || hasActiveFilters) && (
        <div className="mb-4 flex flex-col sm:flex-row gap-3 items-start sm:items-center justify-between">
          {searchable && (
            <div className="relative max-w-xs w-full sm:w-64">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-neutral-400" />
              <input
                type="text"
                placeholder={searchPlaceholder}
                value={searchTerm}
                onChange={e => setSearchTerm(e.target.value)}
                className="w-full pl-10 pr-4 py-2 text-sm border border-neutral-300 dark:border-neutral-600 rounded-lg bg-white dark:bg-neutral-800 focus:outline-none focus:ring-2 focus:ring-primary-500"
              />
            </div>
          )}
          {hasActiveFilters && (
            <Button variant="ghost" size="sm" onClick={clearFilters} leftIcon={<X className="w-4 h-4" />}>
              Clear Filters
            </Button>
          )}
        </div>
      )}

      <div className="rounded-xl border border-neutral-200 dark:border-neutral-700 overflow-hidden">
        <table className="w-full" role="grid">
          {caption && <caption className="sr-only">{caption}</caption>}

          {showHeader && (
            <thead className="bg-neutral-50 dark:bg-neutral-800/50">
              <tr>
                {selectionMode !== 'none' && (
                  <th className="px-4 py-3 text-center">
                    <input
                      type="checkbox"
                      checked={selectedRows.length === paginatedData.length && paginatedData.length > 0}
                      indeterminate={selectedRows.length > 0 && selectedRows.length < paginatedData.length}
                      onChange={handleSelectAll}
                      className="w-4 h-4 text-primary-600 border-neutral-300 rounded focus:ring-primary-500"
                      aria-label="Select all rows"
                    />
                  </th>
                )}
                {columns.map(column => (
                  <th
                    key={column.key}
                    className={clsx(
                      'px-4 py-3 text-left text-xs font-medium text-neutral-500 dark:text-neutral-400 uppercase tracking-wider',
                      column.align && `text-${column.align}`,
                      column.width && `w-[${column.width}]`,
                      sortable && column.sortable !== false && 'cursor-pointer hover:bg-neutral-100 dark:hover:bg-neutral-700 select-none'
                    )}
                    style={{ width: column.width }}
                    onClick={() => handleSort(column.key)}
                    aria-sort={sortConfig.key === column.key ? (sortConfig.direction === 'asc' ? 'ascending' : 'descending') : 'none'}
                  >
                    <div className="flex items-center gap-1">
                      <span>{column.header}</span>
                      {sortable && column.sortable !== false && sortConfig.key === column.key && (
                        sortConfig.direction === 'asc' ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />
                      )}
                      {sortable && column.sortable !== false && sortConfig.key !== column.key && (
                        <ChevronsUpDown className="w-4 h-4 text-neutral-300" />
                      )}
                    </div>
                  </th>
                ))}
                {columns.some(c => c.actions) && (
                  <th className="px-4 py-3 text-right text-xs font-medium text-neutral-500 dark:text-neutral-400 uppercase tracking-wider">
                    Actions
                  </th>
                )}
              </tr>
            </thead>
          )}

          <tbody className="divide-y divide-neutral-200 dark:divide-neutral-700 bg-white dark:bg-neutral-900">
            {paginatedData.length === 0 ? (
              <tr>
                <td colSpan={columns.length + (selectionMode !== 'none' ? 1 : 0) + (columns.some(c => c.actions) ? 1 : 0)} className="px-4 py-12 text-center">
                  {emptyIcon && <div className="mx-auto mb-3 text-neutral-300 dark:text-neutral-600">{emptyIcon}</div>}
                  <p className="text-neutral-500 dark:text-neutral-400">{emptyMessage}</p>
                </td>
              </tr>
            ) : (
              paginatedData.map((row, rowIndex) => (
                <tr
                  key={getRowKey(row)}
                  className={clsx(
                    striped && rowIndex % 2 === 1 && 'bg-neutral-50 dark:bg-neutral-800/50',
                    hoverable && 'hover:bg-primary-50/50 dark:hover:bg-primary-900/10',
                    onRowClick && 'cursor-pointer',
                    isSelected(row) && 'bg-primary-50 dark:bg-primary-900/20'
                  )}
                  onClick={e => handleRowClick(row, e)}
                >
                  {selectionMode !== 'none' && (
                    <td className="px-4 py-3 text-center">
                      <input
                        type="checkbox"
                        checked={isSelected(row)}
                        onChange={e => {
                          e.stopPropagation()
                          const key = getRowKey(row)
                          onSelectionChange?.(isSelected(row) ? selectedRows.filter(k => k !== key) : [...selectedRows, key])
                        }}
                        className="w-4 h-4 text-primary-600 border-neutral-300 rounded focus:ring-primary-500"
                      />
                    </td>
                  )}
                  {columns.map(column => (
                    <td key={column.key} className={clsx('px-4 py-3 text-sm text-neutral-700 dark:text-neutral-300', column.align && `text-${column.align}`)}>
                      {column.render
                        ? column.render(getNestedValue(row, column.key), row, rowIndex)
                        : getNestedValue(row, column.key) ?? '—'}
                    </td>
                  ))}
                  {columns.some(c => c.actions) && (
                    <td className="px-4 py-3 text-right">
                      <div className="flex items-center justify-end gap-1">
                        {columns.find(c => c.actions)?.actions?.map((action, i) => (
                          <button
                            key={i}
                            onClick={e => {
                              e.stopPropagation()
                              action.onClick(row, e)
                            }}
                            className={clsx(
                              'p-1.5 rounded-lg text-neutral-500 hover:text-neutral-700 hover:bg-neutral-100 dark:hover:bg-neutral-800 transition-colors',
                              action.variant === 'danger' && 'text-danger-500 hover:text-danger-700 hover:bg-danger-50'
                            )}
                            aria-label={action.label}
                            disabled={action.disabled?.(row)}
                          >
                            {action.icon}
                          </button>
                        ))}
                      </div>
                    </td>
                  )}
                </tr>
              ))
            )}
          </tbody>
        </table>

        {pagination && totalPages > 1 && (
          <div className="px-4 py-3 border-t border-neutral-200 dark:border-neutral-700 flex flex-col sm:flex-row items-center justify-between gap-3">
            <div className="text-sm text-neutral-500 dark:text-neutral-400">
              Showing {(currentPage - 1) * pageSize + 1} to {Math.min(currentPage * pageSize, filteredData.length)} of {filteredData.length} results
            </div>
            <div className="flex items-center gap-2">
              <Select
                value={pageSize}
                onChange={e => {
                  setPageSize(Number(e.target.value))
                  setCurrentPage(1)
                }}
                options={pageSizeOptions.map(size => ({ value: size, label: `${size} per page` }))}
                className="w-auto"
              />
              <div className="flex items-center gap-1">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setCurrentPage(1)}
                  disabled={currentPage === 1}
                  aria-label="First page"
                >
                  <ChevronLeft className="w-4 h-4" />
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setCurrentPage(p => Math.max(1, p - 1))}
                  disabled={currentPage === 1}
                  aria-label="Previous page"
                >
                  <ChevronLeft className="w-4 h-4" />
                </Button>
                <span className="px-3 text-sm text-neutral-700 dark:text-neutral-300">
                  Page {currentPage} of {totalPages}
                </span>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setCurrentPage(p => Math.min(totalPages, p + 1))}
                  disabled={currentPage === totalPages}
                  aria-label="Next page"
                >
                  <ChevronRight className="w-4 h-4" />
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setCurrentPage(totalPages)}
                  disabled={currentPage === totalPages}
                  aria-label="Last page"
                >
                  <ChevronRight className="w-4 h-4" />
                </Button>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}

// Helper to get nested object values (e.g., 'hospital.name')
function getNestedValue(obj, path) {
  if (!obj || !path) return obj
  return path.split('.').reduce((current, key) => current?.[key], obj)
}