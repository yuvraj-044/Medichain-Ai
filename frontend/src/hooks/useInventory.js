import { useCallback } from 'react'
import { usePaginatedList, useMutation, useApi } from './useApi'

// Inventory batches
export function useInventoryBatches(params = {}) {
  const {
    data: batches = [],
    pagination,
    loading,
    error,
    fetchData,
    setPage,
    setPageSize,
    refresh,
    goToPage,
    goToNextPage,
    goToPrevPage,
    goToFirstPage,
    goToLastPage,
  } = usePaginatedList('/inventory/batches', {
    initialParams: params,
    initialPage: params.page || 1,
    initialPageSize: params.page_size || 20,
  })

  const createMutation = useMutation('/inventory/batches', { onSuccess: () => refresh() })
  const updateMutation = useMutation('/inventory/batches', { onSuccess: () => refresh() })
  const deleteMutation = useMutation('/inventory/batches', { onSuccess: () => refresh() })

  const create = useCallback(async (data) => createMutation.create(data), [createMutation])
  const update = useCallback(async (id, data) => updateMutation.patch(data, { url: `/inventory/batches/${id}` }), [updateMutation])
  const remove = useCallback(async (id) => deleteMutation.delete(`/inventory/batches/${id}`), [deleteMutation])
  const consume = useCallback(async (id, quantity, departmentId) =>
    updateMutation.patch({ quantity: -quantity, department_id: departmentId }, { url: `/inventory/batches/${id}/consume` }),
    [updateMutation])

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
    goToNextPage,
    goToPrevPage,
    goToFirstPage,
    goToLastPage,
    create,
    update,
    remove,
    consume,
    creating: createMutation.loading,
    updating: updateMutation.loading,
    deleting: deleteMutation.loading,
  }
}

// Hospital inventory
export function useHospitalInventory(hospitalId, params = {}) {
  const {
    data: inventory = [],
    pagination,
    loading,
    error,
    fetchData,
    refresh,
    setPage,
    setPageSize,
    goToPage,
  } = usePaginatedList(`/hospitals/${hospitalId}/inventory`, {
    initialParams: params,
    initialPage: params.page || 1,
    initialPageSize: params.page_size || 20,
  })

  const getBatches = useCallback(async (medicineId) => {
    const response = await useApi(`/hospitals/${hospitalId}/inventory/${medicineId}/batches`, { immediate: false }).execute()
    return response
  }, [hospitalId])

  return {
    inventory,
    pagination,
    loading,
    error,
    refresh,
    fetchData,
    setPage,
    setPageSize,
    goToPage,
    getBatches,
  }
}

// Network inventory
export function useNetworkInventory(params = {}) {
  const {
    data: inventory = [],
    pagination,
    loading,
    error,
    fetchData,
    refresh,
    setPage,
    setPageSize,
    goToPage,
  } = usePaginatedList('/inventory/network', {
    initialParams: params,
    initialPage: params.page || 1,
    initialPageSize: params.page_size || 50,
  })

  return {
    inventory,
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

// Inventory summary
export function useInventorySummary(hospitalId = null) {
  const endpoint = hospitalId ? `/hospitals/${hospitalId}/inventory-summary` : '/inventory/summary'

  const { data: summary, loading, error, execute: fetchSummary } = useApi(endpoint, {
    immediate: !!hospitalId || true,
  })

  const refresh = useCallback(() => fetchSummary(), [fetchSummary])

  return { summary, loading, error, refresh }
}

// Stock movements / consumption
export function useStockMovements(params = {}) {
  const {
    data: movements = [],
    pagination,
    loading,
    error,
    fetchData,
    refresh,
    setPage,
    setPageSize,
    goToPage,
  } = usePaginatedList('/inventory/movements', {
    initialParams: params,
    initialPage: params.page || 1,
    initialPageSize: params.page_size || 20,
  })

  return {
    movements,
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

// Record consumption
export function useRecordConsumption() {
  const mutation = useMutation('/inventory/consume')

  const consume = useCallback(async (data) => mutation.create(data), [mutation])

  return {
    consume,
    loading: mutation.loading,
    error: mutation.error,
  }
}

// Transfer inventory between hospitals
export function useInventoryTransfer() {
  const mutation = useMutation('/inventory/transfer')

  const transfer = useCallback(async (data) => mutation.create(data), [mutation])

  return {
    transfer,
    loading: mutation.loading,
    error: mutation.error,
  }
}