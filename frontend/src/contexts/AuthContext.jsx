import { createContext, useContext, useState, useEffect, useCallback } from 'react'
import { api, getAccessToken, setAuthTokens, clearAuthTokens } from '../services/api'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try {
      const raw = localStorage.getItem('user') || sessionStorage.getItem('user')
      return raw ? JSON.parse(raw) : null
    } catch {
      return null
    }
  })
  const [token, setToken] = useState(() => getAccessToken())
  const [loading, setLoading] = useState(true)

  const clearAuth = useCallback(() => {
    setUser(null)
    setToken(null)
    clearAuthTokens()
  }, [])

  useEffect(() => {
    const initAuth = async () => {
      const storedToken = getAccessToken()
      if (storedToken) {
        try {
          api.defaults.headers.common.Authorization = `Bearer ${storedToken}`
          const response = await api.get('/auth/me')
          const userData = response.data?.data || response.data
          setUser(userData)
          setToken(storedToken)
          const persistent = !!localStorage.getItem('access_token')
          setAuthTokens(storedToken, userData, persistent)
        } catch {
          clearAuth()
        }
      } else {
        clearAuth()
      }
      setLoading(false)
    }

    initAuth()
  }, [clearAuth])

  const login = useCallback(async (email, password, rememberMe = true) => {
    const response = await api.post('/auth/login', { email, password })
    const payload = response.data?.data || response.data
    const accessToken = payload.access_token
    const userData = payload.user

    setToken(accessToken)
    setUser(userData)
    setAuthTokens(accessToken, userData, rememberMe)

    return payload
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
    const userData = response.data?.data || response.data
    const updatedUser = { ...user, ...userData }
    setUser(updatedUser)
    const persistent = !!localStorage.getItem('access_token')
    setAuthTokens(token, updatedUser, persistent)
    return updatedUser
  }, [user, token])

  const value = {
    user,
    token,
    loading,
    isAuthenticated: !!user && !!token,
    login,
    logout,
    updateProfile,
  }

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider')
  }
  return context
}
