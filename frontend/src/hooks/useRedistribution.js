import { useCallback } from 'react'
import { usePaginatedList, useMutation, useApi } from './useApi'

export function useTransferRecommendations(params = {}) {
  const { data: rawData, loading, error, execute: fetchRecs } = useApi('/transfers/recommendations', {
    immediate: true,
    params,
  })

  const recommendations = rawData?.recommendations || (Array.isArray(rawData) ? rawData : [])
  const refresh = useCallback((overrideParams = {}) => fetchRecs(overrideParams), [fetchRecs])

  return {
    recommendations,
    total: rawData?.total ?? recommendations.length,
    loading,
    error,
    refresh,
  }
}

export function useEligibleDonors(params = {}) {
  return useTransferRecommendations(params)
}

export function useTransferProposals(params = {}) {
  const {
    data: proposals = [],
    pagination,
    loading,
    error,
    fetchData,
    refresh,
    setPage,
    setPageSize,
    goToPage,
  } = usePaginatedList('/transfers/', {
    initialParams: params,
    initialPage: params.page || 1,
    initialPageSize: params.page_size || 20,
  })

  const createMutation = useMutation('/transfers/', { onSuccess: () => refresh() })
  const actionMutation = useMutation('/transfers/', { onSuccess: () => refresh() })

  const create = useCallback(async (data) => createMutation.create(data), [createMutation])
  const approve = useCallback(async (id, notes = null) => actionMutation.post({ notes }, { url: `/transfers/${id}/approve` }), [actionMutation])
  const reject = useCallback(async (id, rejection_reason) => actionMutation.post({ rejection_reason }, { url: `/transfers/${id}/reject` }), [actionMutation])
  const dispatch = useCallback(async (id, data = {}) => actionMutation.post(data, { url: `/transfers/${id}/dispatch` }), [actionMutation])
  const receive = useCallback(async (id, data) => actionMutation.post(data, { url: `/transfers/${id}/receive` }), [actionMutation])
  const cancel = useCallback(async (id, reason = 'Cancelled') => actionMutation.post({ reason }, { url: `/transfers/${id}/cancel` }), [actionMutation])

  return {
    proposals,
    transfers: proposals,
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
    reject,
    dispatch,
    receive,
    cancel,
    creating: createMutation.loading,
    acting: actionMutation.loading,
  }
}

export function useActiveTransfers(params = {}) {
  return useTransferProposals(params)
}

export function useTransferHistory(params = {}) {
  return useTransferProposals({ ...params })
}

export function useRedistributionStats() {
  const { data: stats, loading, error, execute } = useApi('/analytics/dashboard', { immediate: true })
  return { stats, loading, error, refresh: execute }
}
