import { api } from './api'

const unwrap = (res) => res.data?.data ?? res.data

export const procurementService = {
  async getRecommendations(params = {}) {
    const response = await api.get('/procurement/recommendations', { params })
    return unwrap(response)
  },
  async generateRecommendations(data) {
    const response = await api.post('/procurement/recommendations', data)
    return unwrap(response)
  },
  async getComparison(hospitalId, medicineId) {
    const response = await api.get(`/procurement/comparisons/${hospitalId}/${medicineId}`)
    return unwrap(response)
  },
  async listOrders(params = {}) {
    const response = await api.get('/procurement/orders', { params })
    return response.data?.data ?? response.data
  },
  async createOrder(data) {
    const response = await api.post('/procurement/orders', data)
    return unwrap(response)
  },
  async approveOrder(id) {
    const response = await api.patch(`/procurement/orders/${id}/approve`, {})
    return unwrap(response)
  },
  async cancelOrder(id) {
    const response = await api.patch(`/procurement/orders/${id}/cancel`, {})
    return unwrap(response)
  },
  async listSuppliers(params = {}) {
    const response = await api.get('/procurement/suppliers', { params })
    return response.data?.data ?? response.data
  },
  async createSupplier(data) {
    const response = await api.post('/procurement/suppliers', data)
    return unwrap(response)
  },
  async getStats(params = {}) {
    const response = await api.get('/procurement/statistics', { params })
    return unwrap(response)
  },
}
