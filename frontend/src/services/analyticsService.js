import { api } from './api'

export const analyticsService = {
  // Dashboard
  async getDashboard() {
    const response = await api.get('/analytics/dashboard')
    return response.data.data
  },

  // Network overview
  async getNetworkOverview() {
    const response = await api.get('/analytics/network-overview')
    return response.data.data
  },

  // Consumption analytics
  async getConsumptionAnalytics(params = {}) {
    const response = await api.get('/analytics/consumption', { params })
    return response.data.data
  },

  // Inventory analytics
  async getInventoryAnalytics(params = {}) {
    const response = await api.get('/analytics/inventory', { params })
    return response.data.data
  },

  // Financial analytics
  async getFinancialAnalytics(params = {}) {
    const response = await api.get('/analytics/financial', { params })
    return response.data.data
  },

  // Custom report
  async generateReport(config) {
    const response = await api.post('/analytics/report', config)
    return response.data.data
  },

  // Export
  async exportData(config) {
    const response = await api.post('/analytics/export', config)
    return response.data
  },
}