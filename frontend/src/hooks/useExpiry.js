import { useCallback } from 'react'
import { usePaginatedList, useMutation, useApi } from './useApi'

// Expiring batches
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
  } = usePaginatedList('/expiry/batches', {
    initialParams: params,
    initialPage: params.page || 1,
    initialPageSize: params.page_size || 20,
  })

  const analyzeMutation = useMutation('/expiry/analyze', { onSuccess: () => refresh() })
  const networkAnalysisMutation = useMutation('/expiry/network-analysis', { onSuccess: () => refresh() })

  const analyze = useCallback(async (data) => analyzeMutation.create(data), [analyzeMutation])
  const analyzeNetwork = useCallback(async () => networkAnalysisMutation.create({}), [networkAnalysisMutation])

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
    analyze,
    analyzeNetwork,
    analyzing: analyzeMutation.loading || networkAnalysisMutation.loading,
  }
}

// Hospital expiry analysis
export function useHospitalExpiryAnalysis(hospitalId, options = {}) {
  const { immediate = !!hospitalId } = options

  const {
    data: analysis,
    loading,
    error,
    execute: fetchAnalysis,
  } = useApi(`/expiry/hospitals/${hospitalId}/analysis`, { immediate })

  const refresh = useCallback(() => {
    if (hospitalId) fetchAnalysis()
  }, [hospitalId, fetchAnalysis])

  return { analysis, loading, error, refresh }
}

// Network expiry risks
export function useNetworkExpiryRisks(params = {}) {
  const {
    data: risks = [],
    pagination,
    loading,
    error,
    fetchData,
    refresh,
    setPage,
    setPageSize,
    goToPage,
  } = usePaginatedList('/expiry/network-risks', {
    initialParams: params,
    initialPage: params.page || 1,
    initialPageSize: params.page_size || 20,
  })

  return {
    risks,
    pagination,
    loading,
    error,
    refresh,
    fetchData,
    setPage,
    setPageSize,
    goToPage,
  }
}

// Expiry statistics
export function useExpiryStats(hospitalId = null) {
  const endpoint = hospitalId ? `/expiry/hospitals/${hospitalId}/stats` : '/expiry/stats'

  const { data: stats, loading, error, execute: fetchStats } = useApi(endpoint, {
    immediate: !!hospitalId || true,
  })

  const refresh = useCallback(() => fetchStats(), [fetchStats])

  return { stats, loading, error, refresh }
}

// Waste report
export function useWasteReport(params = {}) {
  const {
    data: report = [],
    pagination,
    loading,
    error,
    fetchData,
    refresh,
    setPage,
    setPageSize,
    goToPage,
  } = usePaginatedList('/expiry/waste-report', {
    initialParams: params,
    initialPage: params.page || 1,
    initialPageSize: params.page_size || 20,
  })

  return {
    report,
    pagination,
    loading,
    error,
    refresh,
    fetchData,
    setPage,
    setPageSize,
    goToPage,
  }
}