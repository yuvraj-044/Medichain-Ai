import { useCallback } from 'react'
import { useApi } from './useApi'

// Dashboard analytics
export function useDashboardAnalytics(options = {}) {
  const { data: analytics, loading, error, execute: fetchAnalytics } = useApi('/analytics/dashboard', {
    immediate: true,
    ...options,
  })

  const refresh = useCallback(() => fetchAnalytics(), [fetchAnalytics])

  return { analytics, loading, error, refresh }
}

// Network overview
export function useNetworkOverview(options = {}) {
  const { data: overview, loading, error, execute: fetchOverview } = useApi('/analytics/network-overview', {
    immediate: true,
    ...options,
  })

  const refresh = useCallback(() => fetchOverview(), [fetchOverview])

  return { overview, loading, error, refresh }
}

// Consumption analytics
export function useConsumptionAnalytics(params = {}) {
  const { data: analytics, loading, error, execute: fetchAnalytics } = useApi('/analytics/consumption', {
    immediate: true,
    params,
    ...params,
  })

  const refresh = useCallback(() => fetchAnalytics(params), [fetchAnalytics, params])

  return { analytics, loading, error, refresh }
}

// Inventory analytics
export function useInventoryAnalytics(params = {}) {
  const { data: analytics, loading, error, execute: fetchAnalytics } = useApi('/analytics/inventory', {
    immediate: true,
    params,
    ...params,
  })

  const refresh = useCallback(() => fetchAnalytics(params), [fetchAnalytics, params])

  return { analytics, loading, error, refresh }
}

// Financial analytics
export function useFinancialAnalytics(params = {}) {
  const { data: analytics, loading, error, execute: fetchAnalytics } = useApi('/analytics/financial', {
    immediate: true,
    params,
    ...params,
  })

  const refresh = useCallback(() => fetchAnalytics(params), [fetchAnalytics, params])

  return { analytics, loading, error, refresh }
}

// Custom report
export function useCustomReport(reportConfig, options = {}) {
  const { immediate = !!reportConfig } = options

  const {
    data: report,
    loading,
    error,
    execute: generateReport,
  } = useApi('/analytics/report', {
    immediate,
    params: reportConfig,
  })

  const refresh = useCallback(() => {
    if (reportConfig) generateReport(reportConfig)
  }, [reportConfig, generateReport])

  return { report, loading, error, refresh }
}

// Export data
export function useExportData() {
  const mutation = useMutation('/analytics/export')

  const exportData = useCallback(async (config) => mutation.create(config), [mutation])

  return {
    exportData,
    loading: mutation.loading,
    error: mutation.error,
  }
}