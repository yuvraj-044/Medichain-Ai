import { clsx } from 'clsx'

const SIZE_CLASSES = {
  xs: 'w-6 h-6 text-xs',
  sm: 'w-8 h-8 text-sm',
  md: 'w-10 h-10 text-base',
  lg: 'w-12 h-12 text-lg',
  xl: 'w-16 h-16 text-xl',
}

const SHAPE_CLASSES = {
  circle: 'rounded-full',
  square: 'rounded-lg',
}

const FALLBACK_BG_CLASSES = [
  'bg-primary-100 text-primary-700 dark:bg-primary-900/30 dark:text-primary-400',
  'bg-success-100 text-success-700 dark:bg-success-900/30 dark:text-success-400',
  'bg-warning-100 text-warning-700 dark:bg-warning-900/30 dark:text-warning-400',
  'bg-info-100 text-info-700 dark:bg-info-900/30 dark:text-info-400',
  'bg-danger-100 text-danger-700 dark:bg-danger-900/30 dark:text-danger-400',
  'bg-purple-100 text-purple-700 dark:bg-purple-900/30 dark:text-purple-400',
  'bg-pink-100 text-pink-700 dark:bg-pink-900/30 dark:text-pink-400',
  'bg-indigo-100 text-indigo-700 dark:bg-indigo-900/30 dark:text-indigo-400',
]

/**
 * Generate a consistent color index from a string
 */
function getColorIndex(str) {
  let hash = 0
  for (let i = 0; i < str.length; i++) {
    hash = str.charCodeAt(i) + ((hash << 5) - hash)
  }
  return Math.abs(hash) % FALLBACK_BG_CLASSES.length
}

/**
 * Get initials from a name
 */
function getInitials(name) {
  if (!name) return '?'
  const parts = name.trim().split(/\s+/)
  if (parts.length === 1) {
    return parts[0].slice(0, 2).toUpperCase()
  }
  return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase()
}

/**
 * Avatar component for user/profile images
 * Supports image, fallback initials, status indicators, and various sizes
 */
export function Avatar({
  src,
  alt,
  fallback,
  size = 'md',
  shape = 'circle',
  status, // 'online' | 'offline' | 'busy' | 'away'
  statusPosition = 'bottom-right',
  className = '',
  ...props
}) {
  const sizeClass = SIZE_CLASSES[size]
  const shapeClass = SHAPE_CLASSES[shape]
  const hasImage = src && src.trim() !== ''

  // Generate fallback if not provided
  const fallbackText = fallback || (alt ? getInitials(alt) : '?')
  const fallbackBgClass = alt ? FALLBACK_BG_CLASSES[getColorIndex(alt)] : FALLBACK_BG_CLASSES[0]

  const statusPositionClasses = {
    'bottom-right': 'bottom-0 right-0',
    'bottom-left': 'bottom-0 left-0',
    'top-right': 'top-0 right-0',
    'top-left': 'top-0 left-0',
  }

  const statusColorClasses = {
    online: 'bg-success-500',
    offline: 'bg-neutral-400',
    busy: 'bg-danger-500',
    away: 'bg-warning-500',
  }

  const statusSizeClasses = {
    xs: 'w-1.5 h-1.5',
    sm: 'w-2 h-2',
    md: 'w-2.5 h-2.5',
    lg: 'w-3 h-3',
    xl: 'w-4 h-4',
  }

  return (
    <div
      className={clsx(
        'relative inline-flex shrink-0',
        className
      )}
      {...props}
    >
      <div
        className={clsx(
          'overflow-hidden bg-neutral-100 dark:bg-neutral-800 flex items-center justify-center',
          sizeClass,
          shapeClass,
          'ring-2 ring-white dark:ring-neutral-900'
        )}
        role="img"
        aria-label={alt || fallbackText}
      >
        {hasImage ? (
          <img
            src={src}
            alt={alt || fallbackText}
            className="w-full h-full object-cover"
            loading="lazy"
          />
        ) : (
          <span
            className={clsx(
              'font-medium select-none',
              fallbackBgClass
            )}
          >
            {fallbackText}
          </span>
        )}
      </div>

      {status && (
        <span
          className={clsx(
            'absolute border-2 border-white dark:border-neutral-900 rounded-full',
            statusPositionClasses[statusPosition],
            statusColorClasses[status] || statusColorClasses.offline,
            statusSizeClasses[size] || statusSizeClasses.md
          )}
          aria-label={`Status: ${status}`}
        />
      )}
    </div>
  )
}

/**
 * AvatarGroup - displays multiple avatars with overlap
 */
export function AvatarGroup({
  children,
  max = 5,
  size = 'md',
  className = '',
  ...props
}) {
  const avatars = Array.isArray(children) ? children : [children]
  const visibleAvatars = avatars.slice(0, max)
  const remainingCount = avatars.length - max

  return (
    <div className={clsx('flex -space-x-2', className)} {...props}>
      {visibleAvatars.map((avatar, index) => (
        <div key={index} className="relative z-10">
          {React.cloneElement(avatar, { size })}
        </div>
      ))}
      {remainingCount > 0 && (
        <div
          className={clsx(
            'flex items-center justify-center border-2 border-white dark:border-neutral-900',
            'bg-neutral-100 dark:bg-neutral-800 text-neutral-600 dark:text-neutral-400',
            'font-medium select-none',
            SIZE_CLASSES[size],
            SHAPE_CLASSES.circle
          )}
          aria-label={`${remainingCount} more people`}
        >
          +{remainingCount}
        </div>
      )}
    </div>
  )
}

Avatar.displayName = 'Avatar'
AvatarGroup.displayName = 'AvatarGroup'