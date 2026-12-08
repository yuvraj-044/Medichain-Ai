import { api } from './api'

export const expiryService = {
  // Expiring batches
  async listExpiringBatches(params = {}) {
    const response = await api.get('/expiry/batches', { params })
    return response.data.data
  },

  // Hospital analysis
  async analyzeHospital(hospitalId) {
    const response = await api.post(`/expiry/hospitals/${hospitalId}/analysis`, {})
    return response.data.data
  },

  async getHospitalAnalysis(hospitalId) {
    const response = await api.get(`/expiry/hospitals/${hospitalId}/analysis`)
    return response.data.data
  },

  async getHospitalExpiryStats(hospitalId) {
    const response = await api.get(`/expiry/hospitals/${hospitalId}/stats`)
    return response.data.data
  },

  // Network analysis
  async getNetworkRisks(params = {}) {
    const response = await api.get('/expiry/network-risks', { params })
    return response.data.data
  },

  async analyzeNetwork() {
    const response = await api.post('/expiry/network-analysis', {})
    return response.data.data
  },

  async getNetworkStats() {
    const response = await api.get('/expiry/stats')
    return response.data.data
  },

  // Waste report
  async getWasteReport(params = {}) {
    const response = await api.get('/expiry/waste-report', { params })
    return response.data.data
  },
}