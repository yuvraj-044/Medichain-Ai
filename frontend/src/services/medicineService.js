import { api } from './api'

const unwrap = (res) => res.data?.data ?? res.data

export const medicineService = {
  async list(params = {}) {
    const response = await api.get('/medicines', { params })
    return response.data?.data ?? response.data
  },
  async get(id) {
    const response = await api.get(`/medicines/${id}`)
    return unwrap(response)
  },
  async getCategories() {
    const response = await api.get('/medicines/categories')
    return response.data?.data ?? response.data
  },
  async getNetworkStats(id) {
    const response = await api.get(`/medicines/${id}/network-stats`)
    return unwrap(response)
  },
  async create(data) {
    const response = await api.post('/medicines', data)
    return unwrap(response)
  },
  async update(id, data) {
    const response = await api.patch(`/medicines/${id}`, data)
    return unwrap(response)
  },
  async delete(id) {
    const response = await api.delete(`/medicines/${id}`)
    return response.data
  },
}
