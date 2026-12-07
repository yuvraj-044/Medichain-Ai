import { api, setAuthTokens, clearAuthTokens } from './api'

export const authService = {
  async login(email, password) {
    const response = await api.post('/auth/login', { email, password })
    const { access_token, user } = response.data.data
    setAuthTokens(access_token, null)
    return { user, access_token }
  },

  async logout() {
    try {
      await api.post('/auth/logout')
    } catch (error) {
      console.error('Logout error:', error)
    } finally {
      clearAuthTokens()
    }
  },

  async getCurrentUser() {
    const response = await api.get('/auth/me')
    return response.data.data
  },

  async refreshToken() {
    const response = await api.post('/auth/refresh')
    const { access_token } = response.data.data
    setAuthTokens(access_token, null)
    return access_token
  },
}