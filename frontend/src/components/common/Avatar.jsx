import React from 'react'
import { clsx } from 'clsx'

const SIZE_CLASSES = {
  xs: 'w-6 h-6 text-xs',
  sm: 'w-8 h-8 text-xs',
  md: 'w-10 h-10 text-sm',
  lg: 'w-12 h-12 text-base',
  xl: 'w-16 h-16 text-xl',
}

const SHAPE_CLASSES = {
  circle: 'rounded-full',
  square: 'rounded-xl',
}

const FALLBACK_BG_CLASSES = [
  'bg-[#542B35] text-white',
  'bg-[#C87555] text-white',
  'bg-[#F0E5D8] text-[#542B35]',
  'bg-[#D6A34D] text-[#221A1D]',
  'bg-[#42373A] text-white',
]

function getColorIndex(str) {
  let hash = 0
  for (let i = 0; i < str.length; i++) {
    hash = str.charCodeAt(i) + ((hash << 5) - hash)
  }
  return Math.abs(hash) % FALLBACK_BG_CLASSES.length
}

function getInitials(name) {
  if (!name) return '?'
  const parts = name.trim().split(/\s+/)
  if (parts.length === 1) {
    return parts[0].slice(0, 2).toUpperCase()
  }
  return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase()
}

export function Avatar({
  src,
  alt,
  fallback,
  size = 'md',
  shape = 'circle',
  status,
  statusPosition = 'bottom-right',
  className = '',
  ...props
}) {
  const sizeClass = SIZE_CLASSES[size] || SIZE_CLASSES.md
  const shapeClass = SHAPE_CLASSES[shape] || SHAPE_CLASSES.circle
  const hasImage = src && src.trim() !== ''

  const fallbackText = fallback || (alt ? getInitials(alt) : '?')
  const fallbackBgClass = alt ? FALLBACK_BG_CLASSES[getColorIndex(alt)] : FALLBACK_BG_CLASSES[0]

  const statusPositionClasses = {
    'bottom-right': 'bottom-0 right-0',
    'bottom-left': 'bottom-0 left-0',
    'top-right': 'top-0 right-0',
    'top-left': 'top-0 left-0',
  }

  const statusColorClasses = {
    online: 'bg-[#542B35]',
    offline: 'bg-[#9A8E88]',
    busy: 'bg-[#A93838]',
    away: 'bg-[#D6A34D]',
  }

  const statusSizeClasses = {
    xs: 'w-1.5 h-1.5',
    sm: 'w-2 h-2',
    md: 'w-2.5 h-2.5',
    lg: 'w-3 h-3',
    xl: 'w-4 h-4',
  }

  return (
    <div className={clsx('relative inline-flex shrink-0', className)} {...props}>
      <div
        className={clsx(
          'overflow-hidden flex items-center justify-center ring-2 ring-white',
          !hasImage && fallbackBgClass,
          sizeClass,
          shapeClass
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
          <span className="font-semibold select-none">{fallbackText}</span>
        )}
      </div>

      {status && (
        <span
          className={clsx(
            'absolute border-2 border-white rounded-full',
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
            'flex items-center justify-center border-2 border-white',
            'bg-[#F0E5D8] text-[#542B35]',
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
