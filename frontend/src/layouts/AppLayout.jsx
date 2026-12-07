import { Outlet, NavLink, useNavigate } from 'react-router-dom'
import { useState } from 'react'
import { useAuth } from '../contexts/AuthContext'
import { useNotification } from '../contexts/NotificationContext'
import {
  LayoutDashboard,
  Building2,
  Pill,
  Package,
  BarChart2,
  AlertTriangle,
  ArrowRightLeft,
  ShoppingCart,
  Activity,
  MapPin,
  FileText,
  Settings,
  LogOut,
  Menu,
  X,
  User,
  Bell,
  ChevronDown,
} from 'lucide-react'
import { clsx } from 'clsx'

const navigation = [
  { name: 'Dashboard', href: '/', icon: LayoutDashboard, roles: ['*'] },
  { name: 'Hospitals', href: '/hospitals', icon: Building2, roles: ['SUPER_ADMIN', 'NETWORK_ADMIN', 'HOSPITAL_MANAGER', 'VIEWER'] },
  { name: 'Medicines', href: '/medicines', icon: Pill, roles: ['SUPER_ADMIN', 'NETWORK_ADMIN', 'HOSPITAL_MANAGER', 'PHARMACY_STAFF', 'VIEWER'] },
  { name: 'Inventory', href: '/inventory', icon: Package, roles: ['SUPER_ADMIN', 'NETWORK_ADMIN', 'HOSPITAL_MANAGER', 'PHARMACY_STAFF', 'VIEWER'] },
  { name: 'Consumption', href: '/consumption', icon: BarChart2, roles: ['SUPER_ADMIN', 'NETWORK_ADMIN', 'HOSPITAL_MANAGER', 'PHARMACY_STAFF'] },
  { name: 'Forecasting', href: '/forecasting', icon: Activity, roles: ['SUPER_ADMIN', 'NETWORK_ADMIN', 'HOSPITAL_MANAGER', 'VIEWER'] },
  { name: 'Expiry', href: '/expiry', icon: AlertTriangle, roles: ['SUPER_ADMIN', 'NETWORK_ADMIN', 'HOSPITAL_MANAGER', 'PHARMACY_STAFF', 'VIEWER'] },
  { name: 'Redistribution', href: '/redistribution', icon: ArrowRightLeft, roles: ['SUPER_ADMIN', 'NETWORK_ADMIN', 'HOSPITAL_MANAGER'] },
  { name: 'Procurement', href: '/procurement', icon: ShoppingCart, roles: ['SUPER_ADMIN', 'NETWORK_ADMIN', 'HOSPITAL_MANAGER'] },
  { name: 'Simulator', href: '/simulator', icon: Activity, roles: ['SUPER_ADMIN', 'NETWORK_ADMIN'] },
  { name: 'Network Map', href: '/network-map', icon: MapPin, roles: ['SUPER_ADMIN', 'NETWORK_ADMIN', 'HOSPITAL_MANAGER', 'VIEWER'] },
  { name: 'Analytics', href: '/analytics', icon: FileText, roles: ['SUPER_ADMIN', 'NETWORK_ADMIN', 'HOSPITAL_MANAGER', 'VIEWER'] },
  { name: 'Settings', href: '/settings', icon: Settings, roles: ['SUPER_ADMIN', 'NETWORK_ADMIN', 'HOSPITAL_MANAGER'] },
]

export default function AppLayout() {
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const { user, logout, hasPermission } = useAuth()
  const { success } = useNotification()
  const navigate = useNavigate()

  const handleLogout = async () => {
    await logout()
    success('Logged out successfully')
    navigate('/login')
  }

  const filteredNavigation = navigation.filter((item) =>
    item.roles.includes('*') || (user && item.roles.includes(user.role))
  )

  return (
    <div className="min-h-screen bg-neutral-50 dark:bg-neutral-950">
      {/* Mobile sidebar overlay */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/50 lg:hidden"
          onClick={() => setSidebarOpen(false)}
          aria-hidden="true"
        />
      )}

      {/* Sidebar */}
      <aside
        className={clsx(
          'fixed inset-y-0 left-0 z-50 w-72 bg-white dark:bg-neutral-900 border-r border-neutral-200 dark:border-neutral-700 transform transition-transform duration-300 ease-in-out lg:translate-x-0',
          sidebarOpen ? 'translate-x-0' : '-translate-x-full'
        )}
        aria-label="Sidebar navigation"
      >
        <div className="flex flex-col h-full">
          {/* Logo */}
          <div className="flex items-center justify-between h-16 px-6 border-b border-neutral-200 dark:border-neutral-700">
            <NavLink to="/" className="flex items-center gap-2" aria-label="MediChain AI Home">
              <div className="w-8 h-8 rounded-lg bg-primary-500 flex items-center justify-center">
                <Pill className="w-5 h-5 text-white" />
              </div>
              <span className="text-xl font-bold text-neutral-900 dark:text-white">MediChain AI</span>
            </NavLink>
            <button
              className="lg:hidden p-2 rounded-md text-neutral-500 hover:text-neutral-700 hover:bg-neutral-100 dark:hover:bg-neutral-800"
              onClick={() => setSidebarOpen(false)}
              aria-label="Close sidebar"
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          {/* Navigation */}
          <nav className="flex-1 overflow-y-auto px-4 py-4 space-y-1" aria-label="Main navigation">
            {filteredNavigation.map((item) => (
              <NavLink
                key={item.name}
                to={item.href}
                className={({ isActive }) =>
                  clsx(
                    'flex items-center gap-3 px-3 py-2.5 rounded-md text-sm font-medium transition-colors',
                    isActive
                      ? 'bg-primary-50 text-primary-700 dark:bg-primary-900/30 dark:text-primary-400'
                      : 'text-neutral-600 hover:text-neutral-900 hover:bg-neutral-100 dark:text-neutral-400 dark:hover:text-white dark:hover:bg-neutral-800'
                  )
                }
                onClick={() => setSidebarOpen(false)}
                aria-current={({ isActive }) => (isActive ? 'page' : undefined)}
              >
                <item.icon className="w-5 h-5 flex-shrink-0" aria-hidden="true" />
                {item.name}
              </NavLink>
            ))}
          </nav>

          {/* User section */}
          <div className="p-4 border-t border-neutral-200 dark:border-neutral-700">
            <div className="flex items-center gap-3 px-3 py-2">
              <div className="w-10 h-10 rounded-full bg-primary-100 dark:bg-primary-900/30 flex items-center justify-center">
                <User className="w-5 h-5 text-primary-600 dark:text-primary-400" />
              </div>
              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium text-neutral-900 dark:text-white truncate">
                  {user?.full_name || 'User'}
                </p>
                <p className="text-xs text-neutral-500 dark:text-neutral-400 truncate capitalize">
                  {user?.role?.replace('_', ' ').toLowerCase() || 'viewer'}
                </p>
              </div>
            </div>
            <button
              onClick={handleLogout}
              className="w-full mt-3 flex items-center justify-center gap-2 px-3 py-2 text-sm font-medium text-neutral-600 dark:text-neutral-400 rounded-md hover:bg-neutral-100 dark:hover:bg-neutral-800 hover:text-neutral-900 dark:hover:text-white transition-colors"
            >
              <LogOut className="w-5 h-5" />
              Sign out
            </button>
          </div>
        </div>
      </aside>

      {/* Main content */}
      <div className="lg:pl-72">
        {/* Header */}
        <header className="sticky top-0 z-30 h-16 bg-white dark:bg-neutral-900 border-b border-neutral-200 dark:border-neutral-700">
          <div className="flex items-center justify-between h-full px-4 sm:px-6">
            <button
              className="lg:hidden p-2 rounded-md text-neutral-500 hover:text-neutral-700 hover:bg-neutral-100 dark:hover:bg-neutral-800"
              onClick={() => setSidebarOpen(true)}
              aria-label="Open sidebar"
            >
              <Menu className="w-6 h-6" />
            </button>

            <div className="flex-1 lg:flex-none" />

            <div className="flex items-center gap-4">
              {/* Notifications */}
              <button
                className="relative p-2 rounded-full text-neutral-500 hover:text-neutral-700 hover:bg-neutral-100 dark:hover:bg-neutral-800 transition-colors"
                aria-label="Notifications"
              >
                <Bell className="w-5 h-5" />
                <span className="absolute top-1 right-1 w-2 h-2 bg-danger-500 rounded-full" />
              </button>

              {/* User menu */}
              <div className="relative">
                <button
                  className="flex items-center gap-2 p-2 rounded-full text-neutral-500 hover:text-neutral-700 hover:bg-neutral-100 dark:hover:bg-neutral-800 transition-colors"
                  aria-label="User menu"
                  aria-expanded="false"
                  aria-haspopup="true"
                >
                  <div className="w-8 h-8 rounded-full bg-primary-100 dark:bg-primary-900/30 flex items-center justify-center">
                    <User className="w-4 h-4 text-primary-600 dark:text-primary-400" />
                  </div>
                  <span className="hidden sm:block text-sm font-medium text-neutral-700 dark:text-neutral-300">
                    {user?.full_name || 'User'}
                  </span>
                  <ChevronDown className="w-4 h-4 hidden sm:block" />
                </button>
              </div>
            </div>
          </div>
        </header>

        {/* Page content */}
        <main className="p-4 sm:p-6 lg:p-8" role="main">
          <Outlet />
        </main>
      </div>
    </div>
  )
}