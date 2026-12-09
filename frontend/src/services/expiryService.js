import { api } from './api'

const unwrap = (res) => res.data?.data ?? res.data

export const expiryService = {
  async listExpiringBatches(params = {}) {
    const response = await api.get('/expiry/batches/expiring', { params })
    return response.data?.data ?? response.data
  },
  async listExpiredBatches(params = {}) {
    const response = await api.get('/expiry/batches/expired', { params })
    return response.data?.data ?? response.data
  },
  async getHospitalAnalysis(hospitalId, params = {}) {
    const response = await api.get(`/expiry/analysis/hospital/${hospitalId}`, { params })
    return unwrap(response)
  },
  async getNetworkAnalysis(params = {}) {
    const response = await api.get('/expiry/analysis/network', { params })
    return unwrap(response)
  },
  async getNetworkStats(params = {}) {
    const response = await api.get('/expiry/statistics', { params })
    return unwrap(response)
  },
  async getFefoOrder(hospitalId, medicineId) {
    const response = await api.get(`/expiry/fefo/hospital/${hospitalId}/medicine/${medicineId}`)
    return unwrap(response)
  },
  async getRedistributionCandidates(hospitalId) {
    const response = await api.get(`/expiry/redistribution/candidates/hospital/${hospitalId}`)
    return unwrap(response)
  },
  async generateAlerts(data = {}) {
    const response = await api.post('/expiry/alerts/generate', data)
    return unwrap(response)
  },
}
