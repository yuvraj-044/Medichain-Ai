import { api } from './api'

const unwrap = (res) => res.data?.data ?? res.data

export const redistributionService = {
  async getRecommendations(params = {}) {
    const response = await api.get('/transfers/recommendations', { params })
    return response.data?.recommendations ?? unwrap(response)
  },
  async validateTransfer(data) {
    const response = await api.post('/transfers/validate', data)
    return unwrap(response)
  },
  async listTransfers(params = {}) {
    const response = await api.get('/transfers/', { params })
    return response.data?.data ?? response.data
  },
  async getTransfer(id) {
    const response = await api.get(`/transfers/${id}`)
    return unwrap(response)
  },
  async createProposal(data) {
    const response = await api.post('/transfers/', data)
    return unwrap(response)
  },
  async approveTransfer(id, notes = null) {
    const response = await api.post(`/transfers/${id}/approve`, { notes })
    return unwrap(response)
  },
  async rejectTransfer(id, reason) {
    const response = await api.post(`/transfers/${id}/reject`, { reason })
    return unwrap(response)
  },
  async dispatchTransfer(id, data = {}) {
    const response = await api.post(`/transfers/${id}/dispatch`, data)
    return unwrap(response)
  },
  async receiveTransfer(id, data) {
    const response = await api.post(`/transfers/${id}/receive`, data)
    return unwrap(response)
  },
  async cancelTransfer(id, reason = 'Cancelled by user') {
    const response = await api.post(`/transfers/${id}/cancel`, { reason })
    return unwrap(response)
  },
}
