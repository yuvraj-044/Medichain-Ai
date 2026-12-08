import { useCallback } from 'react'
import { usePaginatedList, useMutation, useApi } from './useApi'

// Simulation scenarios
export function useSimulations(params = {}) {
  const {
    data: simulations = [],
    pagination,
    loading,
    error,
    fetchData,
    refresh,
    setPage,
    setPageSize,
    goToPage,
  } = usePaginatedList('/simulations', {
    initialParams: params,
    initialPage: params.page || 1,
    initialPageSize: params.page_size || 10,
  })

  const createMutation = useMutation('/simulations', { onSuccess: () => refresh() })
  const deleteMutation = useMutation('/simulations', { onSuccess: () => refresh() })
  const runMutation = useMutation('/simulations', { onSuccess: () => refresh() })
  const resetMutation = useMutation('/simulations', { onSuccess: () => refresh() })
  const cancelMutation = useMutation('/simulations', { onSuccess: () => refresh() })

  const create = useCallback(async (data) => createMutation.create(data), [createMutation])
  const remove = useCallback(async (id) => deleteMutation.delete(`/simulations/${id}`), [deleteMutation])
  const run = useCallback(async (id, options = {}) => runMutation.create(options, { url: `/simulations/${id}/run` }), [runMutation])
  const reset = useCallback(async (id) => resetMutation.create({}, { url: `/simulations/${id}/reset` }), [resetMutation])
  const cancel = useCallback(async (id) => cancelMutation.create({}, { url: `/simulations/${id}/cancel` }), [cancelMutation])

  return {
    simulations,
    pagination,
    loading,
    error,
    refresh,
    fetchData,
    setPage,
    setPageSize,
    goToPage,
    create,
    remove,
    run,
    reset,
    cancel,
    creating: createMutation.loading,
    deleting: deleteMutation.loading,
    running: runMutation.loading,
    resetting: resetMutation.loading,
    cancelling: cancelMutation.loading,
  }
}

// Single simulation
export function useSimulation(id, options = {}) {
  const { immediate = !!id } = options

  const {
    data: simulation,
    loading,
    error,
    execute: fetchSimulation,
  } = useApi(`/simulations/${id}`, { immediate })

  const refresh = useCallback(() => {
    if (id) fetchSimulation()
  }, [id, fetchSimulation])

  // Run simulation
  const runMutation = useMutation('/simulations', { onSuccess: () => refresh() })
  const run = useCallback(async (options = {}) => runMutation.create(options, { url: `/simulations/${id}/run` }), [id, runMutation])

  // Reset simulation
  const resetMutation = useMutation('/simulations', { onSuccess: () => refresh() })
  const reset = useCallback(async () => resetMutation.create({}, { url: `/simulations/${id}/reset` }), [id, resetMutation])

  // Cancel simulation
  const cancelMutation = useMutation('/simulations', { onSuccess: () => refresh() })
  const cancel = useCallback(async () => cancelMutation.create({}, { url: `/simulations/${id}/cancel` }), [id, cancelMutation])

  // Get results
  const { data: results, loading: resultsLoading, error: resultsError, execute: fetchResults } = useApi(`/simulations/${id}/results`, { immediate: false })
  const getResults = useCallback(async () => fetchResults(), [fetchResults])

  // Compare with baseline
  const compareMutation = useMutation('/simulations', { onSuccess: () => refresh() })
  const compare = useCallback(async (baselineId) => compareMutation.create({ baseline_scenario_id: baselineId }, { url: `/simulations/${id}/compare` }), [id, compareMutation])

  return {
    simulation,
    loading,
    error,
    refresh,
    run,
    reset,
    cancel,
    getResults,
    results,
    resultsLoading,
    resultsError,
    compare,
    comparing: compareMutation.loading,
    running: runMutation.loading,
    resetting: resetMutation.loading,
    cancelling: cancelMutation.loading,
  }
}

// Preset scenarios
export function usePresetScenarios(options = {}) {
  const { data: presets = [], loading, error, execute: fetchPresets } = useApi('/simulations/presets', {
    immediate: true,
    ...options,
  })

  const runPresetMutation = useMutation('/simulations/run-preset')

  const runPreset = useCallback(async (presetId, options = {}) => {
    return runPresetMutation.create({ preset_id: presetId, ...options })
  }, [runPresetMutation])

  return {
    presets,
    loading,
    error,
    refresh: fetchPresets,
    runPreset,
    running: runPresetMutation.loading,
  }
}

// Get preset details
export function usePresetScenario(presetId, options = {}) {
  const { immediate = !!presetId } = options

  const {
    data: preset,
    loading,
    error,
    execute: fetchPreset,
  } = useApi(`/simulations/presets/${presetId}`, { immediate })

  const refresh = useCallback(() => {
    if (presetId) fetchPreset()
  }, [presetId, fetchPreset])

  return { preset, loading, error, refresh }
}

// Validate scenario
export function useValidateScenario() {
  const mutation = useMutation('/simulations/presets/validate')

  const validate = useCallback(async (config) => mutation.create(config), [mutation])

  return {
    validate,
    loading: mutation.loading,
    error: mutation.error,
  }
}

// Compare simulations
export function useCompareSimulations() {
  const mutation = useMutation('/simulations/compare-runs')

  const compare = useCallback(async (scenarioIds, names) => mutation.create({ scenario_ids: scenarioIds, names }), [mutation])

  return {
    compare,
    loading: mutation.loading,
    error: mutation.error,
  }
}

// Simulation results
export function useSimulationResults(id, options = {}) {
  const { immediate = !!id } = options

  const {
    data: results,
    loading,
    error,
    execute: fetchResults,
  } = useApi(`/simulations/${id}/results`, { immediate })

  const refresh = useCallback(() => {
    if (id) fetchResults()
  }, [id, fetchResults])

  return { results, loading, error, refresh }
}

// Multi-run comparison
export function useMultiRunComparison(scenarioIds = [], options = {}) {
  const { immediate = scenarioIds.length > 0 } = options

  const {
    data: comparison,
    loading,
    error,
    execute: fetchComparison,
  } = useApi('/simulations/compare-runs', {
    immediate,
    params: { scenario_ids: scenarioIds.join(',') },
  })

  const refresh = useCallback(() => fetchComparison(), [fetchComparison])

  return { comparison, loading, error, refresh }
}

// Simulation status
export function useSimulationStatus(id, options = {}) {
  const { immediate = !!id, interval = 2000 } = options

  const {
    data: status,
    loading,
    error,
    execute: fetchStatus,
  } = useApi(`/simulations/${id}/status`, { immediate })

  // Poll for status updates
  const refresh = useCallback(() => {
    if (id) fetchStatus()
  }, [id, fetchStatus])

  return { status, loading, error, refresh }
}