import { createContext, useContext, useCallback } from 'react'
import toast from 'react-hot-toast'

const NotificationContext = createContext(null)

export function NotificationProvider({ children }) {
  const notify = useCallback((message, options = {}) => {
    return toast(message, options)
  }, [])

  const success = useCallback((message, options = {}) => {
    return toast.success(message, options)
  }, [])

  const error = useCallback((message, options = {}) => {
    return toast.error(message, options)
  }, [])

  const warning = useCallback((message, options = {}) => {
    return toast(message, {
      icon: '⚠️',
      style: {
        background: 'var(--color-warning-50)',
        color: 'var(--color-warning-700)',
        border: '1px solid var(--color-warning-200)',
      },
      ...options,
    })
  }, [])

  const info = useCallback((message, options = {}) => {
    return toast(message, {
      icon: 'ℹ️',
      style: {
        background: 'var(--color-info-50)',
        color: 'var(--color-info-700)',
        border: '1px solid var(--color-info-200)',
      },
      ...options,
    })
  }, [])

  const dismiss = useCallback((toastId) => {
    toast.dismiss(toastId)
  }, [])

  const dismissAll = useCallback(() => {
    toast.dismiss()
  }, [])

  const value = {
    notify,
    success,
    error,
    warning,
    info,
    dismiss,
    dismissAll,
  }

  return (
    <NotificationContext.Provider value={value}>
      {children}
    </NotificationContext.Provider>
  )
}

export function useNotification() {
  const context = useContext(NotificationContext)
  if (!context) {
    throw new Error('useNotification must be used within a NotificationProvider')
  }
  return context
}