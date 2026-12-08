import { useState } from 'react'
import { useAuth } from '../contexts/AuthContext'
import {
  User,
  Building2,
  Shield,
  Clock,
  Mail,
  Smartphone,
  Key,
  MapPin,
  Calendar,
  Edit,
  Save,
  X,
  Camera,
  Loader2,
  Activity,
  Award,
  TrendingUp,
  Settings,
  LogOut,
} from 'lucide-react'
import { clsx } from 'clsx'
import {
  Card,
  Button,
  Input,
  Badge,
  Avatar,
  Modal,
  Alert,
  Tabs,
  TabList,
  Tab,
  TabPanel,
} from '../components/common'

export default function Profile() {
  const { user, logout } = useAuth()
  const [activeTab, setActiveTab] = useState('overview')
  const [editing, setEditing] = useState(false)
  const [editForm, setEditForm] = useState({
    full_name: user?.full_name || '',
    email: user?.email || '',
    phone: user?.phone || '',
    timezone: user?.timezone || 'UTC',
    language: user?.language || 'en',
    bio: '',
  })
  const [avatarUrl, setAvatarUrl] = useState(user?.avatar_url || null)
  const [showAvatarModal, setShowAvatarModal] = useState(false)
  const [saving, setSaving] = useState(false)

  const tabs = [
    { id: 'overview', label: 'Overview', icon: User },
    { id: 'activity', label: 'Activity', icon: Activity },
    { id: 'achievements', label: 'Achievements', icon: Award },
    { id: 'preferences', label: 'Preferences', icon: Settings },
  ]

  const handleSave = async () => {
    setSaving(true)
    try {
      // In a real app, this would call an API
      // await updateProfile(editForm)
      setEditing(false)
    } catch (err) {
      console.error('Failed to save profile:', err)
    } finally {
      setSaving(false)
    }
  }

  const handleCancel = () => {
    setEditForm({
      full_name: user?.full_name || '',
      email: user?.email || '',
      phone: user?.phone || '',
      timezone: user?.timezone || 'UTC',
      language: user?.language || 'en',
      bio: '',
    })
    setEditing(false)
  }

  const handleAvatarUpload = (file) => {
    // In a real app, this would upload to a server
    const reader = new FileReader()
    reader.onload = (e) => {
      setAvatarUrl(e.target.result)
    }
    reader.readAsDataURL(file)
    setShowAvatarModal(false)
  }

  if (!user) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-center">
          <User className="w-12 h-12 text-neutral-300 dark:text-neutral-600 mx-auto mb-4" />
          <p className="text-neutral-500 dark:text-neutral-400">Please log in to view your profile</p>
        </div>
      </div>
    )
  }

  const getRoleColor = (role) => {
    switch (role) {
      case 'ADMIN': return 'danger'
      case 'NETWORK_MANAGER': return 'warning'
      case 'PHARMACY_MANAGER': return 'primary'
      case 'LOGISTICS': return 'info'
      case 'ANALYST': return 'success'
      default: return 'neutral'
    }
  }

  const getRoleDescription = (role) => {
    switch (role) {
      case 'ADMIN': return 'Full system access and user management'
      case 'NETWORK_MANAGER': return 'Manage hospital network and transfers'
      case 'PHARMACY_MANAGER': return 'Manage inventory and procurement'
      case 'LOGISTICS': return 'Manage transfers and shipments'
      case 'ANALYST': return 'View analytics and run simulations'
      case 'STAFF': return 'Record consumption and view assigned data'
      default: return 'Read-only access to dashboard'
    }
  }

  return (
    <div className="space-y-6">
      {/* Profile Header */}
      <Card className="overflow-hidden">
        <div className="absolute top-0 left-0 right-0 h-32 bg-gradient-to-r from-primary-500 to-primary-600" />
        <div className="relative p-6 pb-20">
          <div className="flex flex-col sm:flex-row items-center gap-6 relative z-10">
            <div className="relative">
              <Avatar
                src={avatarUrl}
                alt={user.full_name}
                size="xl"
                fallback={user.full_name?.split(' ').map(n => n[0]).join('').toUpperCase() || 'U'}
              />
              {editing && (
                <button
                  onClick={() => setShowAvatarModal(true)}
                  className="absolute bottom-0 right-0 w-8 h-8 rounded-full bg-primary-500 text-white flex items-center justify-center border-2 border-white dark:border-neutral-800 shadow-lg"
                >
                  <Camera className="w-4 h-4" />
                </button>
              )}
            </div>
            <div className="flex-1 text-center sm:text-left">
              <div className="flex items-center justify-center sm:justify-start gap-3 mb-2">
                <h1 className="text-2xl font-bold text-white">{user.full_name}</h1>
                {editing && (
                  <Button variant="ghost" size="sm" onClick={handleCancel} className="text-white hover:bg-white/10">
                    <X className="w-4 h-4" />
                  </Button>
                )}
              </div>
              <p className="text-primary-100">{user.email}</p>
              <div className="flex items-center justify-center sm:justify-start gap-4 mt-3">
                <Badge variant={getRoleColor(user.role)} size="lg" className="text-white">
                  {user.role}
                </Badge>
                {user.hospital_name && (
                  <Badge variant="outline" className="bg-white/10 text-white border-white/20">
                    <Building2 className="w-3 h-3 mr-1" />
                    {user.hospital_name}
                  </Badge>
                )}
              </div>
            </div>
            <div className="flex items-center gap-2">
              {!editing ? (
                <Button variant="secondary" onClick={() => setEditing(true)} leftIcon={<Edit className="w-4 h-4" />}>
                  Edit Profile
                </Button>
              ) : (
                <>
                  <Button variant="secondary" onClick={handleCancel} leftIcon={<X className="w-4 h-4" />}>
                    Cancel
                  </Button>
                  <Button onClick={handleSave} loading={saving} leftIcon={<Save className="w-4 h-4" />}>
                    Save
                  </Button>
                </>
              )}
              <Button variant="ghost" onClick={logout} leftIcon={<LogOut className="w-4 h-4" />} className="text-white hover:bg-white/10">
                Sign Out
              </Button>
            </div>
          </div>
        </div>

        {/* Quick Stats */}
        <div className="px-6 pb-6 grid grid-cols-2 md:grid-cols-4 gap-4 -mt-10 relative z-10">
          <div className="bg-white dark:bg-neutral-800 rounded-xl p-4 shadow-sm border border-neutral-200 dark:border-neutral-700">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-lg bg-primary-100 dark:bg-primary-900/30 text-primary-600 dark:text-primary-400 flex items-center justify-center">
                <Shield className="w-5 h-5" />
              </div>
              <div>
                <p className="text-sm text-neutral-500 dark:text-neutral-400">Role</p>
                <p className="font-semibold text-neutral-900 dark:text-white">{user.role}</p>
              </div>
            </div>
          </div>
          <div className="bg-white dark:bg-neutral-800 rounded-xl p-4 shadow-sm border border-neutral-200 dark:border-neutral-700">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-lg bg-success-100 dark:bg-success-900/30 text-success-600 dark:text-success-400 flex items-center justify-center">
                <Building2 className="w-5 h-5" />
              </div>
              <div>
                <p className="text-sm text-neutral-500 dark:text-neutral-400">Hospital</p>
                <p className="font-semibold text-neutral-900 dark:text-white">{user.hospital_name || 'Network Level'}</p>
              </div>
            </div>
          </div>
          <div className="bg-white dark:bg-neutral-800 rounded-xl p-4 shadow-sm border border-neutral-200 dark:border-neutral-700">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-lg bg-warning-100 dark:bg-warning-900/30 text-warning-600 dark:text-warning-400 flex items-center justify-center">
                <Clock className="w-5 h-5" />
              </div>
              <div>
                <p className="text-sm text-neutral-500 dark:text-neutral-400">Member Since</p>
                <p className="font-semibold text-neutral-900 dark:text-white">{user.created_at ? new Date(user.created_at).toLocaleDateString() : '—'}</p>
              </div>
            </div>
          </div>
          <div className="bg-white dark:bg-neutral-800 rounded-xl p-4 shadow-sm border border-neutral-200 dark:border-neutral-700">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-lg bg-info-100 dark:bg-info-900/30 text-info-600 dark:text-info-400 flex items-center justify-center">
                <TrendingUp className="w-5 h-5" />
              </div>
              <div>
                <p className="text-sm text-neutral-500 dark:text-neutral-400">Last Active</p>
                <p className="font-semibold text-neutral-900 dark:text-white">{user.last_login ? new Date(user.last_login).toLocaleDateString() : 'Today'}</p>
              </div>
            </div>
          </div>
        </div>
      </Card>

      {/* Tabs */}
      <Tabs defaultValue={activeTab} onValueChange={setActiveTab}>
        <TabList className="grid w-full grid-cols-4 border-b border-neutral-200 dark:border-neutral-700">
          {tabs.map(tab => (
            <Tab key={tab.id} value={tab.id} className="flex items-center justify-center gap-2">
              <tab.icon className="w-4 h-4" />
              {tab.label}
            </Tab>
          ))}
        </TabList>

        {/* Overview Tab */}
        <TabPanel value="overview">
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mt-6">
            {/* Personal Info */}
            <Card>
              <Card.Header title="Personal Information" />
              <Card.Content className="pt-0 space-y-4">
                {editing ? (
                  <form onSubmit={(e) => { e.preventDefault(); handleSave(); }} className="space-y-4">
                    <Input
                      label="Full Name"
                      name="full_name"
                      value={editForm.full_name}
                      onChange={(e) => setEditForm(prev => ({ ...prev, full_name: e.target.value }))}
                    />
                    <Input
                      label="Email"
                      type="email"
                      name="email"
                      value={editForm.email}
                      onChange={(e) => setEditForm(prev => ({ ...prev, email: e.target.value }))}
                      disabled
                    />
                    <Input
                      label="Phone"
                      type="tel"
                      name="phone"
                      value={editForm.phone}
                      onChange={(e) => setEditForm(prev => ({ ...prev, phone: e.target.value }))}
                    />
                    <Input
                      label="Bio"
                      name="bio"
                      value={editForm.bio}
                      onChange={(e) => setEditForm(prev => ({ ...prev, bio: e.target.value }))}
                      multiline
                      rows={3}
                      placeholder="Tell us about yourself..."
                    />
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                      <Select
                        label="Timezone"
                        name="timezone"
                        value={editForm.timezone}
                        onChange={(e) => setEditForm(prev => ({ ...prev, timezone: e.target.value }))}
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
                      <Select
                        label="Language"
                        name="language"
                        value={editForm.language}
                        onChange={(e) => setEditForm(prev => ({ ...prev, language: e.target.value }))}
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
                  </form>
                ) : (
                  <div className="space-y-4">
                    <div className="flex items-center gap-3">
                      <Mail className="w-5 h-5 text-neutral-400" />
                      <div>
                        <p className="text-sm text-neutral-500 dark:text-neutral-400">Email</p>
                        <p className="font-medium text-neutral-900 dark:text-white">{user.email}</p>
                      </div>
                    </div>
                    {user.phone && (
                      <div className="flex items-center gap-3">
                        <Smartphone className="w-5 h-5 text-neutral-400" />
                        <div>
                          <p className="text-sm text-neutral-500 dark:text-neutral-400">Phone</p>
                          <p className="font-medium text-neutral-900 dark:text-white">{user.phone}</p>
                        </div>
                      </div>
                    )}
                    {user.timezone && (
                      <div className="flex items-center gap-3">
                        <MapPin className="w-5 h-5 text-neutral-400" />
                        <div>
                          <p className="text-sm text-neutral-500 dark:text-neutral-400">Timezone</p>
                          <p className="font-medium text-neutral-900 dark:text-white">{user.timezone}</p>
                        </div>
                      </div>
                    )}
                    {user.language && (
                      <div className="flex items-center gap-3">
                        <Globe className="w-5 h-5 text-neutral-400" />
                        <div>
                          <p className="text-sm text-neutral-500 dark:text-neutral-400">Language</p>
                          <p className="font-medium text-neutral-900 dark:text-white">{user.language.toUpperCase()}</p>
                        </div>
                      </div>
                    )}
                    {editForm.bio && (
                      <div className="pt-4 border-t border-neutral-200 dark:border-neutral-700">
                        <p className="text-sm text-neutral-500 dark:text-neutral-400">Bio</p>
                        <p className="text-neutral-700 dark:text-neutral-300 mt-1">{editForm.bio}</p>
                      </div>
                    )}
                  </div>
                )}
              </Card.Content>
            </Card>

            {/* Role & Permissions */}
            <Card className="lg:col-span-2">
              <Card.Header title="Role & Permissions" subtitle={getRoleDescription(user.role)} />
              <Card.Content className="pt-0">
                <div className="space-y-4">
                  <div className="p-4 bg-primary-50 dark:bg-primary-900/20 border border-primary-200 dark:border-primary-800 rounded-lg">
                    <div className="flex items-center gap-3">
                      <Shield className="w-6 h-6 text-primary-500" />
                      <div>
                        <p className="font-medium text-neutral-900 dark:text-white">Current Role: {user.role}</p>
                        <p className="text-sm text-neutral-500 dark:text-neutral-400">{getRoleDescription(user.role)}</p>
                      </div>
                    </div>
                  </div>

                  <h4 className="font-medium text-neutral-900 dark:text-white">Permissions</h4>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                    {[
                      { label: 'View Dashboard', allowed: true },
                      { label: 'Manage Hospitals', allowed: ['ADMIN', 'NETWORK_MANAGER'].includes(user.role) },
                      { label: 'Manage Medicines', allowed: ['ADMIN', 'PHARMACY_MANAGER'].includes(user.role) },
                      { label: 'Record Consumption', allowed: ['ADMIN', 'PHARMACY_MANAGER', 'STAFF'].includes(user.role) },
                      { label: 'Manage Inventory', allowed: ['ADMIN', 'PHARMACY_MANAGER'].includes(user.role) },
                      { label: 'Create Transfers', allowed: ['ADMIN', 'NETWORK_MANAGER', 'LOGISTICS'].includes(user.role) },
                      { label: 'Approve Transfers', allowed: ['ADMIN', 'NETWORK_MANAGER'].includes(user.role) },
                      { label: 'Run Simulations', allowed: ['ADMIN', 'ANALYST'].includes(user.role) },
                      { label: 'View Analytics', allowed: ['ADMIN', 'ANALYST', 'NETWORK_MANAGER', 'PHARMACY_MANAGER'].includes(user.role) },
                      { label: 'Manage Procurement', allowed: ['ADMIN', 'PHARMACY_MANAGER'].includes(user.role) },
                      { label: 'Manage Users', allowed: ['ADMIN'].includes(user.role) },
                      { label: 'System Settings', allowed: ['ADMIN'].includes(user.role) },
                    ].map((perm, index) => (
                      <div key={index} className="flex items-center gap-3 p-3 bg-neutral-50 dark:bg-neutral-800/50 rounded-lg">
                        <Badge variant={perm.allowed ? 'success' : 'neutral'} dot size="sm">
                          {perm.allowed ? 'Granted' : 'Denied'}
                        </Badge>
                        <span className="text-sm text-neutral-700 dark:text-neutral-300">{perm.label}</span>
                      </div>
                    ))}
                  </div>
                </div>
              </Card.Content>
            </Card>
          </div>
        </TabPanel>

        {/* Activity Tab */}
        <TabPanel value="activity">
          <Card className="mt-6">
            <Card.Header title="Recent Activity" />
            <Card.Content className="pt-0">
              <EmptyState
                iconType="data"
                title="No activity yet"
                description="Your recent activity will appear here as you use the system."
                size="lg"
              />
            </Card.Content>
          </Card>
        </TabPanel>

        {/* Achievements Tab */}
        <TabPanel value="achievements">
          <Card className="mt-6">
            <Card.Header title="Achievements" />
            <Card.Content className="pt-0">
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
                {[
                  { name: 'First Login', desc: 'Logged in for the first time', icon: User, earned: true, date: user.created_at },
                  { name: 'Inventory Manager', desc: 'Managed 100+ inventory batches', icon: Package, earned: false },
                  { name: 'Transfer Expert', desc: 'Completed 50+ transfers', icon: Truck, earned: false },
                  { name: 'Forecast Pro', desc: 'Generated 20+ forecasts', icon: TrendingUp, earned: false },
                  { name: 'Simulation Runner', desc: 'Ran 10+ simulations', icon: Activity, earned: false },
                  { name: 'Network Admin', desc: 'Added 5+ hospitals to network', icon: Building2, earned: false },
                ].map((achievement, index) => (
                  <div key={index} className={clsx(
                    'p-4 rounded-lg border-2 text-center transition-colors',
                    achievement.earned
                      ? 'border-success-200 dark:border-success-800 bg-success-50 dark:bg-success-900/20'
                      : 'border-neutral-200 dark:border-neutral-700 bg-neutral-50 dark:bg-neutral-800/50 opacity-60'
                  )}>
                    <div className={clsx(
                      'w-16 h-16 rounded-full mx-auto mb-3 flex items-center justify-center',
                      achievement.earned
                        ? 'bg-success-100 dark:bg-success-900/30 text-success-600 dark:text-success-400'
                        : 'bg-neutral-100 dark:bg-neutral-800 text-neutral-400'
                    )}>
                      <achievement.icon className="w-8 h-8" />
                    </div>
                    <h4 className="font-medium text-neutral-900 dark:text-white">{achievement.name}</h4>
                    <p className="text-sm text-neutral-500 dark:text-neutral-400 mt-1">{achievement.desc}</p>
                    {achievement.earned && achievement.date && (
                      <p className="text-xs text-success-600 dark:text-success-400 mt-2">
                        Earned {new Date(achievement.date).toLocaleDateString()}
                      </p>
                    )}
                    {!achievement.earned && (
                      <p className="text-xs text-neutral-400 dark:text-neutral-500 mt-2">Locked</p>
                    )}
                  </div>
                ))}
              </div>
            </Card.Content>
          </Card>
        </TabPanel>

        {/* Preferences Tab */}
        <TabPanel value="preferences">
          <Card className="mt-6">
            <Card.Header title="Preferences" subtitle="These settings are synced with the Settings page" />
            <Card.Content className="pt-0">
              <div className="space-y-6">
                <div>
                  <h3 className="text-lg font-semibold text-neutral-900 dark:text-white mb-4">Theme</h3>
                  <div className="grid grid-cols-3 gap-4">
                    {['light', 'dark', 'system'].map(theme => (
                      <button
                        key={theme}
                        type="button"
                        className={clsx(
                          'p-4 rounded-lg border-2 text-center transition-colors',
                          theme === 'system'
                            ? 'border-primary-500 bg-primary-50 dark:bg-primary-900/20'
                            : 'border-neutral-200 dark:border-neutral-700 hover:border-neutral-300 dark:hover:border-neutral-600'
                        )}
                      >
                        <div className={clsx(
                          'w-10 h-10 rounded-lg mx-auto mb-2 flex items-center justify-center',
                          theme === 'light' && 'bg-white border border-neutral-200',
                          theme === 'dark' && 'bg-neutral-900 border border-neutral-700',
                          theme === 'system' && 'bg-gradient-to-br from-white to-neutral-900 border border-neutral-300'
                        )}>
                          {theme === 'light' && <span className="text-warning-500">☀️</span>}
                          {theme === 'dark' && <span className="text-info-500">🌙</span>}
                          {theme === 'system' && <span className="text-primary-500">💻</span>}
                        </div>
                        <p className="font-medium text-neutral-900 dark:text-white capitalize">{theme}</p>
                      </button>
                    ))}
                  </div>
                </div>

                <div className="border-t border-neutral-200 dark:border-neutral-700 pt-6">
                  <h3 className="text-lg font-semibold text-neutral-900 dark:text-white mb-4">Density</h3>
                  <div className="grid grid-cols-3 gap-4">
                    {['compact', 'comfortable', 'spacious'].map(density => (
                      <button
                        key={density}
                        type="button"
                        className={clsx(
                          'p-4 rounded-lg border-2 text-center transition-colors',
                          density === 'comfortable'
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
              </div>
            </Card.Content>
          </Card>
        </TabPanel>
      </Tabs>
    </div>
  )
}