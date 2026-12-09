import { useCallback } from 'react'
import { usePaginatedList, useMutation, useApi } from './useApi'

export function useExpiringBatches(params = {}) {
  const {
    data: batches = [],
    pagination,
    loading,
    error,
    fetchData,
    refresh,
    setPage,
    setPageSize,
    goToPage,
  } = usePaginatedList('/expiry/batches/expiring', {
    initialParams: params,
    initialPage: params.page || 1,
    initialPageSize: params.page_size || 20,
  })

  const alertMutation = useMutation('/expiry/alerts/generate', { onSuccess: () => refresh() })
  const generateAlerts = useCallback(async (data = {}) => alertMutation.create(data), [alertMutation])

  return {
    batches,
    pagination,
    loading,
    error,
    refresh,
    fetchData,
    setPage,
    setPageSize,
    goToPage,
    generateAlerts,
    analyzing: alertMutation.loading,
  }
}

export function useHospitalExpiryAnalysis(hospitalId, options = {}) {
  const { immediate = !!hospitalId } = options
  const { data: analysis, loading, error, execute: fetchAnalysis } = useApi(
    hospitalId ? `/expiry/analysis/hospital/${hospitalId}` : null,
    { immediate }
  )
  const refresh = useCallback(() => { if (hospitalId) fetchAnalysis() }, [hospitalId, fetchAnalysis])
  return { analysis, loading, error, refresh }
}

export function useNetworkExpiryRisks(options = {}) {
  const { data: analysis, loading, error, execute: fetchAnalysis } = useApi('/expiry/analysis/network', {
    immediate: true,
    ...options,
  })
  const refresh = useCallback(() => fetchAnalysis(), [fetchAnalysis])
  return { analysis, risks: analysis?.batches_at_risk || [], loading, error, refresh }
}

export function useExpiryStats(hospitalId = null) {
  const endpoint = hospitalId ? `/expiry/analysis/hospital/${hospitalId}` : '/expiry/statistics'
  const { data: stats, loading, error, execute: fetchStats } = useApi(endpoint, { immediate: true })
  const refresh = useCallback(() => fetchStats(), [fetchStats])
  return { stats, loading, error, refresh }
}

export function useWasteReport(params = {}) {
  return useExpiringBatches({ ...params, within_days: params.within_days || 90 })
}
