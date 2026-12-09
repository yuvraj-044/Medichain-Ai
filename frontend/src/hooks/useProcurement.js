import { useCallback } from 'react'
import { usePaginatedList, useMutation, useApi } from './useApi'

export function useProcurementRecommendations(params = {}) {
  const { data: result, loading, error, execute: fetchRecs } = useApi('/procurement/recommendations', {
    immediate: true,
    params,
  })

  const generateMutation = useMutation('/procurement/recommendations', {
    onSuccess: () => fetchRecs(),
  })

  const recommendations = result?.recommendations || []
  const refresh = useCallback((overrideParams = {}) => fetchRecs(overrideParams), [fetchRecs])
  const generate = useCallback(async (data) => generateMutation.create(data), [generateMutation])

  return {
    result,
    recommendations,
    byUrgency: result?.by_urgency || {},
    totalEstimatedCost: result?.total_estimated_cost || 0,
    comparisons: result?.comparisons || [],
    loading,
    error,
    refresh,
    generate,
    generating: generateMutation.loading,
  }
}

export function usePurchaseOrders(params = {}) {
  const {
    data: orders = [],
    pagination,
    loading,
    error,
    fetchData,
    refresh,
    setPage,
    setPageSize,
    goToPage,
  } = usePaginatedList('/procurement/orders', {
    initialParams: params,
    initialPage: params.page || 1,
    initialPageSize: params.page_size || 20,
  })

  const createMutation = useMutation('/procurement/orders', { onSuccess: () => refresh() })
  const approveMutation = useMutation('/procurement/orders', { onSuccess: () => refresh() })
  const cancelMutation = useMutation('/procurement/orders', { onSuccess: () => refresh() })

  const create = useCallback(async (data) => createMutation.create(data), [createMutation])
  const approve = useCallback(async (id) => approveMutation.patch({}, { url: `/procurement/orders/${id}/approve` }), [approveMutation])
  const cancel = useCallback(async (id) => cancelMutation.patch({}, { url: `/procurement/orders/${id}/cancel` }), [cancelMutation])

  return {
    orders,
    pagination,
    loading,
    error,
    refresh,
    fetchData,
    setPage,
    setPageSize,
    goToPage,
    create,
    approve,
    cancel,
    creating: createMutation.loading,
    approving: approveMutation.loading,
    cancelling: cancelMutation.loading,
  }
}

export function useSuppliers(params = {}) {
  const {
    data: suppliers = [],
    pagination,
    loading,
    error,
    fetchData,
    refresh,
    setPage,
    setPageSize,
    goToPage,
  } = usePaginatedList('/procurement/suppliers', {
    initialParams: params,
    initialPage: params.page || 1,
    initialPageSize: params.page_size || 20,
  })

  const createMutation = useMutation('/procurement/suppliers', { onSuccess: () => refresh() })
  const create = useCallback(async (data) => createMutation.create(data), [createMutation])

  return {
    suppliers,
    pagination,
    loading,
    error,
    refresh,
    fetchData,
    setPage,
    setPageSize,
    goToPage,
    create,
    creating: createMutation.loading,
  }
}

export function useProcurementStats(options = {}) {
  const { data: stats, loading, error, execute: fetchStats } = useApi('/procurement/statistics', {
    immediate: true,
    ...options,
  })
  const refresh = useCallback(() => fetchStats(), [fetchStats])
  return { stats, loading, error, refresh }
}

export function useSupplierPerformance() {
  return useSuppliers()
}
