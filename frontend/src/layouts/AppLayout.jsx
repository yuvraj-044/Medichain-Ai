import { useState, useEffect } from 'react'
import { Outlet, NavLink, useNavigate, useLocation } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'
import {
  LayoutDashboard,
  Building2,
  Pill,
  Package,
  TrendingUp,
  AlertTriangle,
  MapPin,
  Truck,
  ShoppingCart,
  Zap,
  Map,
  BarChart2,
  Bot,
  Settings,
  User,
  Menu,
  X,
  ChevronLeft,
  ChevronRight,
  Bell,
  Moon,
  Sun,
  Monitor,
  LogOut,
  Building,
  Shield,
  Activity,
  Search,
  RotateCcw,
} from 'lucide-react'
import { clsx } from 'clsx'
import { Avatar, Badge, Button, Dropdown, DropdownItem, DropdownTrigger } from '../components/common'

const NAVIGATION = [
  { path: '/', label: 'Dashboard', icon: LayoutDashboard, roles: [] },
  {
    label: 'Management',
    icon: Building2,
    children: [
      { path: '/hospitals', label: 'Hospitals', icon: Building, roles: [] },
      { path: '/medicines', label: 'Medicines', icon: Pill, roles: [] },
    ]
  },
  {
    label: 'Inventory & Supply',
    icon: Package,
    children: [
      { path: '/inventory', label: 'Inventory', icon: Package, roles: [] },
      { path: '/forecasting', label: 'Forecasting', icon: TrendingUp, roles: ['ADMIN', 'ANALYST', 'PHARMACY_MANAGER', 'NETWORK_MANAGER'] },
      { path: '/expiry', label: 'Expiry Intelligence', icon: AlertTriangle, roles: ['ADMIN', 'PHARMACY_MANAGER', 'ANALYST'] },
      { path: '/redistribution', label: 'Redistribution', icon: MapPin, roles: ['ADMIN', 'NETWORK_MANAGER', 'LOGISTICS'] },
      { path: '/transfers', label: 'Transfers', icon: Truck, roles: ['ADMIN', 'NETWORK_MANAGER', 'LOGISTICS'] },
      { path: '/procurement', label: 'Procurement', icon: ShoppingCart, roles: ['ADMIN', 'PHARMACY_MANAGER'] },
    ]
  },
  {
    label: 'Intelligence',
    icon: Zap,
    children: [
      { path: '/simulator', label: 'Scenario Simulator', icon: Zap, roles: ['ADMIN', 'ANALYST'] },
      { path: '/network-map', label: 'Network Map', icon: Map, roles: [] },
      { path: '/analytics', label: 'Analytics', icon: BarChart2, roles: ['ADMIN', 'ANALYST', 'NETWORK_MANAGER', 'PHARMACY_MANAGER'] },
      { path: '/ai-assistant', label: 'AI Assistant', icon: Bot, roles: [] },
    ]
  },
  { path: '/settings', label: 'Settings', icon: Settings, roles: [] },
  { path: '/profile', label: 'Profile', icon: User, roles: [] },
]

const hasAccess = (item, userRole) => {
  if (!item.roles || item.roles.length === 0) return true
  return item.roles.includes(userRole)
}

const getFilteredNavigation = (userRole) => {
  return NAVIGATION.filter(item => {
    if (item.children) {
      return item.children.some(child => hasAccess(child, userRole))
    }
    return hasAccess(item, userRole)
  }).map(item => {
    if (item.children) {
      return { ...item, children: item.children.filter(child => hasAccess(child, userRole)) }
    }
    return item
  })
}

export default function AppLayout() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [sidebarOpen, setSidebarOpen] = useState(true)
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false)
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)
  const [theme, setTheme] = useState('system')
  const [notificationsOpen, setNotificationsOpen] = useState(false)
  const [userMenuOpen, setUserMenuOpen] = useState(false)

  const filteredNav = getFilteredNavigation(user?.role || 'VIEWER')

  useEffect(() => {
    // Load theme preference
    const savedTheme = localStorage.getItem('theme') || 'system'
    setTheme(savedTheme)
    applyTheme(savedTheme)
  }, [])

  const applyTheme = (newTheme) => {
    if (newTheme === 'system') {
      const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches
      document.documentElement.setAttribute('data-theme', prefersDark ? 'dark' : 'light')
    } else {
      document.documentElement.setAttribute('data-theme', newTheme)
    }
  }

  const handleThemeChange = (newTheme) => {
    setTheme(newTheme)
    localStorage.setItem('theme', newTheme)
    applyTheme(newTheme)
  }

  const toggleSidebar = () => {
    if (window.innerWidth < 1024) {
      setMobileMenuOpen(!mobileMenuOpen)
    } else {
      setSidebarOpen(!sidebarOpen)
    }
  }

  const handleNavClick = (path) => {
    navigate(path)
    if (window.innerWidth < 1024) {
      setMobileMenuOpen(false)
    }
  }

  const handleLogout = () => {
    logout()
    navigate('/login')
  }

  const renderNavItem = (item, depth = 0) => {
    const isActive = location.pathname === item.path || location.pathname.startsWith(item.path + '/')
    const hasChildren = item.children && item.children.length > 0

    if (hasChildren) {
      return (
        <div key={item.label} className={clsx(
          'overflow-hidden transition-all duration-200',
          sidebarCollapsed && depth === 0 && 'max-h-10'
        )}>
          <button
            onClick={() => {}}
            className={clsx(
              'w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors',
              'text-neutral-600 dark:text-neutral-400 hover:text-neutral-900 dark:hover:text-white hover:bg-neutral-100 dark:hover:bg-neutral-800',
              sidebarCollapsed && depth === 0 && 'justify-center px-2'
            )}
          >
            <item.icon className={clsx('w-5 h-5 flex-shrink-0', sidebarCollapsed && depth === 0 && 'mx-auto')} />
            {!sidebarCollapsed && <span className="flex-1 text-left">{item.label}</span>}
            {!sidebarCollapsed && <ChevronRight className="w-4 h-4 text-neutral-400" />}
          </button>
          {!sidebarCollapsed && (
            <div className="mt-1 ml-2 border-l border-neutral-200 dark:border-neutral-700 pl-3 space-y-1">
              {item.children.map(child => renderNavItem(child, depth + 1))}
            </div>
          )}
        </div>
      )
    }

    return (
      <NavLink
        key={item.path}
        to={item.path}
        onClick={() => handleNavClick(item.path)}
        className={({ isActive: active }) => clsx(
          'flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors',
          active
            ? 'bg-primary-50 dark:bg-primary-900/20 text-primary-600 dark:text-primary-400'
            : 'text-neutral-600 dark:text-neutral-400 hover:text-neutral-900 dark:hover:text-white hover:bg-neutral-100 dark:hover:bg-neutral-800',
          sidebarCollapsed && 'justify-center px-2'
        )}
        title={sidebarCollapsed ? item.label : undefined}
      >
        <item.icon className={clsx('w-5 h-5 flex-shrink-0', sidebarCollapsed && 'mx-auto')} />
        {!sidebarCollapsed && <span>{item.label}</span>}
      </NavLink>
    )
  }

  return (
    <div className="min-h-screen bg-neutral-50 dark:bg-neutral-900">
      {/* Mobile Menu Overlay */}
      {mobileMenuOpen && (
        <div
          className="fixed inset-0 bg-black/50 z-40 lg:hidden"
          onClick={() => setMobileMenuOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={clsx(
          'fixed lg:static inset-y-0 left-0 z-50 bg-white dark:bg-neutral-900 border-r border-neutral-200 dark:border-neutral-800 transition-all duration-300 flex flex-col',
          sidebarOpen ? 'w-64' : 'w-20',
          !sidebarOpen && 'lg:w-20',
          mobileMenuOpen && 'lg:w-64',
          sidebarCollapsed && 'w-20'
        )}
      >
        {/* Logo */}
        <div className={clsx('flex items-center gap-3 h-16 px-4 border-b border-neutral-200 dark:border-neutral-800', sidebarCollapsed && 'justify-center')}>
          <div className="w-9 h-9 rounded-xl bg-primary-500 flex items-center justify-center flex-shrink-0">
            <Building2 className="w-5 h-5 text-white" />
          </div>
          {!sidebarCollapsed && (
            <span className="font-bold text-xl text-neutral-900 dark:text-white">MediChain</span>
          )}
        </div>

        {/* Navigation */}
        <nav className="flex-1 p-3 space-y-1 overflow-y-auto" role="navigation" aria-label="Main navigation">
          {filteredNav.map(item => renderNavItem(item))}
        </nav>

        {/* Sidebar Controls */}
        <div className="p-3 border-t border-neutral-200 dark:border-neutral-800">
          {!sidebarCollapsed && (
            <div className="space-y-2">
              <Button
                variant="ghost"
                className="w-full justify-start"
                onClick={() => setSidebarCollapsed(true)}
                leftIcon={<ChevronLeft className="w-4 h-4" />}
              >
                Collapse Sidebar
              </Button>
            </div>
          )}
          {sidebarCollapsed && (
            <Button
              variant="ghost"
              className="w-full justify-center"
              onClick={() => setSidebarCollapsed(false)}
              leftIcon={<ChevronRight className="w-4 h-4" />}
              title="Expand Sidebar"
            >
              <span className="sr-only">Expand Sidebar</span>
            </Button>
          )}
        </div>
      </aside>

      {/* Main Content */}
      <div className={clsx(
        'lg:ml-64 transition-all duration-300 min-h-screen flex flex-col',
        sidebarOpen ? 'lg:ml-64' : 'lg:ml-20',
        sidebarCollapsed && 'lg:ml-20'
      )}>
        {/* Top Bar */}
        <header className="sticky top-0 z-30 bg-white/80 dark:bg-neutral-900/80 backdrop-blur-sm border-b border-neutral-200 dark:border-neutral-800">
          <div className="flex items-center justify-between h-16 px-4 sm:px-6">
            <div className="flex items-center gap-4">
              <button
                className="lg:hidden p-2 rounded-lg text-neutral-500 hover:text-neutral-700 hover:bg-neutral-100 dark:hover:bg-neutral-800"
                onClick={toggleSidebar}
              >
                <Menu className="w-6 h-6" />
              </button>

              {/* Search */}
              <div className="hidden md:block w-72">
                <div className="relative">
                  <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-neutral-400" />
                  <input
                    type="search"
                    placeholder="Search hospitals, medicines, batches..."
                    className="w-full pl-10 pr-4 py-2 bg-neutral-100 dark:bg-neutral-800 border-none rounded-lg text-sm text-neutral-900 dark:text-white placeholder-neutral-500 dark:placeholder-neutral-400 focus:outline-none focus:ring-2 focus:ring-primary-500"
                  />
                </div>
              </div>
            </div>

            <div className="flex items-center gap-2">
              {/* Theme Toggle */}
              <Dropdown>
                <DropdownTrigger asChild>
                  <button
                    className="p-2 rounded-lg text-neutral-500 hover:text-neutral-700 hover:bg-neutral-100 dark:hover:bg-neutral-800 transition-colors"
                    aria-label="Change theme"
                  >
                    {theme === 'dark' ? <Moon className="w-5 h-5" /> : theme === 'light' ? <Sun className="w-5 h-5" /> : <Monitor className="w-5 h-5" />}
                  </button>
                </DropdownTrigger>
                <div className="dropdown-menu w-40">
                  <button
                    onClick={() => handleThemeChange('light')}
                    className={clsx('w-full px-4 py-2 text-left text-sm transition-colors', theme === 'light' && 'bg-primary-50 dark:bg-primary-900/20 text-primary-600 dark:text-primary-400')}
                  >
                    <Sun className="w-4 h-4 inline mr-2" /> Light
                  </button>
                  <button
                    onClick={() => handleThemeChange('dark')}
                    className={clsx('w-full px-4 py-2 text-left text-sm transition-colors', theme === 'dark' && 'bg-primary-50 dark:bg-primary-900/20 text-primary-600 dark:text-primary-400')}
                  >
                    <Moon className="w-4 h-4 inline mr-2" /> Dark
                  </button>
                  <button
                    onClick={() => handleThemeChange('system')}
                    className={clsx('w-full px-4 py-2 text-left text-sm transition-colors', theme === 'system' && 'bg-primary-50 dark:bg-primary-900/20 text-primary-600 dark:text-primary-400')}
                  >
                    <Monitor className="w-4 h-4 inline mr-2" /> System
                  </button>
                </div>
              </Dropdown>

              {/* Notifications */}
              <Dropdown>
                <DropdownTrigger asChild>
                  <button
                    className="relative p-2 rounded-lg text-neutral-500 hover:text-neutral-700 hover:bg-neutral-100 dark:hover:bg-neutral-800 transition-colors"
                    aria-label="Notifications"
                  >
                    <Bell className="w-5 h-5" />
                    <span className="absolute top-1 right-1 w-4 h-4 bg-danger-500 text-white text-xs rounded-full flex items-center justify-center">3</span>
                  </button>
                </DropdownTrigger>
                <div className="dropdown-menu w-80">
                  <div className="p-3 border-b border-neutral-200 dark:border-neutral-700">
                    <h4 className="font-medium text-neutral-900 dark:text-white">Notifications</h4>
                  </div>
                  <div className="max-h-96 overflow-y-auto">
                    {[
                      { message: 'Critical shortage: Amoxicillin at General Hospital', time: '5 min ago', type: 'critical' },
                      { message: 'Transfer #12345 completed successfully', time: '1 hour ago', type: 'success' },
                      { message: 'Simulation "Pandemic Surge" finished', time: '3 hours ago', type: 'info' },
                    ].map((notif, i) => (
                      <button key={i} className="w-full px-4 py-3 text-left hover:bg-neutral-50 dark:hover:bg-neutral-800/50 border-b border-neutral-100 dark:border-neutral-800 last:border-0">
                        <p className="text-sm text-neutral-900 dark:text-white">{notif.message}</p>
                        <p className="text-xs text-neutral-500 dark:text-neutral-400 mt-0.5">{notif.time}</p>
                      </button>
                    ))}
                  </div>
                  <div className="p-3 border-t border-neutral-200 dark:border-neutral-700">
                    <Button variant="ghost" className="w-full justify-center text-sm">View All</Button>
                  </div>
                </div>
              </Dropdown>

              {/* User Menu */}
              <Dropdown>
                <DropdownTrigger asChild>
                  <button
                    className="flex items-center gap-2 p-1.5 rounded-lg hover:bg-neutral-100 dark:hover:bg-neutral-800 transition-colors"
                    aria-label="User menu"
                  >
                    <Avatar
                      src={user?.avatar_url}
                      alt={user?.full_name}
                      size="sm"
                      fallback={user?.full_name?.split(' ').map(n => n[0]).join('').toUpperCase() || 'U'}
                    />
                    {!sidebarCollapsed && (
                      <span className="text-sm font-medium text-neutral-900 dark:text-white hidden sm:block">
                        {user?.full_name}
                      </span>
                    )}
                    <ChevronRight className="w-4 h-4 text-neutral-400 hidden sm:block" />
                  </button>
                </DropdownTrigger>
                <div className="dropdown-menu w-56">
                  <div className="px-4 py-3 border-b border-neutral-200 dark:border-neutral-700">
                    <p className="font-medium text-neutral-900 dark:text-white">{user?.full_name}</p>
                    <p className="text-xs text-neutral-500 dark:text-neutral-400">{user?.email}</p>
                    <Badge variant="outline" size="sm" className="mt-1">{user?.role}</Badge>
                  </div>
                  <DropdownItem asChild>
                    <NavLink to="/profile" onClick={() => setUserMenuOpen(false)} className="w-full">
                      <User className="w-4 h-4" />
                      Profile
                    </NavLink>
                  </DropdownItem>
                  <DropdownItem asChild>
                    <NavLink to="/settings" onClick={() => setUserMenuOpen(false)} className="w-full">
                      <Settings className="w-4 h-4" />
                      Settings
                    </NavLink>
                  </DropdownItem>
                  <div className="border-t border-neutral-200 dark:border-neutral-700 my-1" />
                  <DropdownItem onClick={handleLogout} className="w-full text-danger-600 dark:text-danger-400 hover:bg-danger-50 dark:hover:bg-danger-900/20">
                    <LogOut className="w-4 h-4" />
                    Sign Out
                  </DropdownItem>
                </div>
              </Dropdown>
            </div>
          </div>
        </header>

        {/* Page Content */}
        <main className="flex-1 p-4 sm:p-6 lg:p-8">
          <Outlet />
        </main>
      </div>
    </div>
  )
}