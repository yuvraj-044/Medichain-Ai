import { api } from './api'

export const procurementService = {
  // Recommendations
  async getRecommendations(params = {}) {
    const response = await api.get('/procurement/recommendations', { params })
    return response.data.data
  },

  async generateRecommendations(data) {
    const response = await api.post('/procurement/generate', data)
    return response.data.data
  },

  // Purchase orders
  async listOrders(params = {}) {
    const response = await api.get('/procurement/orders', { params })
    return response.data.data
  },

  async getOrder(id) {
    const response = await api.get(`/procurement/orders/${id}`)
    return response.data.data
  },

  async createOrder(data) {
    const response = await api.post('/procurement/orders', data)
    return response.data.data
  },

  async updateOrder(id, data) {
    const response = await api.patch(`/procurement/orders/${id}`, data)
    return response.data.data
  },

  async approveOrder(id) {
    const response = await api.patch(`/procurement/orders/${id}/approve`, { status: 'approved' })
    return response.data.data
  },

  async cancelOrder(id) {
    const response = await api.patch(`/procurement/orders/${id}/cancel`, { status: 'cancelled' })
    return response.data.data
  },

  // Suppliers
  async listSuppliers(params = {}) {
    const response = await api.get('/procurement/suppliers', { params })
    return response.data.data
  },

  async getSupplier(id) {
    const response = await api.get(`/procurement/suppliers/${id}`)
    return response.data.data
  },

  async createSupplier(data) {
    const response = await api.post('/procurement/suppliers', data)
    return response.data.data
  },

  async updateSupplier(id, data) {
    const response = await api.patch(`/procurement/suppliers/${id}`, data)
    return response.data.data
  },

  async deleteSupplier(id) {
    const response = await api.delete(`/procurement/suppliers/${id}`)
    return response.data
  },

  // Statistics
  async getStats() {
    const response = await api.get('/procurement/stats')
    return response.data.data
  },

  // Supplier performance
  async getSupplierPerformance(params = {}) {
    const response = await api.get('/procurement/supplier-performance', { params })
    return response.data.data
  },
}