import { useState, useCallback, useEffect } from 'react'
import { useApi, useMutation } from './useApi'
import { api } from '../services/api'

// Default settings structure
const DEFAULT_SETTINGS = {
  profile: {
    full_name: '',
    email: '',
    phone: '',
    timezone: 'UTC',
    language: 'en',
  },
  notifications: {
    email_alerts: true,
    sms_alerts: false,
    push_alerts: true,
    critical_only: false,
    daily_summary: true,
    weekly_report: false,
  },
  appearance: {
    theme: 'system',
    compact_mode: false,
    sidebar_collapsed: false,
    animations: true,
  },
  security: {
    two_factor_enabled: false,
    session_timeout: 30,
    login_alerts: true,
  },
  integrations: {
    api_access: false,
    webhook_urls: [],
    third_party_sync: false,
  },
}

// Default notification preferences
const DEFAULT_PREFERENCES = {
  stockout_alerts: true,
  expiry_alerts: true,
  transfer_updates: true,
  simulation_complete: true,
  system_maintenance: true,
  new_features: false,
  marketing_emails: false,
}

/**
 * Hook for managing user settings
 */
export function useSettings() {
  const [settings, setSettings] = useState(DEFAULT_SETTINGS)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  // Load settings from localStorage on mount
  useEffect(() => {
    const loadSettings = async () => {
      try {
        // Try to load from localStorage first
        const storedSettings = localStorage.getItem('user_settings')
        if (storedSettings) {
          setSettings(JSON.parse(storedSettings))
        }
        // Try to fetch from API if available
        try {
          const response = await api.get('/users/me/settings')
          if (response.data?.settings) {
            const mergedSettings = { ...DEFAULT_SETTINGS, ...storedSettings, ...response.data.settings }
            setSettings(mergedSettings)
            localStorage.setItem('user_settings', JSON.stringify(mergedSettings))
          }
        } catch (apiErr) {
          // API might not exist, use localStorage only
          console.debug('Settings API not available, using localStorage')
        }
      } catch (err) {
        setError(err.message)
      } finally {
        setLoading(false)
      }
    }

    loadSettings()
  }, [])

  // Update settings
  const updateSettings = useCallback(async (section, values) => {
    try {
      const newSettings = {
        ...settings,
        [section]: { ...settings[section], ...values },
      }

      setSettings(newSettings)
      localStorage.setItem('user_settings', JSON.stringify(newSettings))

      // Try to sync with API
      try {
        await api.put('/users/me/settings', { settings: newSettings })
      } catch (apiErr) {
        // API might not exist, continue with localStorage only
        console.debug('Settings API not available for update')
      }

      return newSettings
    } catch (err) {
      setError(err.message)
      throw err
    }
  }, [settings])

  // Reset settings to defaults
  const resetSettings = useCallback(async (section) => {
    try {
      const newSettings = section
        ? { ...settings, [section]: DEFAULT_SETTINGS[section] }
        : DEFAULT_SETTINGS

      setSettings(newSettings)
      localStorage.setItem('user_settings', JSON.stringify(newSettings))

      // Try to sync with API
      try {
        await api.put('/users/me/settings', { settings: newSettings })
      } catch (apiErr) {
        console.debug('Settings API not available for reset')
      }

      return newSettings
    } catch (err) {
      setError(err.message)
      throw err
    }
  }, [settings])

  return {
    settings,
    loading,
    error,
    updateSettings,
    resetSettings,
  }
}

/**
 * Hook for managing notification preferences
 */
export function useNotificationPreferences() {
  const [preferences, setPreferences] = useState(DEFAULT_PREFERENCES)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  // Load preferences from localStorage on mount
  useEffect(() => {
    const loadPreferences = async () => {
      try {
        const storedPrefs = localStorage.getItem('notification_preferences')
        if (storedPrefs) {
          setPreferences(JSON.parse(storedPrefs))
        }
        // Try to fetch from API if available
        try {
          const response = await api.get('/users/me/notification-preferences')
          if (response.data?.preferences) {
            const mergedPrefs = { ...DEFAULT_PREFERENCES, ...storedPrefs, ...response.data.preferences }
            setPreferences(mergedPrefs)
            localStorage.setItem('notification_preferences', JSON.stringify(mergedPrefs))
          }
        } catch (apiErr) {
          console.debug('Notification preferences API not available, using localStorage')
        }
      } catch (err) {
        setError(err.message)
      } finally {
        setLoading(false)
      }
    }

    loadPreferences()
  }, [])

  // Update preferences
  const updatePreferences = useCallback(async (values) => {
    try {
      const newPreferences = {
        ...preferences,
        ...values,
      }

      setPreferences(newPreferences)
      localStorage.setItem('notification_preferences', JSON.stringify(newPreferences))

      // Try to sync with API
      try {
        await api.put('/users/me/notification-preferences', { preferences: newPreferences })
      } catch (apiErr) {
        console.debug('Notification preferences API not available for update')
      }

      return newPreferences
    } catch (err) {
      setError(err.message)
      throw err
    }
  }, [preferences])

  // Reset preferences to defaults
  const resetPreferences = useCallback(async () => {
    try {
      setPreferences(DEFAULT_PREFERENCES)
      localStorage.setItem('notification_preferences', JSON.stringify(DEFAULT_PREFERENCES))

      try {
        await api.put('/users/me/notification-preferences', { preferences: DEFAULT_PREFERENCES })
      } catch (apiErr) {
        console.debug('Notification preferences API not available for reset')
      }

      return DEFAULT_PREFERENCES
    } catch (err) {
      setError(err.message)
      throw err
    }
  }, [])

  return {
    preferences,
    loading,
    error,
    updatePreferences,
    resetPreferences,
  }
}

/**
 * Hook for managing user profile (extends AuthContext functionality)
 */
export function useProfile() {
  const { data: profile, loading, error, execute: fetchProfile } = useApi('/auth/me', {
    immediate: true,
  })

  const updateMutation = useMutation('/auth/me')

  const updateProfile = useCallback(async (data) => {
    const result = await updateProfileMutation.patch(data)
    if (result) {
      fetchProfile()
    }
    return result
  }, [updateProfileMutation, fetchProfile])

  return {
    profile,
    loading,
    error,
    updateProfile,
    refresh: fetchProfile,
  }
}