import { useCallback } from 'react'
import { usePaginatedList, useMutation, useApi } from './useApi'
import { medicineService } from '../services/medicineService'

export function useMedicines(params = {}) {
  const {
    data: medicines = [],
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
  } = usePaginatedList('/medicines', {
    initialParams: params,
    initialPage: params.page || 1,
    initialPageSize: params.page_size || 10,
  })

  const createMutation = useMutation('/medicines', { onSuccess: () => refresh() })
  const updateMutation = useMutation('/medicines', { onSuccess: () => refresh() })
  const deleteMutation = useMutation('/medicines', { onSuccess: () => refresh() })

  const create = useCallback(async (data) => createMutation.create(data), [createMutation])
  const update = useCallback(async (id, data) => updateMutation.patch(data, { url: `/medicines/${id}` }), [updateMutation])
  const remove = useCallback(async (id) => deleteMutation.delete(`/medicines/${id}`), [deleteMutation])

  const getById = useCallback(async (id) => medicineService.get(id), [])

  return {
    medicines,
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
    getById,
    creating: createMutation.loading,
    updating: updateMutation.loading,
    deleting: deleteMutation.loading,
  }
}

export function useMedicine(id, options = {}) {
  const { immediate = !!id } = options

  const {
    data: medicine,
    loading,
    error,
    execute: fetchMedicine,
    reset,
  } = useApi(`/medicines/${id}`, { immediate })

  const refresh = useCallback(() => {
    if (id) fetchMedicine()
  }, [id, fetchMedicine])

  return { medicine, loading, error, refresh, reset }
}

// Medicine categories
export function useMedicineCategories(options = {}) {
  const { data: categories = [], loading, error, execute, refresh } = useApi('/medicines/categories', options)
  return { categories, loading, error, refresh: execute }
}

// Medicine network statistics
export function useMedicineNetworkStats(medicineId, options = {}) {
  const { immediate = !!medicineId } = options

  const {
    data: stats,
    loading,
    error,
    execute: fetchStats,
  } = useApi(`/medicines/${medicineId}/network-stats`, { immediate })

  const refresh = useCallback(() => {
    if (medicineId) fetchStats()
  }, [medicineId, fetchStats])

  return { stats, loading, error, refresh }
}