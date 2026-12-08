import { createContext, useContext, useState, useEffect, useCallback } from 'react'
import { api } from '../services/api'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)
  const [token, setToken] = useState(null)
  const [refreshToken, setRefreshToken] = useState(null)

  // Initialize auth state from localStorage
  useEffect(() => {
    const initAuth = async () => {
      const storedToken = localStorage.getItem('access_token')
      const storedRefreshToken = localStorage.getItem('refresh_token')
      const storedUser = localStorage.getItem('user')

      if (storedToken && storedUser) {
        try {
          setToken(storedToken)
          setRefreshToken(storedRefreshToken)
          setUser(JSON.parse(storedUser))

          // Validate token by fetching user profile
          api.defaults.headers.common['Authorization'] = `Bearer ${storedToken}`
          const response = await api.get('/auth/me')
          setUser(response.data)
          localStorage.setItem('user', JSON.stringify(response.data))
        } catch (err) {
          // Token invalid, clear storage
          clearAuth()
        }
      }
      setLoading(false)
    }

    initAuth()
  }, [])

  const clearAuth = useCallback(() => {
    setUser(null)
    setToken(null)
    setRefreshToken(null)
    localStorage.removeItem('access_token')
    localStorage.removeItem('refresh_token')
    localStorage.removeItem('user')
    delete api.defaults.headers.common['Authorization']
  }, [])

  const login = useCallback(async (email, password, rememberMe = false) => {
    const response = await api.post('/auth/login', { email, password })

    const { access_token, refresh_token, user: userData } = response.data

    setToken(access_token)
    setRefreshToken(refresh_token)
    setUser(userData)

    api.defaults.headers.common['Authorization'] = `Bearer ${access_token}`

    if (rememberMe) {
      localStorage.setItem('access_token', access_token)
      localStorage.setItem('refresh_token', refresh_token)
      localStorage.setItem('user', JSON.stringify(userData))
    } else {
      sessionStorage.setItem('access_token', access_token)
      sessionStorage.setItem('refresh_token', refresh_token)
      sessionStorage.setItem('user', JSON.stringify(userData))
    }

    return response.data
  }, [])

  const logout = useCallback(async () => {
    try {
      if (token) {
        await api.post('/auth/logout')
      }
    } catch (err) {
      console.error('Logout error:', err)
    } finally {
      clearAuth()
    }
  }, [token, clearAuth])

  const updateProfile = useCallback(async (updates) => {
    const response = await api.put('/auth/me', updates)
    const updatedUser = { ...user, ...response.data }
    setUser(updatedUser)

    const storage = localStorage.getItem('access_token') ? localStorage : sessionStorage
    storage.setItem('user', JSON.stringify(updatedUser))

    return response.data
  }, [user])

  const refreshAccessToken = useCallback(async () => {
    if (!refreshToken) return null

    try {
      const response = await api.post('/auth/refresh', { refresh_token: refreshToken })
      const { access_token: newAccessToken, refresh_token: newRefreshToken } = response.data

      setToken(newAccessToken)
      setRefreshToken(newRefreshToken)
      api.defaults.headers.common['Authorization'] = `Bearer ${newAccessToken}`

      const storage = localStorage.getItem('access_token') ? localStorage : sessionStorage
      storage.setItem('access_token', newAccessToken)
      storage.setItem('refresh_token', newRefreshToken)

      return newAccessToken
    } catch (err) {
      clearAuth()
      return null
    }
  }, [refreshToken, clearAuth])

  const value = {
    user,
    token,
    loading,
    isAuthenticated: !!user,
    login,
    logout,
    updateProfile,
    refreshAccessToken,
  }

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider')
  }
  return context
}