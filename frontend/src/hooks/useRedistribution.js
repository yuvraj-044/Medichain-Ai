import { useCallback } from 'react'
import { usePaginatedList, useMutation, useApi } from './useApi'

// Transfer recommendations
export function useTransferRecommendations(params = {}) {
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
  } = usePaginatedList('/redistribution/recommendations', {
    initialParams: params,
    initialPage: params.page || 1,
    initialPageSize: params.page_size || 20,
  })

  const generateMutation = useMutation('/redistribution/generate', { onSuccess: () => refresh() })
  const matchMutation = useMutation('/redistribution/match', { onSuccess: () => refresh() })

  const generate = useCallback(async (data) => generateMutation.create(data), [generateMutation])
  const match = useCallback(async (data) => matchMutation.create(data), [matchMutation])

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
    match,
    generating: generateMutation.loading || matchMutation.loading,
  }
}

// Donor hospitals
export function useEligibleDonors(params = {}) {
  const {
    data: donors = [],
    pagination,
    loading,
    error,
    fetchData,
    refresh,
    setPage,
    setPageSize,
    goToPage,
  } = usePaginatedList('/redistribution/donors', {
    initialParams: params,
    initialPage: params.page || 1,
    initialPageSize: params.page_size || 20,
  })

  return {
    donors,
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

// Transfer proposals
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
  } = usePaginatedList('/redistribution/proposals', {
    initialParams: params,
    initialPage: params.page || 1,
    initialPageSize: params.page_size || 20,
  })

  const createMutation = useMutation('/redistribution/proposals', { onSuccess: () => refresh() })
  const approveMutation = useMutation('/redistribution/proposals', { onSuccess: () => refresh() })
  const rejectMutation = useMutation('/redistribution/proposals', { onSuccess: () => refresh() })
  const executeMutation = useMutation('/redistribution/proposals', { onSuccess: () => refresh() })

  const create = useCallback(async (data) => createMutation.create(data), [createMutation])
  const approve = useCallback(async (id) => approveMutation.patch({ status: 'approved' }, { url: `/redistribution/proposals/${id}/approve` }), [approveMutation])
  const reject = useCallback(async (id, reason) => rejectMutation.patch({ status: 'rejected', rejection_reason: reason }, { url: `/redistribution/proposals/${id}/reject` }), [rejectMutation])
  const execute = useCallback(async (id) => executeMutation.patch({ status: 'executed' }, { url: `/redistribution/proposals/${id}/execute` }), [executeMutation])

  return {
    proposals,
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
    execute,
    creating: createMutation.loading,
    approving: approveMutation.loading,
    rejecting: rejectMutation.loading,
    executing: executeMutation.loading,
  }
}

// Active transfers
export function useActiveTransfers(params = {}) {
  const {
    data: transfers = [],
    pagination,
    loading,
    error,
    fetchData,
    refresh,
    setPage,
    setPageSize,
    goToPage,
  } = usePaginatedList('/redistribution/transfers', {
    initialParams: params,
    initialPage: params.page || 1,
    initialPageSize: params.page_size || 20,
  })

  const receiveMutation = useMutation('/redistribution/transfers', { onSuccess: () => refresh() })

  const receive = useCallback(async (id, data) => receiveMutation.patch(data, { url: `/redistribution/transfers/${id}/receive` }), [receiveMutation])

  return {
    transfers,
    pagination,
    loading,
    error,
    refresh,
    fetchData,
    setPage,
    setPageSize,
    goToPage,
    receive,
    receiving: receiveMutation.loading,
  }
}

// Transfer history
export function useTransferHistory(params = {}) {
  const {
    data: history = [],
    pagination,
    loading,
    error,
    fetchData,
    refresh,
    setPage,
    setPageSize,
    goToPage,
  } = usePaginatedList('/redistribution/history', {
    initialParams: params,
    initialPage: params.page || 1,
    initialPageSize: params.page_size || 20,
  })

  return {
    history,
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

// Redistribution network statistics
export function useRedistributionStats(options = {}) {
  const { data: stats, loading, error, execute: fetchStats } = useApi('/redistribution/stats', options)

  const refresh = useCallback(() => fetchStats(), [fetchStats])

  return { stats, loading, error, refresh }
}