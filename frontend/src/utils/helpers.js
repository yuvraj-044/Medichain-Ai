import { clsx } from 'clsx'

export function cn(...inputs) {
  return clsx(inputs)
}

export function formatNumber(num) {
  if (num >= 1000000) {
    return (num / 1000000).toFixed(1) + 'M'
  }
  if (num >= 1000) {
    return (num / 1000).toFixed(1) + 'K'
  }
  return num.toString()
}

export function formatCurrency(amount, currency = 'USD') {
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency,
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(amount)
}

export function formatDate(date, options = {}) {
  const defaultOptions = {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    ...options,
  }
  return new Date(date).toLocaleDateString('en-US', defaultOptions)
}

export function formatDateTime(date) {
  return formatDate(date, {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

export function getInitials(name) {
  return name
    .split(' ')
    .map((part) => part[0])
    .join('')
    .toUpperCase()
    .slice(0, 2)
}

export function truncate(str, length = 50) {
  if (str.length <= length) return str
  return str.slice(0, length) + '...'
}

export function debounce(func, wait) {
  let timeout
  return function executedFunction(...args) {
    const later = () => {
      clearTimeout(timeout)
      func(...args)
    }
    clearTimeout(timeout)
    timeout = setTimeout(later, wait)
  }
}

export function generateId() {
  return Math.random().toString(36).substring(2, 15)
}

export const ROLES = {
  SUPER_ADMIN: 'SUPER_ADMIN',
  NETWORK_ADMIN: 'NETWORK_ADMIN',
  HOSPITAL_MANAGER: 'HOSPITAL_MANAGER',
  PHARMACY_STAFF: 'PHARMACY_STAFF',
  VIEWER: 'VIEWER',
}

export const ROLE_LABELS = {
  SUPER_ADMIN: 'Super Admin',
  NETWORK_ADMIN: 'Network Admin',
  HOSPITAL_MANAGER: 'Hospital Manager',
  PHARMACY_STAFF: 'Pharmacy Staff',
  VIEWER: 'Viewer',
}

export const ROLE_HIERARCHY = {
  SUPER_ADMIN: 5,
  NETWORK_ADMIN: 4,
  HOSPITAL_MANAGER: 3,
  PHARMACY_STAFF: 2,
  VIEWER: 1,
}

export function hasRole(userRole, requiredRole) {
  return ROLE_HIERARCHY[userRole] >= ROLE_HIERARCHY[requiredRole]
}

export const STATUS_COLORS = {
  critical: 'badge-critical',
  high: 'badge-high',
  medium: 'badge-medium',
  low: 'badge-low',
  normal: 'badge-low',
  warning: 'badge-high',
  info: 'badge-medium',
  success: 'badge-low',
  pending: 'badge-medium',
  approved: 'badge-low',
  rejected: 'badge-critical',
  in_transit: 'badge-medium',
  completed: 'badge-low',
  cancelled: 'badge-neutral',
  draft: 'badge-neutral',
}

export const PRIORITY_COLORS = {
  CRITICAL: 'badge-critical',
  HIGH: 'badge-high',
  NORMAL: 'badge-medium',
  LOW: 'badge-low',
  EMERGENCY: 'badge-critical',
}