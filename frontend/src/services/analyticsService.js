import { api } from './api'

export const analyticsService = {
  async getDashboard(params = {}) {
    const response = await api.get('/analytics/dashboard', { params })
    return response.data
  },
  async getNetworkOverview() {
    const response = await api.get('/analytics/network-overview')
    return response.data
  },
  async getConsumptionAnalytics(params = {}) {
    const response = await api.get('/analytics/consumption', { params })
    return response.data
  },
  async getInventoryAnalytics(params = {}) {
    const response = await api.get('/analytics/inventory', { params })
    return response.data
  },
  async getFinancialAnalytics(params = {}) {
    const response = await api.get('/analytics/financial', { params })
    return response.data
  },
  async exportCsv(config = { report_type: 'inventory', days: 30 }) {
    const response = await api.post('/analytics/export', config, { responseType: 'blob' })
    const url = window.URL.createObjectURL(new Blob([response.data]))
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', `medichain_${config.report_type || 'report'}.csv`)
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)
  },
}
