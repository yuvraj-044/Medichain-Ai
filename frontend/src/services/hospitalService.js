import { api } from './api'

export const hospitalService = {
  async list(params = {}) {
    const response = await api.get('/hospitals', { params })
    return response.data.data
  },

  async get(id) {
    const response = await api.get(`/hospitals/${id}`)
    return response.data.data
  },

  async create(data) {
    const response = await api.post('/hospitals', data)
    return response.data.data
  },

  async update(id, data) {
    const response = await api.patch(`/hospitals/${id}`, data)
    return response.data.data
  },

  async delete(id) {
    const response = await api.delete(`/hospitals/${id}`)
    return response.data
  },
}