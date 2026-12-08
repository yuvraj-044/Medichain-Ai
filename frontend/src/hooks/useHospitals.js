import { useCallback } from 'react'
import { usePaginatedList, useMutation, useApi } from './useApi'
import { hospitalService } from '../services/hospitalService'
import { networkMapService } from '../services/networkMapService'

export function useHospitals(params = {}) {
  const {
    data: hospitals = [],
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
  } = usePaginatedList('/hospitals', {
    initialParams: params,
    initialPage: params.page || 1,
    initialPageSize: params.page_size || 10,
  })

  // Create mutation
  const createMutation = useMutation('/hospitals', {
    onSuccess: () => refresh(),
  })

  // Update mutation
  const updateMutation = useMutation('/hospitals', {
    onSuccess: () => refresh(),
  })

  // Delete mutation
  const deleteMutation = useMutation('/hospitals', {
    onSuccess: () => refresh(),
  })

  const create = useCallback(async (data) => {
    return createMutation.create(data)
  }, [createMutation])

  const update = useCallback(async (id, data) => {
    return updateMutation.patch(data, { url: `/hospitals/${id}` })
  }, [updateMutation])

  const remove = useCallback(async (id) => {
    return deleteMutation.delete(`/hospitals/${id}`)
  }, [deleteMutation])

  const getById = useCallback(async (id) => {
    return hospitalService.get(id)
  }, [])

  return {
    hospitals,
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

// Single hospital hook
export function useHospital(id, options = {}) {
  const { immediate = !!id } = options

  const {
    data: hospital,
    loading,
    error,
    execute: fetchHospital,
    reset,
  } = useApi(`/hospitals/${id}`, {
    immediate,
    onSuccess: options.onSuccess,
    onError: options.onError,
  })

  const refresh = useCallback(() => {
    if (id) fetchHospital()
  }, [id, fetchHospital])

  return {
    hospital,
    loading,
    error,
    refresh,
    reset,
  }
}

// Hospital statistics hook
export function useHospitalStats(hospitalId, options = {}) {
  const { immediate = !!hospitalId } = options

  const {
    data: stats,
    loading,
    error,
    execute: fetchStats,
  } = useApi(`/hospitals/${hospitalId}/stats`, {
    immediate,
  })

  const refresh = useCallback(() => {
    if (hospitalId) fetchStats()
  }, [hospitalId, fetchStats])

  return {
    stats,
    loading,
    error,
    refresh,
  }
}

// Hospital inventory summary hook
export function useHospitalInventorySummary(hospitalId, options = {}) {
  const { immediate = !!hospitalId } = options

  const {
    data: summary,
    loading,
    error,
    execute: fetchSummary,
  } = useApi(`/hospitals/${hospitalId}/inventory-summary`, {
    immediate,
  })

  const refresh = useCallback(() => {
    if (hospitalId) fetchSummary()
  }, [hospitalId, fetchSummary])

  return {
    summary,
    loading,
    error,
    refresh,
  }
}

// Hospital map data hook - combines hospitals and transfers for map visualization
export function useHospitalMap(options = {}) {
  const { immediate = true } = options

  const {
    data: mapData,
    loading,
    error,
    execute: fetchMapData,
  } = useApi(async () => {
    const [hospitals, transfers] = await Promise.all([
      networkMapService.getHospitalsForMap(),
      networkMapService.getTransfersForMap(),
    ])
    return { hospitals, transfers }
  }, { immediate })

  const refresh = useCallback(() => {
    fetchMapData()
  }, [fetchMapData])

  return {
    mapData,
    loading,
    error,
    refresh,
  }
}