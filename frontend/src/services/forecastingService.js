import { api } from './api'

export const forecastingService = {
  // Forecasts
  async listForecasts(params = {}) {
    const response = await api.get('/forecasting/forecasts', { params })
    return response.data.data
  },

  async getForecast(id) {
    const response = await api.get(`/forecasting/forecasts/${id}`)
    return response.data.data
  },

  async generateForecast(data) {
    const response = await api.post('/forecasting/generate', data)
    return response.data.data
  },

  async generateAllForecasts() {
    const response = await api.post('/forecasting/generate', {})
    return response.data.data
  },

  // Stockout risks
  async listStockoutRisks(params = {}) {
    const response = await api.get('/forecasting/stockout-risks', { params })
    return response.data.data
  },

  async assessStockoutRisks(data) {
    const response = await api.post('/forecasting/assess-stockout-risks', data)
    return response.data.data
  },

  async assessNetworkRisks() {
    const response = await api.post('/forecasting/assess-network-risks', {})
    return response.data.data
  },

  // Network summary
  async getNetworkRiskSummary() {
    const response = await api.get('/forecasting/network-summary')
    return response.data.data
  },

  // Critical shortages
  async getCriticalShortages(params = {}) {
    const response = await api.get('/forecasting/critical-shortages', { params })
    return response.data.data
  },

  // Accuracy
  async getForecastAccuracy(params = {}) {
    const response = await api.get('/forecasting/accuracy', { params })
    return response.data.data
  },
}