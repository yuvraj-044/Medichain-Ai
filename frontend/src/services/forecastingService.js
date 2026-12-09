import { api } from './api'

const unwrap = (res) => res.data?.data ?? res.data

export const forecastingService = {
  async listForecasts(params = {}) {
    const response = await api.get('/forecasting/forecasts', { params })
    return response.data?.data ?? response.data
  },
  async generateForecast(data) {
    const response = await api.post('/forecasting/forecast', data)
    return unwrap(response)
  },
  async generateBatchForecast(data) {
    const response = await api.post('/forecasting/forecast/batch', data)
    return unwrap(response)
  },
  async listStockoutRisks(params = {}) {
    const response = await api.get('/forecasting/stockout-risks', { params })
    return response.data?.data ?? response.data
  },
  async assessStockoutRisk(data) {
    const response = await api.post('/forecasting/risk', data)
    return unwrap(response)
  },
  async getNetworkRiskSummary(params = {}) {
    const response = await api.get('/forecasting/network-summary', { params })
    return unwrap(response)
  },
  async getCriticalShortages(params = {}) {
    const response = await api.get('/forecasting/critical-shortages', { params })
    return response.data?.data ?? response.data
  },
  async compareModels(hospitalId, medicineId, horizonDays = 30) {
    const response = await api.get(`/forecasting/compare/${hospitalId}/${medicineId}`, {
      params: { horizon_days: horizonDays },
    })
    return unwrap(response)
  },
  async explainForecast(hospitalId, medicineId, horizonDays = 30, model = 'ensemble') {
    const response = await api.get(`/forecasting/explain/${hospitalId}/${medicineId}`, {
      params: { horizon_days: horizonDays, model },
    })
    return unwrap(response)
  },
}
