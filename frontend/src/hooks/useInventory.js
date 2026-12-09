import { useCallback } from 'react'
import { usePaginatedList, useMutation, useApi } from './useApi'
import { inventoryService } from '../services/inventoryService'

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
  const adjustMutation = useMutation('/inventory/adjust', { onSuccess: () => refresh() })
  const reserveMutation = useMutation('/inventory/reserve', { onSuccess: () => refresh() })

  const create = useCallback(async (data) => createMutation.create(data), [createMutation])
  const update = useCallback(async (id, data) => updateMutation.patch(data, { url: `/inventory/batches/${id}` }), [updateMutation])
  const remove = useCallback(async (id) => deleteMutation.delete(`/inventory/batches/${id}`), [deleteMutation])
  const adjust = useCallback(async (data) => adjustMutation.create(data), [adjustMutation])
  const reserve = useCallback(async (data) => reserveMutation.create(data), [reserveMutation])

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
    adjust,
    reserve,
    creating: createMutation.loading,
    updating: updateMutation.loading,
    deleting: deleteMutation.loading,
    adjusting: adjustMutation.loading,
  }
}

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
  } = usePaginatedList(hospitalId ? `/inventory/hospitals/${hospitalId}` : null, {
    initialParams: params,
    initialPage: params.page || 1,
    initialPageSize: params.page_size || 20,
    immediate: !!hospitalId,
  })

  const getBatches = useCallback(async (medicineId) => {
    return inventoryService.getHospitalInventory(hospitalId, { medicine_id: medicineId })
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
  } = usePaginatedList('/inventory', {
    initialParams: params,
    initialPage: params.page || 1,
    initialPageSize: params.page_size || 25,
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

export function useInventorySummary(hospitalId = null) {
  const endpoint = hospitalId ? `/hospitals/${hospitalId}/inventory-summary` : '/inventory/summary'
  const { data: summary, loading, error, execute: fetchSummary } = useApi(endpoint, { immediate: true })
  const refresh = useCallback(() => fetchSummary(), [fetchSummary])
  return { summary, loading, error, refresh }
}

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

export function useRecordConsumption() {
  const mutation = useMutation('/consumption')
  const consume = useCallback(async (data) => mutation.create(data), [mutation])
  return { consume, loading: mutation.loading, error: mutation.error }
}

export function useInventoryTransfer() {
  const mutation = useMutation('/transfers/')
  const transfer = useCallback(async (data) => mutation.create(data), [mutation])
  return { transfer, loading: mutation.loading, error: mutation.error }
}
