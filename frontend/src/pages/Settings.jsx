import { useState, useEffect } from 'react'
import {
  User,
  Bell,
  Shield,
  Palette,
  Database,
  Key,
  Mail,
  Smartphone,
  Save,
  AlertCircle,
  CheckCircle,
  Loader2,
  Users,
  Plus,
  Clock,
  Package,
  Truck,
  BarChart2,
  Zap,
} from 'lucide-react'
import { useAuth } from '../contexts/AuthContext'
import { api } from '../services/api'
import { hospitalService } from '../services'
import { useSettings, useNotificationPreferences } from '../hooks'
import {
  Card,
  Button,
  Input,
  Select,
  Switch,
  Badge,
  Modal,
  Alert,
  Tabs,
  TabList,
  Tab,
  TabPanel,
} from '../components/common'
import toast from 'react-hot-toast'

export default function Settings() {
  const { user, updateProfile } = useAuth()
  const [activeTab, setActiveTab] = useState('profile')
  const [saving, setSaving] = useState(false)
  const [saveSuccess, setSaveSuccess] = useState(false)
  const [saveError, setSaveError] = useState(null)

  const { settings, loading: settingsLoading, updateSettings } = useSettings()
  const { preferences, loading: prefsLoading, updatePreferences } = useNotificationPreferences()

  const [profileForm, setProfileForm] = useState({
    full_name: user?.full_name || '',
    email: user?.email || '',
    phone: user?.phone || '',
    timezone: user?.timezone || 'UTC',
    language: user?.language || 'en',
  })

  const [notificationForm, setNotificationForm] = useState({
    email_enabled: true,
    push_enabled: true,
    stockout_alerts: true,
    expiry_alerts: true,
    transfer_updates: true,
    procurement_updates: true,
    simulation_complete: true,
    weekly_digest: false,
    alert_threshold_critical: true,
    alert_threshold_high: true,
    alert_threshold_medium: false,
    alert_threshold_low: false,
  })

  const [appearanceForm, setAppearanceForm] = useState({
    theme: 'system',
    density: 'comfortable',
    sidebar_collapsed: false,
    animations_enabled: true,
  })

  const [securityForm, setSecurityForm] = useState({
    two_factor_enabled: false,
    session_timeout: 30,
    api_key: '',
  })
  const [passwordForm, setPasswordForm] = useState({
    current_password: '',
    new_password: '',
    confirm_password: '',
  })
  const isAdmin = ['SUPER_ADMIN', 'NETWORK_ADMIN'].includes(user?.role)
  const [usersList, setUsersList] = useState([])
  const [hospitalsList, setHospitalsList] = useState([])
  const [showCreateUserModal, setShowCreateUserModal] = useState(false)
  const [newUserForm, setNewUserForm] = useState({
    email: '',
    full_name: '',
    password: '',
    role: 'PHARMACY_STAFF',
    hospital_id: '',
  })

  const loadAdminData = async () => {
    if (!isAdmin) return
    try {
      const [uRes, hRes] = await Promise.all([
        api.get('/users', { params: { size: 50 } }),
        hospitalService.list({ size: 100 }),
      ])
      setUsersList(uRes.data?.data || [])
      setHospitalsList(Array.isArray(hRes) ? hRes : hRes?.data || [])
    } catch {
      setUsersList([])
    }
  }

  useEffect(() => {
    loadAdminData()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isAdmin])

  const handlePasswordChange = async (e) => {
    e.preventDefault()
    if (passwordForm.new_password !== passwordForm.confirm_password) {
      toast.error('New passwords do not match')
      return
    }
    try {
      await api.post('/auth/change-password', {
        current_password: passwordForm.current_password,
        new_password: passwordForm.new_password,
      })
      toast.success('Password updated successfully')
      setPasswordForm({ current_password: '', new_password: '', confirm_password: '' })
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Password update failed')
    }
  }

  const handleCreateUser = async (e) => {
    e.preventDefault()
    try {
      await api.post('/users', {
        ...newUserForm,
        hospital_id: newUserForm.hospital_id || null,
      })
      toast.success('Team account created')
      setShowCreateUserModal(false)
      setNewUserForm({ email: '', full_name: '', password: '', role: 'PHARMACY_STAFF', hospital_id: '' })
      loadAdminData()
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Failed to create user')
    }
  }

  const handleRoleUpdate = async (userId, updates) => {
    try {
      await api.patch(`/users/${userId}`, updates)
      toast.success('User access updated')
      loadAdminData()
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Failed to update user access')
    }
  }

  const tabs = [
    { id: 'profile', label: 'Profile', icon: User },
    { id: 'notifications', label: 'Notifications', icon: Bell },
    { id: 'appearance', label: 'Appearance', icon: Palette },
    { id: 'security', label: 'Security', icon: Shield },
    ...(isAdmin ? [{ id: 'team', label: 'Users & Access', icon: Users }] : []),
    { id: 'integrations', label: 'Integrations', icon: Database },
  ]

  const handleSave = async (section) => {
    setSaving(true)
    setSaveError(null)
    try {
      switch (section) {
        case 'profile':
          await updateProfile(profileForm)
          if (user) {
            // Update local user state would be handled by AuthContext
          }
          break
        case 'notifications':
          await updatePreferences(notificationForm)
          break
        case 'appearance':
          await updateSettings({ appearance: appearanceForm })
          // Apply theme
          if (appearanceForm.theme !== 'system') {
            document.documentElement.setAttribute('data-theme', appearanceForm.theme)
          } else {
            document.documentElement.removeAttribute('data-theme')
          }
          break
        case 'security':
          await updateSettings({ security: securityForm })
          break
      }
      setSaveSuccess(true)
      setTimeout(() => setSaveSuccess(false), 3000)
    } catch (err) {
      setSaveError(err.response?.data?.detail || 'Failed to save settings')
    } finally {
      setSaving(false)
    }
  }

  const handleInputChange = (formSetter, field, value) => {
    formSetter(prev => ({ ...prev, [field]: value }))
  }

  if (settingsLoading || prefsLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-500" />
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Page header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-neutral-900 dark:text-white">Settings</h1>
          <p className="text-neutral-500 dark:text-neutral-400 mt-1">
            Manage your account preferences and application settings
          </p>
        </div>
        <div className="flex items-center gap-2">
          {saveSuccess && (
            <Alert variant="success" className="flex-1 sm:flex-none">
              <CheckCircle className="w-5 h-5" />
              Settings saved successfully!
            </Alert>
          )}
          {saveError && (
            <Alert variant="danger" className="flex-1 sm:flex-none">
              <AlertCircle className="w-5 h-5" />
              {saveError}
            </Alert>
          )}
        </div>
      </div>

      <Tabs defaultValue={activeTab} onValueChange={setActiveTab} className="w-full">
        <TabList className={`grid w-full border-b border-neutral-200 ${isAdmin ? 'grid-cols-6' : 'grid-cols-5'}`}>
          {tabs.map(tab => (
            <Tab key={tab.id} value={tab.id} className="flex items-center justify-center gap-2">
              <tab.icon className="w-4 h-4" />
              {tab.label}
            </Tab>
          ))}
        </TabList>

        {/* Profile Tab */}
        <TabPanel value="profile">
          <Card className="mt-6">
            <Card.Header title="Profile Information" subtitle="Update your personal details" />
            <Card.Content className="pt-0">
              <form onSubmit={(e) => { e.preventDefault(); handleSave('profile'); }} className="space-y-6 max-w-2xl">
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                  <Input
                    label="Full Name"
                    name="full_name"
                    value={profileForm.full_name}
                    onChange={(e) => handleInputChange(setProfileForm, 'full_name', e.target.value)}
                    placeholder="Enter your full name"
                  />
                  <Input
                    label="Email"
                    type="email"
                    name="email"
                    value={profileForm.email}
                    onChange={(e) => handleInputChange(setProfileForm, 'email', e.target.value)}
                    placeholder="Enter your email"
                    disabled
                  />
                </div>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                  <Input
                    label="Phone"
                    type="tel"
                    name="phone"
                    value={profileForm.phone}
                    onChange={(e) => handleInputChange(setProfileForm, 'phone', e.target.value)}
                    placeholder="Enter your phone number"
                  />
                  <Select
                    label="Timezone"
                    name="timezone"
                    value={profileForm.timezone}
                    onChange={(e) => handleInputChange(setProfileForm, 'timezone', e.target.value)}
                    options={[
                      { value: 'UTC', label: 'UTC' },
                      { value: 'America/New_York', label: 'Eastern Time (ET)' },
                      { value: 'America/Chicago', label: 'Central Time (CT)' },
                      { value: 'America/Denver', label: 'Mountain Time (MT)' },
                      { value: 'America/Los_Angeles', label: 'Pacific Time (PT)' },
                      { value: 'Europe/London', label: 'London (GMT/BST)' },
                      { value: 'Europe/Paris', label: 'Paris (CET/CEST)' },
                      { value: 'Asia/Tokyo', label: 'Tokyo (JST)' },
                      { value: 'Australia/Sydney', label: 'Sydney (AEST/AEDT)' },
                    ]}
                  />
                </div>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                  <Select
                    label="Language"
                    name="language"
                    value={profileForm.language}
                    onChange={(e) => handleInputChange(setProfileForm, 'language', e.target.value)}
                    options={[
                      { value: 'en', label: 'English' },
                      { value: 'es', label: 'Spanish' },
                      { value: 'fr', label: 'French' },
                      { value: 'de', label: 'German' },
                      { value: 'zh', label: 'Chinese' },
                      { value: 'ja', label: 'Japanese' },
                    ]}
                  />
                </div>
                <div className="flex justify-end pt-4 border-t border-neutral-200 dark:border-neutral-700">
                  <Button type="submit" loading={saving} leftIcon={<Save className="w-4 h-4" />}>
                    Save Changes
                  </Button>
                </div>
              </form>
            </Card.Content>
          </Card>

          {/* Role info */}
          <Card className="mt-6">
            <Card.Header title="Account Information" />
            <Card.Content className="pt-0">
              <div className="grid grid-cols-1 md:grid-cols-3 gap-6 text-center">
                <div className="p-4">
                  <p className="text-2xl font-bold text-primary-600 dark:text-primary-400">{user?.role || 'VIEWER'}</p>
                  <p className="text-sm text-neutral-500 dark:text-neutral-400">Role</p>
                </div>
                <div className="p-4">
                  <p className="text-2xl font-bold text-success-600 dark:text-success-400">{user?.hospital_name || 'Network'}</p>
                  <p className="text-sm text-neutral-500 dark:text-neutral-400">Hospital</p>
                </div>
                <div className="p-4">
                  <p className="text-2xl font-bold text-info-600 dark:text-info-400">{user?.email || '—'}</p>
                  <p className="text-sm text-neutral-500 dark:text-neutral-400">Email</p>
                </div>
              </div>
            </Card.Content>
          </Card>
        </TabPanel>

        {/* Notifications Tab */}
        <TabPanel value="notifications">
          <Card className="mt-6">
            <Card.Header title="Notification Preferences" subtitle="Choose how and when you receive notifications" />
            <Card.Content className="pt-0">
              <form onSubmit={(e) => { e.preventDefault(); handleSave('notifications'); }} className="space-y-6">
                <div>
                  <h3 className="text-lg font-semibold text-neutral-900 dark:text-white mb-4 flex items-center gap-2">
                    <Mail className="w-5 h-5 text-primary-500" />
                    Delivery Methods
                  </h3>
                  <div className="space-y-4">
                    <div className="flex items-center justify-between">
                      <div>
                        <p className="font-medium text-neutral-900 dark:text-white">Email Notifications</p>
                        <p className="text-sm text-neutral-500 dark:text-neutral-400">Receive notifications via email</p>
                      </div>
                      <Switch
                        checked={notificationForm.email_enabled}
                        onChange={(checked) => handleInputChange(setNotificationForm, 'email_enabled', checked)}
                      />
                    </div>
                    <div className="flex items-center justify-between">
                      <div>
                        <p className="font-medium text-neutral-900 dark:text-white">Push Notifications</p>
                        <p className="text-sm text-neutral-500 dark:text-neutral-400">Receive browser push notifications</p>
                      </div>
                      <Switch
                        checked={notificationForm.push_enabled}
                        onChange={(checked) => handleInputChange(setNotificationForm, 'push_enabled', checked)}
                      />
                    </div>
                  </div>
                </div>

                <div className="border-t border-neutral-200 dark:border-neutral-700 pt-6">
                  <h3 className="text-lg font-semibold text-neutral-900 dark:text-white mb-4 flex items-center gap-2">
                    <Bell className="w-5 h-5 text-warning-500" />
                    Alert Types
                  </h3>
                  <div className="space-y-4">
                    {[
                      { key: 'stockout_alerts', label: 'Stockout Alerts', desc: 'Critical and high-risk stockout warnings', icon: AlertCircle },
                      { key: 'expiry_alerts', label: 'Expiry Alerts', desc: 'Medicines expiring within 30 days', icon: Clock },
                      { key: 'transfer_updates', label: 'Transfer Updates', desc: 'Status changes for active transfers', icon: Smartphone },
                      { key: 'procurement_updates', label: 'Procurement Updates', desc: 'Order status and delivery notifications', icon: Package },
                      { key: 'simulation_complete', label: 'Simulation Complete', desc: 'When scenario simulations finish', icon: Loader2 },
                      { key: 'weekly_digest', label: 'Weekly Digest', desc: 'Summary of network activity every Monday', icon: Mail },
                    ].map(item => (
                      <div key={item.key} className="flex items-center justify-between">
                        <div className="flex items-center gap-3">
                          <item.icon className="w-5 h-5 text-neutral-400" />
                          <div>
                            <p className="font-medium text-neutral-900 dark:text-white">{item.label}</p>
                            <p className="text-sm text-neutral-500 dark:text-neutral-400">{item.desc}</p>
                          </div>
                        </div>
                        <Switch
                          checked={notificationForm[item.key]}
                          onChange={(checked) => handleInputChange(setNotificationForm, item.key, checked)}
                          disabled={!notificationForm.email_enabled && !notificationForm.push_enabled}
                        />
                      </div>
                    ))}
                  </div>
                </div>

                <div className="border-t border-neutral-200 dark:border-neutral-700 pt-6">
                  <h3 className="text-lg font-semibold text-neutral-900 dark:text-white mb-4 flex items-center gap-2">
                    <AlertCircle className="w-5 h-5 text-danger-500" />
                    Alert Thresholds
                  </h3>
                  <p className="text-sm text-neutral-500 dark:text-neutral-400 mb-4">
                    Choose which severity levels trigger notifications
                  </p>
                  <div className="space-y-4">
                    {[
                      { key: 'alert_threshold_critical', label: 'Critical', desc: 'Immediate action required', color: 'danger' },
                      { key: 'alert_threshold_high', label: 'High', desc: 'Action required within 24 hours', color: 'warning' },
                      { key: 'alert_threshold_medium', label: 'Medium', desc: 'Monitor closely', color: 'info' },
                      { key: 'alert_threshold_low', label: 'Low', desc: 'Informational only', color: 'success' },
                    ].map(item => (
                      <div key={item.key} className="flex items-center justify-between">
                        <div className="flex items-center gap-3">
                          <Badge variant={item.color} dot>{item.label}</Badge>
                          <div>
                            <p className="font-medium text-neutral-900 dark:text-white">{item.label}</p>
                            <p className="text-sm text-neutral-500 dark:text-neutral-400">{item.desc}</p>
                          </div>
                        </div>
                        <Switch
                          checked={notificationForm[item.key]}
                          onChange={(checked) => handleInputChange(setNotificationForm, item.key, checked)}
                        />
                      </div>
                    ))}
                  </div>
                </div>

                <div className="flex justify-end pt-4 border-t border-neutral-200 dark:border-neutral-700">
                  <Button type="submit" loading={saving} leftIcon={<Save className="w-4 h-4" />}>
                    Save Changes
                  </Button>
                </div>
              </form>
            </Card.Content>
          </Card>
        </TabPanel>

        {/* Appearance Tab */}
        <TabPanel value="appearance">
          <Card className="mt-6">
            <Card.Header title="Appearance" subtitle="Customize how the application looks" />
            <Card.Content className="pt-0">
              <form onSubmit={(e) => { e.preventDefault(); handleSave('appearance'); }} className="space-y-6 max-w-2xl">
                <div>
                  <h3 className="text-lg font-semibold text-neutral-900 dark:text-white mb-4 flex items-center gap-2">
                    <Palette className="w-5 h-5 text-primary-500" />
                    Theme
                  </h3>
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                    {['ivory', 'sand', 'burgundy'].map((preset) => (
                      <button
                        key={preset}
                        type="button"
                        onClick={() => handleInputChange(setAppearanceForm, 'theme', 'light')}
                        className={clsx(
                          'p-4 rounded-xl border-2 text-center transition-colors',
                          preset === 'ivory'
                            ? 'border-[#C87555] bg-[#FAF7F2]'
                            : 'border-[#E4D9CB] hover:border-[#C87555]/60 bg-white'
                        )}
                      >
                        <div
                          className={clsx(
                            'w-12 h-12 rounded-xl mx-auto mb-2.5 flex items-center justify-center border border-[#E4D9CB]',
                            preset === 'ivory' && 'bg-[#FAF7F2]',
                            preset === 'sand' && 'bg-[#F0E5D8]',
                            preset === 'burgundy' && 'bg-[#542B35]'
                          )}
                        >
                          <Palette
                            className={clsx(
                              'w-5 h-5',
                              preset === 'burgundy' ? 'text-[#D6A34D]' : 'text-[#542B35]'
                            )}
                          />
                        </div>
                        <p className="font-display text-sm font-semibold text-[#221A1D] capitalize">
                          {preset === 'ivory' ? 'Warm Ivory (Active)' : preset === 'sand' ? 'Warm Sand Accent' : 'Burgundy Rail'}
                        </p>
                        <p className="text-xs text-[#5B5052] mt-0.5">
                          {preset === 'ivory' && 'Primary editorial workspace'}
                          {preset === 'sand' && 'Secondary panel tone'}
                          {preset === 'burgundy' && 'Sidebar & header anchor'}
                        </p>
                      </button>
                    ))}
                  </div>
                </div>

                <div className="border-t border-neutral-200 dark:border-neutral-700 pt-6">
                  <h3 className="text-lg font-semibold text-neutral-900 dark:text-white mb-4 flex items-center gap-2">
                    <Globe className="w-5 h-5 text-primary-500" />
                    Layout & Density
                  </h3>
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                    {['compact', 'comfortable', 'spacious'].map(density => (
                      <button
                        key={density}
                        type="button"
                        onClick={() => handleInputChange(setAppearanceForm, 'density', density)}
                        className={clsx(
                          'p-4 rounded-lg border-2 text-center transition-colors',
                          appearanceForm.density === density
                            ? 'border-primary-500 bg-primary-50 dark:bg-primary-900/20'
                            : 'border-neutral-200 dark:border-neutral-700 hover:border-neutral-300 dark:hover:border-neutral-600'
                        )}
                      >
                        <p className="font-medium text-neutral-900 dark:text-white capitalize">{density}</p>
                        <p className="text-xs text-neutral-500 dark:text-neutral-400 mt-1">
                          {density === 'compact' && 'Tighter spacing'}
                          {density === 'comfortable' && 'Balanced spacing'}
                          {density === 'spacious' && 'More breathing room'}
                        </p>
                      </button>
                    ))}
                  </div>
                </div>

                <div className="border-t border-neutral-200 dark:border-neutral-700 pt-6">
                  <h3 className="text-lg font-semibold text-neutral-900 dark:text-white mb-4 flex items-center gap-2">
                    <Key className="w-5 h-5 text-primary-500" />
                    Preferences
                  </h3>
                  <div className="space-y-4">
                    <div className="flex items-center justify-between">
                      <div>
                        <p className="font-medium text-neutral-900 dark:text-white">Collapse Sidebar</p>
                        <p className="text-sm text-neutral-500 dark:text-neutral-400">Start with sidebar collapsed</p>
                      </div>
                      <Switch
                        checked={appearanceForm.sidebar_collapsed}
                        onChange={(checked) => handleInputChange(setAppearanceForm, 'sidebar_collapsed', checked)}
                      />
                    </div>
                    <div className="flex items-center justify-between">
                      <div>
                        <p className="font-medium text-neutral-900 dark:text-white">Animations</p>
                        <p className="text-sm text-neutral-500 dark:text-neutral-400">Enable UI transitions and animations</p>
                      </div>
                      <Switch
                        checked={appearanceForm.animations_enabled}
                        onChange={(checked) => handleInputChange(setAppearanceForm, 'animations_enabled', checked)}
                      />
                    </div>
                  </div>
                </div>

                <div className="flex justify-end pt-4 border-t border-neutral-200 dark:border-neutral-700">
                  <Button type="submit" loading={saving} leftIcon={<Save className="w-4 h-4" />}>
                    Save Changes
                  </Button>
                </div>
              </form>
            </Card.Content>
          </Card>
        </TabPanel>

        {/* Security Tab */}
        <TabPanel value="security">
          <Card className="mt-6">
            <Card.Header title="Change Password" subtitle="Update your account login password" />
            <Card.Content className="pt-0">
              <form onSubmit={handlePasswordChange} className="space-y-4 max-w-md">
                <Input
                  label="Current Password"
                  type="password"
                  required
                  value={passwordForm.current_password}
                  onChange={(e) => setPasswordForm({ ...passwordForm, current_password: e.target.value })}
                />
                <Input
                  label="New Password (min 8 characters)"
                  type="password"
                  minLength={8}
                  required
                  value={passwordForm.new_password}
                  onChange={(e) => setPasswordForm({ ...passwordForm, new_password: e.target.value })}
                />
                <Input
                  label="Confirm New Password"
                  type="password"
                  minLength={8}
                  required
                  value={passwordForm.confirm_password}
                  onChange={(e) => setPasswordForm({ ...passwordForm, confirm_password: e.target.value })}
                />
                <Button type="submit" leftIcon={<Key className="w-4 h-4" />}>Update Password</Button>
              </form>
            </Card.Content>
          </Card>

          <Card className="mt-6">
            <Card.Header title="Session Preferences" subtitle="Configure inactivity timeout" />
            <Card.Content className="pt-0">
              <form onSubmit={(e) => { e.preventDefault(); handleSave('security'); }} className="space-y-6 max-w-2xl">
                <Input
                  label="Session Timeout (minutes)"
                  type="number"
                  name="session_timeout"
                  value={securityForm.session_timeout}
                  onChange={(e) => handleInputChange(setSecurityForm, 'session_timeout', parseInt(e.target.value, 10) || 30)}
                  min={5}
                  max={480}
                  helperText="Automatically log out after inactivity"
                />
                <div className="flex justify-end pt-4 border-t border-neutral-200">
                  <Button type="submit" loading={saving} leftIcon={<Save className="w-4 h-4" />}>
                    Save Preferences
                  </Button>
                </div>
              </form>
            </Card.Content>
          </Card>
        </TabPanel>

        {/* Admin Team & Hospital Access Tab */}
        {isAdmin && (
          <TabPanel value="team">
            <Card className="mt-6">
              <Card.Header
                title="Users & Hospital Assignments"
                subtitle="Manage team roles and restrict accounts to authorized hospitals"
                action={
                  <Button size="sm" onClick={() => setShowCreateUserModal(true)} leftIcon={<Plus className="w-4 h-4" />}>
                    Add Team Member
                  </Button>
                }
              />
              <Card.Content className="pt-0">
                <div className="table-container">
                  <table className="table">
                    <thead>
                      <tr>
                        <th>Name</th>
                        <th>Email</th>
                        <th>Role</th>
                        <th>Assigned Hospital</th>
                        <th>Status</th>
                      </tr>
                    </thead>
                    <tbody>
                      {usersList.map((u) => (
                        <tr key={u.id}>
                          <td className="font-medium">{u.full_name}</td>
                          <td className="font-mono text-xs">{u.email}</td>
                          <td>
                            <select
                              value={u.role}
                              disabled={u.id === user?.id}
                              onChange={(e) => handleRoleUpdate(u.id, { role: e.target.value })}
                              className="input text-xs py-1"
                            >
                              <option value="SUPER_ADMIN">SUPER_ADMIN</option>
                              <option value="NETWORK_ADMIN">NETWORK_ADMIN</option>
                              <option value="HOSPITAL_MANAGER">HOSPITAL_MANAGER</option>
                              <option value="PHARMACY_STAFF">PHARMACY_STAFF</option>
                              <option value="PROCUREMENT_OFFICER">PROCUREMENT_OFFICER</option>
                              <option value="VIEWER">VIEWER</option>
                            </select>
                          </td>
                          <td className="text-xs">{u.hospital_name || 'Network-wide'}</td>
                          <td>
                            <Badge variant={u.is_active ? 'low' : 'critical'}>
                              {u.is_active ? 'Active' : 'Disabled'}
                            </Badge>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </Card.Content>
            </Card>
          </TabPanel>
        )}

        {/* Integrations Tab */}
        <TabPanel value="integrations">
          <Card className="mt-6">
            <Card.Header title="Integrations" subtitle="Connect external services" />
            <Card.Content className="pt-0">
              <div className="space-y-4">
                {[
                  { name: 'ERP System', desc: 'Connect your hospital ERP for inventory sync', icon: Database, status: 'disconnected' },
                  { name: 'EHR Integration', desc: 'Sync with Electronic Health Records', icon: Smartphone, status: 'disconnected' },
                  { name: 'Supplier Portal', desc: 'Direct connection to supplier systems', icon: Truck, status: 'disconnected' },
                  { name: 'Analytics Export', desc: 'Export data to BI tools (Tableau, PowerBI)', icon: BarChart2, status: 'disconnected' },
                  { name: 'Webhook Notifications', desc: 'Send real-time events to your endpoints', icon: Zap, status: 'disconnected' },
                ].map(item => (
                  <div key={item.name} className="flex items-center justify-between p-4 border border-neutral-200 dark:border-neutral-700 rounded-lg">
                    <div className="flex items-center gap-4">
                      <div className="w-10 h-10 rounded-lg bg-primary-100 dark:bg-primary-900/30 text-primary-600 dark:text-primary-400 flex items-center justify-center">
                        <item.icon className="w-5 h-5" />
                      </div>
                      <div>
                        <p className="font-medium text-neutral-900 dark:text-white">{item.name}</p>
                        <p className="text-sm text-neutral-500 dark:text-neutral-400">{item.desc}</p>
                      </div>
                    </div>
                    <div className="flex items-center gap-3">
                      <Badge variant={item.status === 'connected' ? 'success' : 'neutral'} dot>
                        {item.status === 'connected' ? 'Connected' : 'Not Connected'}
                      </Badge>
                      <Button variant="outline" size="sm" disabled={item.status === 'disconnected'}>
                        {item.status === 'connected' ? 'Manage' : 'Connect'}
                      </Button>
                    </div>
                  </div>
                ))}
              </div>
            </Card.Content>
          </Card>
        </TabPanel>
      </Tabs>

      {/* Add Team Member Modal */}
      <Modal isOpen={showCreateUserModal} onClose={() => setShowCreateUserModal(false)} title="Create Team Account">
        <form onSubmit={handleCreateUser} className="space-y-4">
          <Input
            label="Full Name"
            required
            value={newUserForm.full_name}
            onChange={(e) => setNewUserForm({ ...newUserForm, full_name: e.target.value })}
          />
          <Input
            label="Email"
            type="email"
            required
            value={newUserForm.email}
            onChange={(e) => setNewUserForm({ ...newUserForm, email: e.target.value })}
          />
          <Input
            label="Temporary Password (min 8 chars)"
            type="password"
            minLength={8}
            required
            value={newUserForm.password}
            onChange={(e) => setNewUserForm({ ...newUserForm, password: e.target.value })}
          />
          <Select
            label="Role"
            value={newUserForm.role}
            onChange={(e) => setNewUserForm({ ...newUserForm, role: e.target.value })}
            options={[
              { value: 'HOSPITAL_MANAGER', label: 'Hospital Administrator' },
              { value: 'PHARMACY_STAFF', label: 'Inventory Manager' },
              { value: 'PROCUREMENT_OFFICER', label: 'Procurement Officer' },
              { value: 'NETWORK_ADMIN', label: 'Network Coordinator' },
              { value: 'VIEWER', label: 'Clinical Viewer' },
            ]}
          />
          <Select
            label="Assigned Hospital (optional for network admins)"
            value={newUserForm.hospital_id}
            onChange={(e) => setNewUserForm({ ...newUserForm, hospital_id: e.target.value })}
            options={[
              { value: '', label: 'Network-wide access' },
              ...hospitalsList.map((h) => ({ value: h.id, label: h.name })),
            ]}
          />
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="outline" onClick={() => setShowCreateUserModal(false)}>Cancel</Button>
            <Button type="submit">Create Account</Button>
          </div>
        </form>
      </Modal>
    </div>
  )
}