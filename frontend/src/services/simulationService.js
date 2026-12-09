import { api } from './api'

const unwrap = (res) => res.data?.data ?? res.data

export const simulationService = {
  async getPresets() {
    const response = await api.get('/simulations/presets')
    return unwrap(response)
  },
  async getPreset(presetId) {
    const response = await api.get(`/simulations/presets/${presetId}`)
    return unwrap(response)
  },
  async validateScenario(config) {
    const response = await api.post('/simulations/presets/validate', config)
    return unwrap(response)
  },
  async listScenarios(params = {}) {
    const response = await api.get('/simulations', { params })
    return response.data?.scenarios ?? unwrap(response)
  },
  async getScenario(id) {
    const response = await api.get(`/simulations/${id}`)
    return unwrap(response)
  },
  async createScenario(data) {
    const response = await api.post('/simulations', data)
    return unwrap(response)
  },
  async deleteScenario(id) {
    const response = await api.delete(`/simulations/${id}`)
    return response.data
  },
  async runScenario(id, options = {}) {
    const response = await api.post(`/simulations/${id}/run`, options)
    return unwrap(response)
  },
  async runPreset(presetId, options = {}) {
    const response = await api.post('/simulations/run-preset', { preset_id: presetId, ...options })
    return unwrap(response)
  },
  async resetScenario(id) {
    const response = await api.post(`/simulations/${id}/reset`)
    return unwrap(response)
  },
  async cancelScenario(id) {
    const response = await api.post(`/simulations/${id}/cancel`)
    return unwrap(response)
  },
  async getResults(id) {
    const response = await api.get(`/simulations/${id}/results`)
    return unwrap(response)
  },
  async getStatus(id) {
    const response = await api.get(`/simulations/${id}/status`)
    return unwrap(response)
  },
  async compareWithBaseline(id, baselineScenarioId = null) {
    const response = await api.post(`/simulations/${id}/compare`, { baseline_scenario_id: baselineScenarioId })
    return unwrap(response)
  },
  async compareMultipleRuns(scenarioIds, names = null) {
    const response = await api.post('/simulations/compare-runs', { scenario_ids: scenarioIds, names })
    return unwrap(response)
  },
}
