import { api } from './api'

const unwrap = (res) => res.data?.data ?? res.data

export const inventoryService = {
  async listBatches(params = {}) {
    const response = await api.get('/inventory/batches', { params })
    return response.data?.data ?? response.data
  },
  async getBatch(id) {
    const response = await api.get(`/inventory/batches/${id}`)
    return unwrap(response)
  },
  async createBatch(data) {
    const response = await api.post('/inventory/batches', data)
    return unwrap(response)
  },
  async updateBatch(id, data) {
    const response = await api.patch(`/inventory/batches/${id}`, data)
    return unwrap(response)
  },
  async deleteBatch(id) {
    const response = await api.delete(`/inventory/batches/${id}`)
    return response.data
  },
  async adjustStock(data) {
    const response = await api.post('/inventory/adjust', data)
    return unwrap(response)
  },
  async reserveStock(data) {
    const response = await api.post('/inventory/reserve', data)
    return unwrap(response)
  },
  async getHospitalInventory(hospitalId, params = {}) {
    const response = await api.get(`/inventory/hospitals/${hospitalId}`, { params })
    return response.data?.data ?? response.data
  },
  async getHospitalInventorySummary(hospitalId) {
    const response = await api.get(`/hospitals/${hospitalId}/inventory-summary`)
    return unwrap(response)
  },
  async getNetworkInventory(params = {}) {
    const response = await api.get('/inventory', { params })
    return response.data?.data ?? response.data
  },
  async getNetworkInventorySummary() {
    const response = await api.get('/inventory/summary')
    return unwrap(response)
  },
  async getMovements(params = {}) {
    const response = await api.get('/inventory/movements', { params })
    return response.data?.data ?? response.data
  },
  async recordConsumption(data) {
    const response = await api.post('/consumption', data)
    return unwrap(response)
  },
  async getConsumptionHistory(params = {}) {
    const response = await api.get('/consumption', { params })
    return response.data?.data ?? response.data
  },
  async importCsv(file) {
    const formData = new FormData()
    formData.append('file', file)
    const response = await api.post('/inventory/import-csv', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    return response.data
  },
  async exportCsv(params = {}) {
    const response = await api.get('/inventory/export-csv', {
      params,
      responseType: 'blob',
    })
    return response.data
  },
}
