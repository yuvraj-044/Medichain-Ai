import { api } from './api'

export const networkMapService = {
  async getHospitalsForMap(params = {}) {
    const response = await api.get('/network-map/hospitals', { params })
    return response.data?.hospitals ?? response.data?.data ?? response.data
  },
  async getTransfersForMap(params = {}) {
    const response = await api.get('/network-map/transfers', { params })
    return response.data?.transfers ?? response.data?.data ?? response.data
  },
  async getDistanceMatrix(params = {}) {
    const response = await api.get('/network-map/distance-matrix', { params })
    return response.data
  },
}
