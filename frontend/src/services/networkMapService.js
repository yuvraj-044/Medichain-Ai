import { api } from './api'

export const networkMapService = {
  // Get hospitals with coordinates for map
  async getHospitalsForMap(params = {}) {
    const response = await api.get('/hospitals', { params: { ...params, include_coordinates: true } })
    return response.data.data
  },

  // Get transfers with hospital coordinates
  async getTransfersForMap(params = {}) {
    const response = await api.get('/redistribution/transfers', { params: { ...params, include_hospitals: true } })
    return response.data.data
  },

  // Get network connections
  async getNetworkConnections() {
    const response = await api.get('/analytics/network-connections')
    return response.data.data
  },

  // Get hospital routes
  async getRoutes(fromHospitalId, toHospitalId) {
    const response = await api.get(`/hospitals/${fromHospitalId}/routes/${toHospitalId}`)
    return response.data.data
  },
}