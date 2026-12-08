import { api } from './api'

export const redistributionService = {
  // Recommendations
  async getRecommendations(params = {}) {
    const response = await api.get('/redistribution/recommendations', { params })
    return response.data.data
  },

  async generateRecommendations(data) {
    const response = await api.post('/redistribution/generate', data)
    return response.data.data
  },

  async matchDonorsRecipients(data) {
    const response = await api.post('/redistribution/match', data)
    return response.data.data
  },

  // Donors
  async getEligibleDonors(params = {}) {
    const response = await api.get('/redistribution/donors', { params })
    return response.data.data
  },

  // Proposals
  async getProposals(params = {}) {
    const response = await api.get('/redistribution/proposals', { params })
    return response.data.data
  },

  async createProposal(data) {
    const response = await api.post('/redistribution/proposals', data)
    return response.data.data
  },

  async approveProposal(id) {
    const response = await api.patch(`/redistribution/proposals/${id}/approve`, { status: 'approved' })
    return response.data.data
  },

  async rejectProposal(id, reason) {
    const response = await api.patch(`/redistribution/proposals/${id}/reject`, { status: 'rejected', rejection_reason: reason })
    return response.data.data
  },

  async executeProposal(id) {
    const response = await api.patch(`/redistribution/proposals/${id}/execute`, { status: 'executed' })
    return response.data.data
  },

  // Active transfers
  async getActiveTransfers(params = {}) {
    const response = await api.get('/redistribution/transfers', { params })
    return response.data.data
  },

  async receiveTransfer(id, data) {
    const response = await api.patch(`/redistribution/transfers/${id}/receive`, data)
    return response.data.data
  },

  // History
  async getHistory(params = {}) {
    const response = await api.get('/redistribution/history', { params })
    return response.data.data
  },

  // Statistics
  async getStats() {
    const response = await api.get('/redistribution/stats')
    return response.data.data
  },
}