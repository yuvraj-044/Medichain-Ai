import { createContext, useContext, useState, useCallback, useEffect } from 'react'
import { authService } from '../services/authService'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)
  const [permissions, setPermissions] = useState([])

  const fetchUser = useCallback(async () => {
    try {
      const userData = await authService.getCurrentUser()
      setUser(userData)
      setPermissions(userData.permissions || [])
    } catch (error) {
      setUser(null)
      setPermissions([])
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    fetchUser()
  }, [fetchUser])

  const login = useCallback(async (email, password) => {
    const response = await authService.login(email, password)
    setUser(response.user)
    setPermissions(response.user.permissions || [])
    return response
  }, [])

  const logout = useCallback(async () => {
    await authService.logout()
    setUser(null)
    setPermissions([])
  }, [])

  const hasPermission = useCallback((permission) => {
    if (permissions.includes('*')) return true
    return permissions.includes(permission)
  }, [permissions])

  const value = {
    user,
    loading,
    permissions,
    login,
    logout,
    hasPermission,
    isAuthenticated: !!user,
    refetchUser: fetchUser,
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