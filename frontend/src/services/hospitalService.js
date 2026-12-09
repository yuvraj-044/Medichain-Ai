import { api } from './api'

const unwrap = (res) => res.data?.data ?? res.data

export const hospitalService = {
  async list(params = {}) {
    const response = await api.get('/hospitals', { params })
    return response.data?.data ?? response.data
  },
  async get(id) {
    const response = await api.get(`/hospitals/${id}`)
    return unwrap(response)
  },
  async getStats(id) {
    const response = await api.get(`/hospitals/${id}/stats`)
    return unwrap(response)
  },
  async create(data) {
    const response = await api.post('/hospitals', data)
    return unwrap(response)
  },
  async update(id, data) {
    const response = await api.patch(`/hospitals/${id}`, data)
    return unwrap(response)
  },
  async delete(id) {
    const response = await api.delete(`/hospitals/${id}`)
    return response.data
  },
}
