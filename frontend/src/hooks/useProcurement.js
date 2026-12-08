import { useCallback } from 'react'
import { usePaginatedList, useMutation, useApi } from './useApi'

// Procurement recommendations
export function useProcurementRecommendations(params = {}) {
  const {
    data: recommendations = [],
    pagination,
    loading,
    error,
    fetchData,
    refresh,
    setPage,
    setPageSize,
    goToPage,
  } = usePaginatedList('/procurement/recommendations', {
    initialParams: params,
    initialPage: params.page || 1,
    initialPageSize: params.page_size || 20,
  })

  const generateMutation = useMutation('/procurement/generate', { onSuccess: () => refresh() })

  const generate = useCallback(async (data) => generateMutation.create(data), [generateMutation])

  return {
    recommendations,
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

// Purchase orders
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
  const updateMutation = useMutation('/procurement/orders', { onSuccess: () => refresh() })
  const approveMutation = useMutation('/procurement/orders', { onSuccess: () => refresh() })
  const cancelMutation = useMutation('/procurement/orders', { onSuccess: () => refresh() })

  const create = useCallback(async (data) => createMutation.create(data), [createMutation])
  const update = useCallback(async (id, data) => updateMutation.patch(data, { url: `/procurement/orders/${id}` }), [updateMutation])
  const approve = useCallback(async (id) => approveMutation.patch({ status: 'approved' }, { url: `/procurement/orders/${id}/approve` }), [approveMutation])
  const cancel = useCallback(async (id) => cancelMutation.patch({ status: 'cancelled' }, { url: `/procurement/orders/${id}/cancel` }), [cancelMutation])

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
    update,
    approve,
    cancel,
    creating: createMutation.loading,
    updating: updateMutation.loading,
    approving: approveMutation.loading,
    cancelling: cancelMutation.loading,
  }
}

// Single purchase order
export function usePurchaseOrder(id, options = {}) {
  const { immediate = !!id } = options

  const {
    data: order,
    loading,
    error,
    execute: fetchOrder,
  } = useApi(`/procurement/orders/${id}`, { immediate })

  const refresh = useCallback(() => {
    if (id) fetchOrder()
  }, [id, fetchOrder])

  return { order, loading, error, refresh }
}

// Suppliers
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
  const updateMutation = useMutation('/procurement/suppliers', { onSuccess: () => refresh() })
  const deleteMutation = useMutation('/procurement/suppliers', { onSuccess: () => refresh() })

  const create = useCallback(async (data) => createMutation.create(data), [createMutation])
  const update = useCallback(async (id, data) => updateMutation.patch(data, { url: `/procurement/suppliers/${id}` }), [updateMutation])
  const remove = useCallback(async (id) => deleteMutation.delete(`/procurement/suppliers/${id}`), [deleteMutation])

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
    update,
    remove,
    creating: createMutation.loading,
    updating: updateMutation.loading,
    deleting: deleteMutation.loading,
  }
}

// Procurement statistics
export function useProcurementStats(options = {}) {
  const { data: stats, loading, error, execute: fetchStats } = useApi('/procurement/stats', options)

  const refresh = useCallback(() => fetchStats(), [fetchStats])

  return { stats, loading, error, refresh }
}

// Supplier performance
export function useSupplierPerformance(params = {}) {
  const {
    data: performance = [],
    pagination,
    loading,
    error,
    fetchData,
    refresh,
    setPage,
    setPageSize,
    goToPage,
  } = usePaginatedList('/procurement/supplier-performance', {
    initialParams: params,
    initialPage: params.page || 1,
    initialPageSize: params.page_size || 20,
  })

  return {
    performance,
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