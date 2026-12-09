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
  LogOut,
  Search,
  Activity,
  Command,
  CheckCheck,
  HelpCircle,
} from 'lucide-react'
import { clsx } from 'clsx'
import { Avatar, Badge, Button, Dropdown, DropdownItem, DropdownTrigger, Modal } from '../components/common'

const NAVIGATION_GROUPS = [
  {
    section: 'Workspace',
    items: [
      { path: '/', label: 'Overview', icon: LayoutDashboard, roles: [] },
      { path: '/hospitals', label: 'Hospitals', icon: Building2, roles: ['SUPER_ADMIN', 'NETWORK_ADMIN', 'HOSPITAL_MANAGER', 'PHARMACY_STAFF', 'VIEWER'] },
      { path: '/medicines', label: 'Medicines', icon: Pill, roles: [] },
      { path: '/inventory', label: 'Medicine Inventory', icon: Package, roles: [] },
    ],
  },
  {
    section: 'Intelligence',
    items: [
      { path: '/forecasting', label: 'Shortage Predictions', icon: TrendingUp, roles: [] },
      { path: '/expiry', label: 'Expiry Watchlist', icon: AlertTriangle, roles: [] },
      {
        path: '/redistribution',
        label: 'Transfer Medicine',
        icon: ArrowLeftRight,
        roles: ['SUPER_ADMIN', 'NETWORK_ADMIN', 'HOSPITAL_MANAGER'],
      },
      { path: '/network-map', label: 'Hospital Map', icon: Map, roles: ['SUPER_ADMIN', 'NETWORK_ADMIN', 'HOSPITAL_MANAGER', 'PHARMACY_STAFF', 'VIEWER'] },
    ],
  },
  {
    section: 'Operations',
    items: [
      { path: '/transfers', label: 'Transfers', icon: Truck, roles: ['SUPER_ADMIN', 'NETWORK_ADMIN', 'HOSPITAL_MANAGER', 'PHARMACY_STAFF', 'VIEWER'] },
      {
        path: '/procurement',
        label: 'Recommended Purchases',
        icon: ShoppingCart,
        roles: ['SUPER_ADMIN', 'NETWORK_ADMIN', 'HOSPITAL_MANAGER', 'PHARMACY_STAFF', 'PROCUREMENT_OFFICER'],
      },
      { path: '/ai-assistant', label: 'AI Helper', icon: Bot, roles: [] },
      {
        path: '/simulator',
        label: 'What-If Simulator',
        icon: Zap,
        roles: ['SUPER_ADMIN', 'NETWORK_ADMIN', 'HOSPITAL_MANAGER'],
      },
    ],
  },
  {
    section: 'Governance',
    items: [
      { path: '/analytics', label: 'Reports', icon: BarChart2, roles: [] },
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
  const [commandOpen, setCommandOpen] = useState(false)
  const [helpOpen, setHelpOpen] = useState(false)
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
    // Enforce warm editorial ivory workspace without legacy dark classes
    document.documentElement.classList.remove('dark')
    document.documentElement.removeAttribute('data-theme')
    localStorage.setItem('theme', 'light')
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

  const handleLogout = async () => {
    await logout()
    navigate('/login')
  }

  const currentPageLabel = useMemo(() => {
    if (location.pathname.startsWith('/profile')) return 'Profile'
    const match = allNavItems.find((item) =>
      item.path === '/'
        ? location.pathname === '/'
        : location.pathname.startsWith(item.path)
    )
    return match?.label || 'Overview'
  }, [allNavItems, location.pathname])

  const commandResults = useMemo(() => {
    const q = commandQuery.trim().toLowerCase()
    if (!q) return allNavItems
    return allNavItems.filter((item) => item.label.toLowerCase().includes(q))
  }, [allNavItems, commandQuery])

  return (
    <div className="min-h-screen flex bg-[#FAF7F2] text-[#221A1D]">
      {/* Mobile Drawer Backdrop */}
      {mobileMenuOpen && (
        <div
          className="fixed inset-0 bg-[#221A1D]/45 z-40 lg:hidden"
          onClick={() => setMobileMenuOpen(false)}
        />
      )}

      {/* Deep Burgundy Sidebar */}
      <aside
        className={clsx(
          'fixed lg:sticky top-0 left-0 z-50 h-screen flex flex-col bg-[#542B35] text-[#FAF7F2] border-r border-[#44212A] transition-all duration-200 flex-shrink-0',
          sidebarCollapsed ? 'w-[76px]' : 'w-64',
          mobileMenuOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        )}
      >
        {/* Editorial Brand Header */}
        <div className="h-16 px-4 border-b border-white/10 flex items-center justify-between gap-2">
          <div className={clsx('flex items-center gap-3 min-w-0', sidebarCollapsed && 'justify-center w-full')}>
            <div className="w-9 h-9 rounded-xl bg-[#C87555] flex items-center justify-center flex-shrink-0">
              <Activity className="w-5 h-5 text-white" />
            </div>
            {!sidebarCollapsed && (
              <div className="min-w-0">
                <div className="font-display font-bold text-base tracking-tight text-white leading-none">
                  MediChain <span className="text-[#D6A34D]">AI</span>
                </div>
                <div className="text-[11px] font-medium tracking-wide text-[#F0E5D8]/70 mt-1">
                  Clinical Supply Network
                </div>
              </div>
            )}
          </div>
          <button
            className="lg:hidden p-1.5 rounded-xl text-[#F0E5D8]/80 hover:bg-white/10 hover:text-white"
            onClick={() => setMobileMenuOpen(false)}
            aria-label="Close navigation"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Navigation Sections */}
        <nav className="flex-1 overflow-y-auto px-3 py-5 space-y-6" aria-label="Main navigation">
          {filteredGroups.map((group) => (
            <div key={group.section}>
              {!sidebarCollapsed && (
                <div className="px-3 mb-2 text-[11px] font-semibold uppercase tracking-[0.12em] text-[#D6A34D]/90">
                  {group.section}
                </div>
              )}
              <div className="space-y-1">
                {group.items.map((item) => (
                  <NavLink
                    key={item.path}
                    to={item.path}
                    end={item.path === '/'}
                    onClick={() => setMobileMenuOpen(false)}
                    title={sidebarCollapsed ? item.label : undefined}
                    className={({ isActive }) =>
                      clsx(
                        'group flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-colors',
                        isActive
                          ? 'bg-[#FAF7F2] text-[#542B35] font-semibold'
                          : 'text-[#F0E5D8]/85 hover:text-white hover:bg-white/10',
                        sidebarCollapsed && 'justify-center px-0'
                      )
                    }
                  >
                    {({ isActive }) => (
                      <>
                        <item.icon
                          className={clsx(
                            'w-4 h-4 flex-shrink-0',
                            isActive ? 'text-[#C87555]' : 'text-[#F0E5D8]/80 group-hover:text-white'
                          )}
                        />
                        {!sidebarCollapsed && <span className="truncate">{item.label}</span>}
                      </>
                    )}
                  </NavLink>
                ))}
              </div>
            </div>
          ))}
        </nav>

        {/* Operator Scope & Collapse Rail */}
        <div className="p-3 border-t border-white/10 space-y-2.5">
          {!sidebarCollapsed && (
            <div className="px-3.5 py-2.5 rounded-xl bg-[#44212A] border border-white/10">
              <div className="flex items-center justify-between">
                <span className="text-[10px] font-semibold uppercase tracking-wider text-[#D6A34D]">
                  Active Role
                </span>
                <span className="w-2 h-2 rounded-full bg-[#D6A34D]" aria-hidden="true" />
              </div>
              <div className="text-xs font-semibold text-white mt-1 truncate">
                {userRole.replaceAll('_', ' ')}
              </div>
              {user?.hospital_name && (
                <div className="text-[11px] text-[#F0E5D8]/75 truncate mt-0.5">
                  {user.hospital_name}
                </div>
              )}
            </div>
          )}

          <button
            onClick={() => setSidebarCollapsed((c) => !c)}
            className="hidden lg:flex w-full items-center justify-center gap-2 px-3 py-2 rounded-xl text-xs font-medium text-[#F0E5D8]/80 hover:text-white hover:bg-white/10 transition-colors"
            aria-label={sidebarCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
          >
            {sidebarCollapsed ? (
              <ChevronRight className="w-4 h-4" />
            ) : (
              <>
                <ChevronLeft className="w-4 h-4" />
                <span>Collapse Sidebar</span>
              </>
            )}
          </button>
        </div>
      </aside>

      {/* Main Ivory Workspace */}
      <div className="flex-1 min-w-0 flex flex-col min-h-screen bg-[#FAF7F2]">
        {/* Editorial Top Header */}
        <header className="sticky top-0 z-30 h-16 border-b border-[#E4D9CB] bg-white">
          <div className="h-full px-4 sm:px-6 lg:px-8 flex items-center justify-between gap-4">
            <div className="flex items-center gap-3 min-w-0">
              <button
                className="lg:hidden p-2 rounded-xl text-[#542B35] hover:bg-[#F0E5D8]"
                onClick={() => setMobileMenuOpen(true)}
                aria-label="Open navigation"
              >
                <Menu className="w-5 h-5" />
              </button>

              <div className="flex items-center gap-2 text-xs font-medium text-[#766A68]">
                <span className="hidden sm:inline uppercase tracking-wider text-[#9A8E88]">
                  MediChain AI
                </span>
                <span className="hidden sm:inline text-[#D1C3B3]">/</span>
                <span className="font-display text-sm sm:text-base font-semibold text-[#542B35] truncate">
                  {currentPageLabel}
                </span>
              </div>
            </div>

            {/* Quick Navigation Jump */}
            <button
              type="button"
              onClick={() => {
                setCommandOpen(true)
                setCommandQuery('')
              }}
              className="hidden md:flex items-center justify-between w-72 px-3.5 py-2 rounded-xl border border-[#E4D9CB] bg-[#FAF7F2] text-xs text-[#5B5052] hover:border-[#C87555] transition-colors"
            >
              <span className="flex items-center gap-2">
                <Search className="w-3.5 h-3.5 text-[#766A68]" />
                Jump to workspace...
              </span>
              <kbd className="inline-flex items-center gap-0.5 px-2 py-0.5 rounded-lg bg-[#F0E5D8] text-[10px] font-semibold text-[#542B35]">
                <Command className="w-2.5 h-2.5" />K
              </kbd>
            </button>

            <div className="flex items-center gap-2.5">
              {/* How It Works / Onboarding Guide */}
              <button
                type="button"
                onClick={() => setHelpOpen(true)}
                className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl border border-[#E4D9CB] bg-[#FAF7F2] text-xs font-semibold text-[#542B35] hover:bg-[#F0E5D8] transition-colors"
                aria-label="How It Works"
              >
                <HelpCircle className="w-4 h-4 text-[#C87555]" />
                <span className="hidden sm:inline">How It Works</span>
              </button>

              {/* Alerts Dropdown */}
              <Dropdown>
                <DropdownTrigger asChild>
                  <button
                    className="relative p-2.5 rounded-xl border border-[#E4D9CB] bg-[#FAF7F2] text-[#542B35] hover:bg-[#F0E5D8] transition-colors"
                    aria-label="Notifications"
                  >
                    <Bell className="w-4 h-4" />
                    {unreadCount > 0 && (
                      <span className="absolute -top-1 -right-1 min-w-[18px] h-[18px] px-1 bg-[#A93838] text-white text-[10px] font-bold rounded-full flex items-center justify-center">
                        {unreadCount > 9 ? '9+' : unreadCount}
                      </span>
                    )}
                  </button>
                </DropdownTrigger>
                <div className="w-80">
                  <div className="px-4 py-3 border-b border-[#E4D9CB] bg-[#FAF7F2] flex items-center justify-between">
                    <span className="text-xs font-semibold uppercase tracking-wider text-[#542B35]">
                      Active Alerts ({unreadCount})
                    </span>
                    {unreadCount > 0 && (
                      <button
                        type="button"
                        onClick={markAllAsRead}
                        className="text-xs font-medium text-[#C87555] hover:text-[#542B35] flex items-center gap-1"
                      >
                        <CheckCheck className="w-3.5 h-3.5" /> Mark all read
                      </button>
                    )}
                  </div>
                  <div className="max-h-72 overflow-y-auto divide-y divide-[#EFE7DC]">
                    {notifications.length === 0 ? (
                      <div className="px-4 py-6 text-center text-xs text-[#766A68]">
                        No active network alerts.
                      </div>
                    ) : (
                      notifications.slice(0, 6).map((n) => (
                        <button
                          key={n.id}
                          type="button"
                          onClick={() => markAsRead(n.id)}
                          className={clsx(
                            'w-full px-4 py-3 text-left hover:bg-[#FAF7F2] transition-colors',
                            !n.read && 'bg-[#FCF8EE]'
                          )}
                        >
                          <div className="flex items-center justify-between gap-2">
                            <span className="text-xs font-semibold text-[#221A1D] truncate">
                              {n.title || 'Network Alert'}
                            </span>
                            <Badge variant={n.severity === 'CRITICAL' ? 'critical' : 'high'} size="sm">
                              {n.severity || 'WARN'}
                            </Badge>
                          </div>
                          <p className="text-xs text-[#5B5052] mt-1 line-clamp-2">{n.message}</p>
                        </button>
                      ))
                    )}
                  </div>
                </div>
              </Dropdown>

              {/* Profile Menu */}
              <Dropdown>
                <DropdownTrigger asChild>
                  <button
                    className="flex items-center gap-2.5 pl-1.5 pr-3 py-1 rounded-xl border border-[#E4D9CB] bg-[#FAF7F2] hover:bg-[#F0E5D8] transition-colors"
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
                      <div className="text-xs font-semibold text-[#221A1D] leading-tight">
                        {user?.full_name || 'Operator'}
                      </div>
                      <div className="text-[11px] text-[#766A68] leading-tight">
                        {user?.role?.replaceAll('_', ' ')}
                      </div>
                    </div>
                  </button>
                </DropdownTrigger>
                <div className="w-56">
                  <div className="px-4 py-3 border-b border-[#E4D9CB] bg-[#FAF7F2]">
                    <p className="text-sm font-semibold text-[#221A1D]">{user?.full_name}</p>
                    <p className="text-xs text-[#5B5052] truncate">{user?.email}</p>
                    <Badge variant="medium" size="sm" className="mt-2">
                      {user?.role}
                    </Badge>
                  </div>
                  <DropdownItem asChild>
                    <NavLink to="/profile">
                      <User className="w-4 h-4 text-[#542B35]" /> Profile & Access
                    </NavLink>
                  </DropdownItem>
                  <DropdownItem asChild>
                    <NavLink to="/settings">
                      <Settings className="w-4 h-4 text-[#542B35]" /> Settings
                    </NavLink>
                  </DropdownItem>
                  <div className="dropdown-divider" />
                  <DropdownItem onClick={handleLogout} className="text-[#A93838]">
                    <LogOut className="w-4 h-4" /> Sign Out
                  </DropdownItem>
                </div>
              </Dropdown>
            </div>
          </div>
        </header>

        {/* Page Body */}
        <main className="flex-1 p-5 sm:p-7 lg:p-9 max-w-[1520px] w-full mx-auto">
          <Outlet />
        </main>
      </div>

      {/* Quick Navigation Palette */}
      {commandOpen && (
        <div
          className="fixed inset-0 z-50 bg-[#221A1D]/45 flex items-start justify-center pt-24 p-4"
          onClick={() => setCommandOpen(false)}
        >
          <div
            className="w-full max-w-lg rounded-2xl border border-[#E4D9CB] bg-white shadow-xl overflow-hidden"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center gap-3 px-4 py-3.5 border-b border-[#E4D9CB] bg-[#FAF7F2]">
              <Search className="w-4 h-4 text-[#542B35]" />
              <input
                autoFocus
                type="text"
                value={commandQuery}
                onChange={(e) => setCommandQuery(e.target.value)}
                placeholder="Jump to module (e.g. Inventory, Expiry, Simulator)..."
                className="flex-1 bg-transparent text-sm outline-none text-[#221A1D] placeholder-[#9A8E88]"
              />
              <kbd className="text-[11px] font-semibold px-2 py-0.5 rounded-lg bg-[#F0E5D8] text-[#542B35]">
                ESC
              </kbd>
            </div>
            <div className="max-h-80 overflow-y-auto divide-y divide-[#EFE7DC]">
              {commandResults.map((item) => (
                <button
                  key={item.path}
                  type="button"
                  onClick={() => {
                    navigate(item.path)
                    setCommandOpen(false)
                  }}
                  className="w-full px-4 py-3 flex items-center justify-between text-left hover:bg-[#FAF7F2] transition-colors"
                >
                  <span className="flex items-center gap-3 text-sm font-medium text-[#221A1D]">
                    <item.icon className="w-4 h-4 text-[#C87555]" />
                    {item.label}
                  </span>
                  <span className="text-xs text-[#766A68]">{item.path}</span>
                </button>
              ))}
              {commandResults.length === 0 && (
                <div className="px-4 py-8 text-center text-xs text-[#766A68]">
                  No matching pages.
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* First-Time User Onboarding / How It Works Guide */}
      <Modal isOpen={helpOpen} onClose={() => setHelpOpen(false)} title="Welcome to MediChain AI — How It Works" size="lg">
        <div className="space-y-4 text-sm text-[#221A1D]">
          <p className="text-[#5B5052]">
            MediChain AI helps hospital pharmacy teams prevent medicine shortages and expiry waste across hospitals. Follow these five simple steps:
          </p>
          <ol className="space-y-3 list-decimal list-inside">
            <li className="p-3 rounded-xl bg-[#FAF7F2] border border-[#E4D9CB]">
              <strong>Check Medicine Inventory:</strong> Add batches, record daily ward dispensing, and export/import CSV spreadsheets. Oldest usable stock is always used first.
            </li>
            <li className="p-3 rounded-xl bg-[#FAF7F2] border border-[#E4D9CB]">
              <strong>Spot Shortages &amp; Expiry Early:</strong> Open <em>Shortage Predictions</em> to see medicines expected to run out, and <em>Expiry Watchlist</em> to rescue stock expiring within 30 days.
            </li>
            <li className="p-3 rounded-xl bg-[#FAF7F2] border border-[#E4D9CB]">
              <strong>Transfer Medicine to Another Hospital:</strong> When one hospital has safe extra stock (keeping its 7-day buffer intact) and another needs help, request and approve a transfer — then track Dispatch and Confirm Delivery in <em>Transfers</em>.
            </li>
            <li className="p-3 rounded-xl bg-[#FAF7F2] border border-[#E4D9CB]">
              <strong>Compare Buying vs. Transferring:</strong> In <em>Recommended Purchases</em>, compare ordering from a supplier against redistributing surplus first.
            </li>
            <li className="p-3 rounded-xl bg-[#FAF7F2] border border-[#E4D9CB]">
              <strong>Test Emergencies Safely:</strong> Use the <em>What-If Simulator</em> to simulate demand spikes or supplier delays — your live hospital stock is never modified.
            </li>
          </ol>
          <div className="flex justify-end pt-2">
            <Button onClick={() => setHelpOpen(false)}>Got It</Button>
          </div>
        </div>
      </Modal>
    </div>
  )
}
