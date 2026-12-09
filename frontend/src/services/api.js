import axios from 'axios'
import { resolveStandaloneResponse } from '../data/standaloneAdapter'

// Relative base URL works through Vite dev proxy and same-origin Nginx in production.
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api/v1'
const STANDALONE_ONLY = import.meta.env.VITE_STANDALONE_MODE === 'true'

export const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  withCredentials: true,
  timeout: 30000,
})

export const getAccessToken = () =>
  localStorage.getItem('access_token') || sessionStorage.getItem('access_token')

export const setAuthTokens = (accessToken, user = null, persistent = true) => {
  const storage = persistent ? localStorage : sessionStorage
  const other = persistent ? sessionStorage : localStorage
  if (accessToken) {
    storage.setItem('access_token', accessToken)
    other.removeItem('access_token')
    api.defaults.headers.common.Authorization = `Bearer ${accessToken}`
  }
  if (user) {
    storage.setItem('user', JSON.stringify(user))
    other.removeItem('user')
  }
}

export const clearAuthTokens = () => {
  localStorage.removeItem('access_token')
  localStorage.removeItem('refresh_token')
  localStorage.removeItem('user')
  sessionStorage.removeItem('access_token')
  sessionStorage.removeItem('refresh_token')
  sessionStorage.removeItem('user')
  delete api.defaults.headers.common.Authorization
}

let isRefreshing = false
let failedQueue = []

const processQueue = (error, token = null) => {
  failedQueue.forEach((prom) => {
    if (error) {
      prom.reject(error)
    } else {
      prom.resolve(token)
    }
  })
  failedQueue = []
}

api.interceptors.request.use(
  (config) => {
    if (STANDALONE_ONLY) {
      config.adapter = async (cfg) => ({
        ...resolveStandaloneResponse(cfg),
        statusText: 'OK',
        headers: {},
        config: cfg,
      })
      return config
    }
    const accessToken = getAccessToken()
    if (accessToken) {
      config.headers.Authorization = `Bearer ${accessToken}`
    }
    return config
  },
  (error) => Promise.reject(error)
)

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config
    const url = originalRequest?.url || ''

    // Use standalone dataset ONLY when explicitly enabled via VITE_STANDALONE_MODE=true
    if (STANDALONE_ONLY && (!error.response || error.response.status >= 502)) {
      const fallback = resolveStandaloneResponse(originalRequest || {})
      return {
        ...fallback,
        statusText: 'OK (Standalone Mode)',
        headers: {},
        config: originalRequest,
      }
    }

    if (
      error.response?.status === 401 &&
      !originalRequest._retry &&
      !url.includes('/auth/login') &&
      !url.includes('/auth/refresh')
    ) {
      if (isRefreshing) {
        return new Promise((resolve, reject) => {
          failedQueue.push({ resolve, reject })
        })
          .then((token) => {
            originalRequest.headers.Authorization = `Bearer ${token}`
            return api(originalRequest)
          })
          .catch((err) => Promise.reject(err))
      }

      originalRequest._retry = true
      isRefreshing = true

      try {
        const response = await axios.post(
          `${API_BASE_URL}/auth/refresh`,
          {},
          { withCredentials: true }
        )

        const payload = response.data?.data || response.data
        const newAccessToken = payload?.access_token
        if (!newAccessToken) throw new Error('No access token in refresh response')

        const persistent = !!localStorage.getItem('access_token')
        setAuthTokens(newAccessToken, payload?.user, persistent)

        processQueue(null, newAccessToken)
        originalRequest.headers.Authorization = `Bearer ${newAccessToken}`
        return api(originalRequest)
      } catch (refreshError) {
        processQueue(refreshError, null)
        clearAuthTokens()
        if (window.location.pathname !== '/login') {
          window.location.href = '/login'
        }
        return Promise.reject(refreshError)
      } finally {
        isRefreshing = false
      }
    }

    return Promise.reject(error)
  }
)
