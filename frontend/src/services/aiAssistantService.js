import { api } from './api'

export const aiAssistantService = {
  // Ask question
  async ask(question) {
    const response = await api.post('/ai/assistant/ask', { question })
    return response.data.data
  },

  // Suggestions
  async getSuggestions() {
    const response = await api.get('/ai/assistant/suggestions')
    return response.data.data
  },

  // Quick summaries
  async getShortageSummary() {
    const response = await api.post('/ai/assistant/shortage-summary', {})
    return response.data.data
  },

  async getExpirySummary() {
    const response = await api.post('/ai/assistant/expiry-summary', {})
    return response.data.data
  },

  async getTransferRecommendations() {
    const response = await api.post('/ai/assistant/transfer-recommendations', {})
    return response.data.data
  },

  async getProcurementRecommendations() {
    const response = await api.post('/ai/assistant/procurement-recommendations', {})
    return response.data.data
  },
}