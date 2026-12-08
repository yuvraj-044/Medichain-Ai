import { api } from './api'

export const simulationService = {
  // Preset scenarios
  async getPresets() {
    const response = await api.get('/simulations/presets')
    return response.data.data
  },

  async getPreset(presetId) {
    const response = await api.get(`/simulations/presets/${presetId}`)
    return response.data.data
  },

  async validateScenario(config) {
    const response = await api.post('/simulations/presets/validate', config)
    return response.data.data
  },

  // Custom scenarios
  async listScenarios(params = {}) {
    const response = await api.get('/simulations', { params })
    return response.data.data
  },

  async getScenario(id) {
    const response = await api.get(`/simulations/${id}`)
    return response.data.data
  },

  async createScenario(data) {
    const response = await api.post('/simulations', data)
    return response.data.data
  },

  async deleteScenario(id) {
    const response = await api.delete(`/simulations/${id}`)
    return response.data
  },

  // Execution
  async runScenario(id, options = {}) {
    const response = await api.post(`/simulations/${id}/run`, options)
    return response.data.data
  },

  async runPreset(presetId, options = {}) {
    const response = await api.post('/simulations/run-preset', { preset_id: presetId, ...options })
    return response.data.data
  },

  async resetScenario(id) {
    const response = await api.post(`/simulations/${id}/reset`)
    return response.data.data
  },

  async cancelScenario(id) {
    const response = await api.post(`/simulations/${id}/cancel`)
    return response.data.data
  },

  // Results
  async getResults(id) {
    const response = await api.get(`/simulations/${id}/results`)
    return response.data.data
  },

  async getStatus(id) {
    const response = await api.get(`/simulations/${id}/status`)
    return response.data.data
  },

  // Comparison
  async compareWithBaseline(id, baselineScenarioId) {
    const response = await api.post(`/simulations/${id}/compare`, { baseline_scenario_id: baselineScenarioId })
    return response.data.data
  },

  async compareMultipleRuns(scenarioIds, names) {
    const response = await api.post('/simulations/compare-runs', { scenario_ids: scenarioIds, names })
    return response.data.data
  },
}