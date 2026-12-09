import { api } from './api'

export const aiAssistantService = {
  async getStatus() {
    const response = await api.get('/ai/assistant/status')
    return response.data
  },
  async ask(question, hospitalId = null, medicineId = null) {
    const response = await api.post('/ai/assistant/ask', {
      question,
      hospital_id: hospitalId || undefined,
      medicine_id: medicineId || undefined,
    })
    return response.data
  },
  async getSuggestions(params = {}) {
    const response = await api.get('/ai/assistant/suggestions', { params })
    return response.data?.data ?? response.data
  },
  async getShortageSummary(hospitalId = null) {
    const response = await api.post('/ai/assistant/shortage-summary', { hospital_id: hospitalId || undefined })
    return response.data
  },
  async getExpirySummary(hospitalId = null) {
    const response = await api.post('/ai/assistant/expiry-summary', { hospital_id: hospitalId || undefined })
    return response.data
  },
  async getTransferRecommendations() {
    const response = await api.post('/ai/assistant/transfer-recommendations', {})
    return response.data
  },
  async getProcurementRecommendations() {
    const response = await api.post('/ai/assistant/procurement-recommendations', {})
    return response.data
  },
}
