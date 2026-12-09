import { useCallback } from 'react'
import { useApi } from './useApi'
import { analyticsService } from '../services/analyticsService'

export function useDashboardAnalytics(params = {}, options = {}) {
  const { data: analytics, loading, error, execute: fetchAnalytics } = useApi('/analytics/dashboard', {
    immediate: true,
    params,
    ...options,
  })
  const refresh = useCallback((p = {}) => fetchAnalytics(p), [fetchAnalytics])
  return { analytics, loading, error, refresh }
}

export function useNetworkOverview(options = {}) {
  const { data: overview, loading, error, execute: fetchOverview } = useApi('/analytics/network-overview', {
    immediate: true,
    ...options,
  })
  const refresh = useCallback(() => fetchOverview(), [fetchOverview])
  return { overview, loading, error, refresh }
}

export function useConsumptionAnalytics(params = {}) {
  const { data: analytics, loading, error, execute: fetchAnalytics } = useApi('/analytics/consumption', {
    immediate: true,
    params,
  })
  const refresh = useCallback((p = {}) => fetchAnalytics(p), [fetchAnalytics])
  return { analytics, data: analytics, loading, error, refresh }
}

export function useInventoryAnalytics(params = {}) {
  const { data: analytics, loading, error, execute: fetchAnalytics } = useApi('/analytics/inventory', {
    immediate: true,
    params,
  })
  const refresh = useCallback((p = {}) => fetchAnalytics(p), [fetchAnalytics])
  return { analytics, data: analytics, loading, error, refresh }
}

export function useFinancialAnalytics(params = {}) {
  const { data: analytics, loading, error, execute: fetchAnalytics } = useApi('/analytics/financial', {
    immediate: true,
    params,
  })
  const refresh = useCallback((p = {}) => fetchAnalytics(p), [fetchAnalytics])
  return { analytics, data: analytics, loading, error, refresh }
}

export function useExportData() {
  const exportData = useCallback(async (config) => analyticsService.exportCsv(config), [])
  return { exportData, loading: false, error: null }
}
