import { useCallback } from 'react'
import { usePaginatedList, useMutation, useApi } from './useApi'

// Demand forecasts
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
  } = usePaginatedList('/forecasting/forecasts', {
    initialParams: params,
    initialPage: params.page || 1,
    initialPageSize: params.page_size || 20,
  })

  const generateMutation = useMutation('/forecasting/generate', { onSuccess: () => refresh() })

  const generate = useCallback(async (data) => generateMutation.create(data), [generateMutation])
  const generateAll = useCallback(async () => generateMutation.create({}), [generateMutation])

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
    generateAll,
    generating: generateMutation.loading,
  }
}

// Single forecast
export function useForecast(id, options = {}) {
  const { immediate = !!id } = options

  const {
    data: forecast,
    loading,
    error,
    execute: fetchForecast,
  } = useApi(`/forecasting/forecasts/${id}`, { immediate })

  const refresh = useCallback(() => {
    if (id) fetchForecast()
  }, [id, fetchForecast])

  return { forecast, loading, error, refresh }
}

// Stockout risk assessments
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
  } = usePaginatedList('/forecasting/stockout-risks', {
    initialParams: params,
    initialPage: params.page || 1,
    initialPageSize: params.page_size || 20,
  })

  const assessMutation = useMutation('/forecasting/assess-stockout-risks', { onSuccess: () => refresh() })
  const assessNetworkMutation = useMutation('/forecasting/assess-network-risks', { onSuccess: () => refresh() })

  const assess = useCallback(async (data) => assessMutation.create(data), [assessMutation])
  const assessNetwork = useCallback(async () => assessNetworkMutation.create({}), [assessNetworkMutation])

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
    assessNetwork,
    assessing: assessMutation.loading || assessNetworkMutation.loading,
  }
}

// Network risk summary
export function useNetworkRiskSummary(options = {}) {
  const { data: summary, loading, error, execute: fetchSummary } = useApi('/forecasting/network-summary', options)

  const refresh = useCallback(() => fetchSummary(), [fetchSummary])

  return { summary, loading, error, refresh }
}

// Critical shortages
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

// Forecast accuracy
export function useForecastAccuracy(params = {}) {
  const {
    data: accuracy = [],
    pagination,
    loading,
    error,
    fetchData,
    refresh,
    setPage,
    setPageSize,
    goToPage,
  } = usePaginatedList('/forecasting/accuracy', {
    initialParams: params,
    initialPage: params.page || 1,
    initialPageSize: params.page_size || 20,
  })

  return {
    accuracy,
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