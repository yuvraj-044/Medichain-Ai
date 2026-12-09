import { useState, useEffect, useMemo } from 'react'
import { Outlet, NavLink, useNavigate, useLocation } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext'
import { useNotifications } from '../contexts/NotificationContext'
import {
  LayoutDashboard,
  Building2,
  Pill,
  Package,
  TrendingUp,
  AlertTriangle,
  ArrowLeftRight,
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
  Search,
  Activity,
  Command,
  CheckCheck,
} from 'lucide-react'
import { clsx } from 'clsx'
import { Avatar, Badge, Dropdown, DropdownItem, DropdownTrigger } from '../components/common'

const NAVIGATION_GROUPS = [
  {
    section: 'Telemetry',
    items: [
      { path: '/', label: 'Command Center', icon: LayoutDashboard, roles: [] },
      { path: '/network-map', label: 'Network Map', icon: Map, roles: [] },
      { path: '/analytics', label: 'Analytics & CSV', icon: BarChart2, roles: [] },
    ],
  },
  {
    section: 'Facilities & Stock',
    items: [
      { path: '/hospitals', label: 'Hospitals', icon: Building2, roles: [] },
      { path: '/medicines', label: 'Medicine Catalog', icon: Pill, roles: [] },
      { path: '/inventory', label: 'Batch Inventory', icon: Package, roles: [] },
    ],
  },
  {
    section: 'AI Intelligence',
    items: [
      { path: '/forecasting', label: 'Demand Forecast', icon: TrendingUp, roles: [] },
      { path: '/expiry', label: 'Expiry & FEFO', icon: AlertTriangle, roles: [] },
      { path: '/redistribution', label: 'Redistribution', icon: ArrowLeftRight, roles: ['SUPER_ADMIN', 'NETWORK_ADMIN', 'HOSPITAL_MANAGER'] },
      { path: '/transfers', label: 'Transfer Ledger', icon: Truck, roles: [] },
      { path: '/procurement', label: 'Procurement', icon: ShoppingCart, roles: ['SUPER_ADMIN', 'NETWORK_ADMIN', 'HOSPITAL_MANAGER', 'PHARMACY_STAFF'] },
    ],
  },
  {
    section: 'Operations',
    items: [
      { path: '/simulator', label: 'Crisis Simulator', icon: Zap, roles: ['SUPER_ADMIN', 'NETWORK_ADMIN', 'HOSPITAL_MANAGER'] },
      { path: '/ai-assistant', label: 'AI Copilot', icon: Bot, roles: [] },
      { path: '/settings', label: 'Settings', icon: Settings, roles: [] },
    ],
  },
]

const hasAccess = (item, userRole) => {
  if (!item.roles || item.roles.length === 0) return true
  return item.roles.includes(userRole)
}

export default function AppLayout() {
  const { user, logout } = useAuth()
  const { notifications, unreadCount, fetchNotifications, markAsRead, markAllAsRead } = useNotifications()
  const navigate = useNavigate()
  const location = useLocation()

  const [sidebarCollapsed, setSidebarCollapsed] = useState(false)
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)
  const [theme, setTheme] = useState('light')
  const [commandOpen, setCommandOpen] = useState(false)
  const [commandQuery, setCommandQuery] = useState('')

  const userRole = user?.role || 'VIEWER'

  const filteredGroups = useMemo(() => {
    return NAVIGATION_GROUPS.map((g) => ({
      ...g,
      items: g.items.filter((item) => hasAccess(item, userRole)),
    })).filter((g) => g.items.length > 0)
  }, [userRole])

  const allNavItems = useMemo(
    () => filteredGroups.flatMap((g) => g.items),
    [filteredGroups]
  )

  useEffect(() => {
    const savedTheme = localStorage.getItem('theme') || 'light'
    setTheme(savedTheme)
    applyTheme(savedTheme)
  }, [])

  useEffect(() => {
    fetchNotifications()
  }, [fetchNotifications])

  useEffect(() => {
    const onKeyDown = (e) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault()
        setCommandOpen((prev) => !prev)
        setCommandQuery('')
      } else if (e.key === 'Escape') {
        setCommandOpen(false)
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [])

  const applyTheme = (newTheme) => {
    const isDark =
      newTheme === 'dark' ||
      (newTheme === 'system' && window.matchMedia('(prefers-color-scheme: dark)').matches)
    document.documentElement.setAttribute('data-theme', isDark ? 'dark' : 'light')
    document.documentElement.classList.toggle('dark', isDark)
  }

  const handleThemeChange = (newTheme) => {
    setTheme(newTheme)
    localStorage.setItem('theme', newTheme)
    applyTheme(newTheme)
  }

  const handleLogout = async () => {
    await logout()
    navigate('/login')
  }

  const currentPageLabel = useMemo(() => {
    const match = allNavItems.find((item) =>
      item.path === '/'
        ? location.pathname === '/'
        : location.pathname.startsWith(item.path)
    )
    return match?.label || 'Workspace'
  }, [allNavItems, location.pathname])

  const commandResults = useMemo(() => {
    const q = commandQuery.trim().toLowerCase()
    if (!q) return allNavItems
    return allNavItems.filter((item) => item.label.toLowerCase().includes(q))
  }, [allNavItems, commandQuery])

  return (
    <div className="min-h-screen flex bg-neutral-50 dark:bg-neutral-950 text-neutral-900 dark:text-neutral-50 bg-telemetry-grid">
      {/* Mobile Backdrop */}
      {mobileMenuOpen && (
        <div
          className="fixed inset-0 bg-neutral-950/60 backdrop-blur-[2px] z-40 lg:hidden"
          onClick={() => setMobileMenuOpen(false)}
        />
      )}

      {/* Left Command Rail */}
      <aside
        className={clsx(
          'fixed lg:sticky top-0 left-0 z-50 h-screen flex flex-col border-r border-neutral-200 dark:border-neutral-800 bg-neutral-0 dark:bg-neutral-900 transition-all duration-200 flex-shrink-0',
          sidebarCollapsed ? 'w-[72px]' : 'w-64',
          mobileMenuOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        )}
      >
        {/* Brand Header */}
        <div className="h-16 px-4 border-b border-neutral-200 dark:border-neutral-800 flex items-center justify-between gap-2">
          <div className={clsx('flex items-center gap-3 min-w-0', sidebarCollapsed && 'justify-center w-full')}>
            <div className="w-9 h-9 rounded-md bg-primary-500 dark:bg-success-400 flex items-center justify-center flex-shrink-0 relative">
              <Activity className="w-5 h-5 text-white dark:text-neutral-950" />
              <span className="absolute -top-0.5 -right-0.5 w-2.5 h-2.5 rounded-full bg-danger-500 border-2 border-neutral-0 dark:border-neutral-900" />
            </div>
            {!sidebarCollapsed && (
              <div className="min-w-0">
                <div className="font-display font-bold text-base tracking-tight text-neutral-900 dark:text-neutral-50 leading-none">
                  MEDICHAIN<span className="text-danger-500">.AI</span>
                </div>
                <div className="font-mono text-[10px] uppercase tracking-widest text-neutral-500 dark:text-neutral-400 mt-1">
                  Bio-Supply Grid
                </div>
              </div>
            )}
          </div>
          <button
            className="lg:hidden p-1.5 rounded text-neutral-500 hover:bg-neutral-100 dark:hover:bg-neutral-800"
            onClick={() => setMobileMenuOpen(false)}
            aria-label="Close navigation"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Navigation Sections */}
        <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-5" aria-label="Main navigation">
          {filteredGroups.map((group) => (
            <div key={group.section}>
              {!sidebarCollapsed && (
                <div className="px-2.5 mb-2 font-mono text-[10px] font-semibold uppercase tracking-widest text-neutral-400 dark:text-neutral-500">
                  {group.section}
                </div>
              )}
              <div className="space-y-0.5">
                {group.items.map((item) => (
                  <NavLink
                    key={item.path}
                    to={item.path}
                    end={item.path === '/'}
                    onClick={() => setMobileMenuOpen(false)}
                    title={sidebarCollapsed ? item.label : undefined}
                    className={({ isActive }) =>
                      clsx(
                        'group flex items-center gap-3 px-2.5 py-2 rounded-md text-sm font-medium transition-colors relative',
                        isActive
                          ? 'bg-primary-500 text-white dark:bg-success-400/15 dark:text-success-300 dark:border dark:border-success-400/30'
                          : 'text-neutral-600 dark:text-neutral-400 hover:text-neutral-900 dark:hover:text-neutral-50 hover:bg-neutral-100 dark:hover:bg-neutral-800/70',
                        sidebarCollapsed && 'justify-center px-0'
                      )
                    }
                  >
                    <item.icon className="w-4 h-4 flex-shrink-0" />
                    {!sidebarCollapsed && <span className="truncate">{item.label}</span>}
                  </NavLink>
                ))}
              </div>
            </div>
          ))}
        </nav>

        {/* Collapse & Operator Footer */}
        <div className="p-3 border-t border-neutral-200 dark:border-neutral-800 space-y-2">
          {!sidebarCollapsed && (
            <div className="px-2.5 py-2 rounded-md bg-neutral-100/80 dark:bg-neutral-800/60 border border-neutral-200 dark:border-neutral-700/60">
              <div className="flex items-center justify-between">
                <span className="font-mono text-[10px] uppercase tracking-wider text-neutral-500 dark:text-neutral-400">
                  Clearance
                </span>
                <span className="inline-flex items-center gap-1 font-mono text-[10px] text-success-600 dark:text-success-400">
                  <span className="w-1.5 h-1.5 rounded-full bg-success-500 animate-pulse" />
                  LIVE
                </span>
              </div>
              <div className="font-mono text-xs font-semibold text-neutral-900 dark:text-neutral-100 mt-0.5 truncate">
                {userRole}
              </div>
              {user?.hospital_name && (
                <div className="text-[11px] text-neutral-500 dark:text-neutral-400 truncate">
                  {user.hospital_name}
                </div>
              )}
            </div>
          )}

          <button
            onClick={() => setSidebarCollapsed((c) => !c)}
            className="hidden lg:flex w-full items-center justify-center gap-2 px-2.5 py-2 rounded-md text-xs font-mono uppercase tracking-wider text-neutral-500 hover:text-neutral-900 dark:hover:text-neutral-100 hover:bg-neutral-100 dark:hover:bg-neutral-800 transition-colors"
          >
            {sidebarCollapsed ? (
              <ChevronRight className="w-4 h-4" />
            ) : (
              <>
                <ChevronLeft className="w-4 h-4" />
                <span>Collapse Rail</span>
              </>
            )}
          </button>
        </div>
      </aside>

      {/* Main Telemetry Workspace */}
      <div className="flex-1 min-w-0 flex flex-col min-h-screen">
        {/* Top Command Header */}
        <header className="sticky top-0 z-30 h-16 border-b border-neutral-200 dark:border-neutral-800 bg-neutral-0/90 dark:bg-neutral-900/90 backdrop-blur-md">
          <div className="h-full px-4 sm:px-6 flex items-center justify-between gap-4">
            <div className="flex items-center gap-3 min-w-0">
              <button
                className="lg:hidden p-2 rounded-md text-neutral-600 dark:text-neutral-300 hover:bg-neutral-100 dark:hover:bg-neutral-800"
                onClick={() => setMobileMenuOpen(true)}
                aria-label="Open navigation"
              >
                <Menu className="w-5 h-5" />
              </button>

              <div className="hidden sm:flex items-center gap-2 text-xs font-mono uppercase tracking-wider text-neutral-500 dark:text-neutral-400">
                <span>GRID</span>
                <span>/</span>
                <span className="text-neutral-900 dark:text-neutral-100 font-semibold">
                  {currentPageLabel}
                </span>
              </div>
            </div>

            {/* Quick Command Jump */}
            <button
              type="button"
              onClick={() => {
                setCommandOpen(true)
                setCommandQuery('')
              }}
              className="hidden md:flex items-center justify-between w-72 px-3 py-1.5 rounded-md border border-neutral-200 dark:border-neutral-700 bg-neutral-50 dark:bg-neutral-950/60 text-xs text-neutral-500 hover:border-primary-500 dark:hover:border-success-400 transition-colors"
            >
              <span className="flex items-center gap-2">
                <Search className="w-3.5 h-3.5" />
                Jump to module...
              </span>
              <kbd className="inline-flex items-center gap-0.5 px-1.5 py-0.5 rounded bg-neutral-200/70 dark:bg-neutral-800 font-mono text-[10px] text-neutral-600 dark:text-neutral-300">
                <Command className="w-2.5 h-2.5" />K
              </kbd>
            </button>

            <div className="flex items-center gap-2">
              {/* Theme Switcher */}
              <Dropdown>
                <DropdownTrigger asChild>
                  <button
                    className="p-2 rounded-md border border-transparent hover:border-neutral-200 dark:hover:border-neutral-700 text-neutral-600 dark:text-neutral-300 hover:bg-neutral-100 dark:hover:bg-neutral-800 transition-colors"
                    aria-label="Change theme"
                  >
                    {theme === 'dark' ? (
                      <Moon className="w-4 h-4" />
                    ) : theme === 'light' ? (
                      <Sun className="w-4 h-4" />
                    ) : (
                      <Monitor className="w-4 h-4" />
                    )}
                  </button>
                </DropdownTrigger>
                <div className="w-40">
                  <DropdownItem onClick={() => handleThemeChange('light')}>
                    <Sun className="w-4 h-4" /> Ivory Light
                  </DropdownItem>
                  <DropdownItem onClick={() => handleThemeChange('dark')}>
                    <Moon className="w-4 h-4" /> Telemetry Dark
                  </DropdownItem>
                  <DropdownItem onClick={() => handleThemeChange('system')}>
                    <Monitor className="w-4 h-4" /> System
                  </DropdownItem>
                </div>
              </Dropdown>

              {/* Live Alerts Feed */}
              <Dropdown>
                <DropdownTrigger asChild>
                  <button
                    className="relative p-2 rounded-md border border-transparent hover:border-neutral-200 dark:hover:border-neutral-700 text-neutral-600 dark:text-neutral-300 hover:bg-neutral-100 dark:hover:bg-neutral-800 transition-colors"
                    aria-label="Notifications"
                  >
                    <Bell className="w-4 h-4" />
                    {unreadCount > 0 && (
                      <span className="absolute -top-0.5 -right-0.5 min-w-[16px] h-4 px-1 bg-danger-500 text-white font-mono text-[10px] font-bold rounded-full flex items-center justify-center">
                        {unreadCount > 9 ? '9+' : unreadCount}
                      </span>
                    )}
                  </button>
                </DropdownTrigger>
                <div className="w-80">
                  <div className="px-4 py-2.5 border-b border-neutral-200 dark:border-neutral-700 flex items-center justify-between">
                    <span className="font-mono text-xs font-semibold uppercase tracking-wider">
                      Active Alerts ({unreadCount})
                    </span>
                    {unreadCount > 0 && (
                      <button
                        type="button"
                        onClick={markAllAsRead}
                        className="text-xs text-primary-500 dark:text-success-400 hover:underline flex items-center gap-1"
                      >
                        <CheckCheck className="w-3.5 h-3.5" /> Ack all
                      </button>
                    )}
                  </div>
                  <div className="max-h-72 overflow-y-auto divide-y divide-neutral-200/70 dark:divide-neutral-800">
                    {notifications.length === 0 ? (
                      <div className="px-4 py-6 text-center text-xs text-neutral-500">
                        No active network alerts.
                      </div>
                    ) : (
                      notifications.slice(0, 6).map((n) => (
                        <button
                          key={n.id}
                          type="button"
                          onClick={() => markAsRead(n.id)}
                          className={clsx(
                            'w-full px-4 py-2.5 text-left hover:bg-neutral-100/70 dark:hover:bg-neutral-800/60 transition-colors',
                            !n.read && 'bg-danger-50/40 dark:bg-danger-900/10'
                          )}
                        >
                          <div className="flex items-center justify-between gap-2">
                            <span className="text-xs font-semibold text-neutral-900 dark:text-neutral-100 truncate">
                              {n.title || 'Network Alert'}
                            </span>
                            <Badge variant={n.severity === 'CRITICAL' ? 'critical' : 'high'} size="sm">
                              {n.severity || 'INFO'}
                            </Badge>
                          </div>
                          <p className="text-xs text-neutral-600 dark:text-neutral-400 mt-1 line-clamp-2">
                            {n.message}
                          </p>
                        </button>
                      ))
                    )}
                  </div>
                </div>
              </Dropdown>

              {/* Operator Profile Menu */}
              <Dropdown>
                <DropdownTrigger asChild>
                  <button
                    className="flex items-center gap-2.5 pl-1.5 pr-2.5 py-1 rounded-md border border-neutral-200 dark:border-neutral-700 hover:border-primary-500 dark:hover:border-success-400 transition-colors"
                    aria-label="User menu"
                  >
                    <Avatar
                      alt={user?.full_name}
                      size="sm"
                      fallback={
                        user?.full_name
                          ?.split(' ')
                          .map((n) => n[0])
                          .join('')
                          .toUpperCase() || 'OP'
                      }
                    />
                    <div className="hidden sm:block text-left">
                      <div className="text-xs font-semibold text-neutral-900 dark:text-neutral-100 leading-tight">
                        {user?.full_name || 'Operator'}
                      </div>
                      <div className="font-mono text-[10px] text-neutral-500 dark:text-neutral-400 leading-tight">
                        {user?.role}
                      </div>
                    </div>
                  </button>
                </DropdownTrigger>
                <div className="w-56">
                  <div className="px-4 py-3 border-b border-neutral-200 dark:border-neutral-700">
                    <p className="text-sm font-semibold text-neutral-900 dark:text-white">
                      {user?.full_name}
                    </p>
                    <p className="text-xs text-neutral-500 dark:text-neutral-400 truncate">
                      {user?.email}
                    </p>
                    <Badge variant="primary" size="sm" className="mt-1.5">
                      {user?.role}
                    </Badge>
                  </div>
                  <DropdownItem asChild>
                    <NavLink to="/profile">
                      <User className="w-4 h-4" /> Profile & Clearance
                    </NavLink>
                  </DropdownItem>
                  <DropdownItem asChild>
                    <NavLink to="/settings">
                      <Settings className="w-4 h-4" /> System Preferences
                    </NavLink>
                  </DropdownItem>
                  <div className="dropdown-divider" />
                  <DropdownItem
                    onClick={handleLogout}
                    className="text-danger-600 dark:text-danger-400"
                  >
                    <LogOut className="w-4 h-4" /> Sign Out
                  </DropdownItem>
                </div>
              </Dropdown>
            </div>
          </div>
        </header>

        {/* Page Body */}
        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-[1600px] w-full mx-auto">
          <Outlet />
        </main>
      </div>

      {/* Command Palette Modal */}
      {commandOpen && (
        <div
          className="fixed inset-0 z-50 bg-neutral-950/60 backdrop-blur-[2px] flex items-start justify-center pt-24 p-4"
          onClick={() => setCommandOpen(false)}
        >
          <div
            className="w-full max-w-lg rounded-lg border border-neutral-200 dark:border-neutral-700 bg-neutral-0 dark:bg-neutral-900 shadow-xl overflow-hidden"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center gap-3 px-4 py-3 border-b border-neutral-200 dark:border-neutral-800">
              <Search className="w-4 h-4 text-neutral-400" />
              <input
                autoFocus
                type="text"
                value={commandQuery}
                onChange={(e) => setCommandQuery(e.target.value)}
                placeholder="Type a module name (e.g. Forecast, Simulator, Map)..."
                className="flex-1 bg-transparent text-sm outline-none text-neutral-900 dark:text-neutral-50 placeholder-neutral-400"
              />
              <kbd className="font-mono text-[10px] px-1.5 py-0.5 rounded bg-neutral-100 dark:bg-neutral-800 text-neutral-500">
                ESC
              </kbd>
            </div>
            <div className="max-h-80 overflow-y-auto divide-y divide-neutral-200/60 dark:divide-neutral-800">
              {commandResults.map((item) => (
                <button
                  key={item.path}
                  type="button"
                  onClick={() => {
                    navigate(item.path)
                    setCommandOpen(false)
                  }}
                  className="w-full px-4 py-3 flex items-center justify-between text-left hover:bg-neutral-100 dark:hover:bg-neutral-800/70 transition-colors"
                >
                  <span className="flex items-center gap-3 text-sm font-medium">
                    <item.icon className="w-4 h-4 text-primary-500 dark:text-success-400" />
                    {item.label}
                  </span>
                  <span className="font-mono text-[11px] text-neutral-400">{item.path}</span>
                </button>
              ))}
              {commandResults.length === 0 && (
                <div className="px-4 py-8 text-center text-xs text-neutral-500">
                  No matching modules.
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
