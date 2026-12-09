import { useCallback } from 'react'
import { usePaginatedList, useMutation, useApi } from './useApi'

export function useForecasts(params = {}) {
  const {
    data: forecasts = [],
    pagination,
    loading,
    error,
    fetchData,
    refresh,
    setPage,
    setPageSize,
    goToPage,
  } = usePaginatedList(params.hospital_id ? '/forecasting/forecasts' : null, {
    initialParams: params,
    initialPage: params.page || 1,
    initialPageSize: params.page_size || 20,
    immediate: !!params.hospital_id,
  })

  const generateMutation = useMutation('/forecasting/forecast', { onSuccess: () => refresh() })
  const generate = useCallback(async (data) => generateMutation.create(data), [generateMutation])

  return {
    forecasts,
    pagination,
    loading,
    error,
    refresh,
    fetchData,
    setPage,
    setPageSize,
    goToPage,
    generate,
    generating: generateMutation.loading,
  }
}

export function useForecast(id, options = {}) {
  const { immediate = !!id } = options
  const { data: forecast, loading, error, execute: fetchForecast } = useApi(
    id ? `/forecasting/forecasts/${id}` : null,
    { immediate }
  )
  const refresh = useCallback(() => { if (id) fetchForecast() }, [id, fetchForecast])
  return { forecast, loading, error, refresh }
}

export function useStockoutRisks(params = {}) {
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
  } = usePaginatedList(params.hospital_id ? '/forecasting/stockout-risks' : null, {
    initialParams: params,
    initialPage: params.page || 1,
    initialPageSize: params.page_size || 20,
    immediate: !!params.hospital_id,
  })

  const assessMutation = useMutation('/forecasting/risk', { onSuccess: () => refresh() })
  const assess = useCallback(async (data) => assessMutation.create(data), [assessMutation])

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
    assess,
    assessing: assessMutation.loading,
  }
}

export function useNetworkRiskSummary(options = {}) {
  const { data: summary, loading, error, execute: fetchSummary } = useApi('/forecasting/network-summary', {
    immediate: true,
    ...options,
  })
  const refresh = useCallback(() => fetchSummary(), [fetchSummary])
  return { summary, loading, error, refresh }
}

export function useCriticalShortages(params = {}) {
  const {
    data: shortages = [],
    pagination,
    loading,
    error,
    fetchData,
    refresh,
    setPage,
    setPageSize,
    goToPage,
  } = usePaginatedList('/forecasting/critical-shortages', {
    initialParams: params,
    initialPage: params.page || 1,
    initialPageSize: params.page_size || 20,
  })

  return {
    shortages,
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

export function useForecastAccuracy() {
  return { accuracy: [], pagination: { page: 1, pageSize: 20, total: 0, totalPages: 0 }, loading: false, error: null, refresh: () => {} }
}
