import { api } from './api'

export const inventoryService = {
  // Batches
  async listBatches(params = {}) {
    const response = await api.get('/inventory/batches', { params })
    return response.data.data
  },

  async getBatch(id) {
    const response = await api.get(`/inventory/batches/${id}`)
    return response.data.data
  },

  async createBatch(data) {
    const response = await api.post('/inventory/batches', data)
    return response.data.data
  },

  async updateBatch(id, data) {
    const response = await api.patch(`/inventory/batches/${id}`, data)
    return response.data.data
  },

  async deleteBatch(id) {
    const response = await api.delete(`/inventory/batches/${id}`)
    return response.data
  },

  // Hospital inventory
  async getHospitalInventory(hospitalId, params = {}) {
    const response = await api.get(`/hospitals/${hospitalId}/inventory`, { params })
    return response.data.data
  },

  async getHospitalInventorySummary(hospitalId) {
    const response = await api.get(`/hospitals/${hospitalId}/inventory-summary`)
    return response.data.data
  },

  // Network inventory
  async getNetworkInventory(params = {}) {
    const response = await api.get('/inventory/network', { params })
    return response.data.data
  },

  async getNetworkInventorySummary() {
    const response = await api.get('/inventory/summary')
    return response.data.data
  },

  // Movements / Consumption
  async getMovements(params = {}) {
    const response = await api.get('/inventory/movements', { params })
    return response.data.data
  },

  async recordConsumption(data) {
    const response = await api.post('/inventory/consume', data)
    return response.data.data
  },

  // Transfers
  async createTransfer(data) {
    const response = await api.post('/inventory/transfer', data)
    return response.data.data
  },

  // Batch operations
  async getBatchesForMedicine(hospitalId, medicineId) {
    const response = await api.get(`/hospitals/${hospitalId}/inventory/${medicineId}/batches`)
    return response.data.data
  },
}