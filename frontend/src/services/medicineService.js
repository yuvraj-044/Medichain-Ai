import { api } from './api'

export const medicineService = {
  async list(params = {}) {
    const response = await api.get('/medicines', { params })
    return response.data.data
  },

  async get(id) {
    const response = await api.get(`/medicines/${id}`)
    return response.data.data
  },

  async create(data) {
    const response = await api.post('/medicines', data)
    return response.data.data
  },

  async update(id, data) {
    const response = await api.patch(`/medicines/${id}`, data)
    return response.data.data
  },

  async delete(id) {
    const response = await api.delete(`/medicines/${id}`)
    return response.data
  },
}