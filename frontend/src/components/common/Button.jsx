import { forwardRef } from 'react'
import { clsx } from 'clsx'

const variants = {
  primary: 'bg-[#C87555] text-white hover:bg-[#B26244] focus:ring-[#C87555]',
  secondary: 'bg-[#F0E5D8] text-[#221A1D] border border-[#E4D9CB] hover:bg-[#E7D8C7] focus:ring-[#C87555]',
  burgundy: 'bg-[#542B35] text-white hover:bg-[#44212A] focus:ring-[#542B35]',
  outline: 'border border-[#D1C3B3] bg-white text-[#221A1D] hover:border-[#C87555] hover:bg-[#FAF7F2] focus:ring-[#C87555]',
  ghost: 'text-[#5B5052] hover:bg-[#F0E5D8] hover:text-[#221A1D] focus:ring-[#C87555]',
  danger: 'bg-[#A93838] text-white hover:bg-[#8F2D2D] focus:ring-[#A93838]',
  success: 'bg-[#542B35] text-white hover:bg-[#44212A] focus:ring-[#542B35]',
  warning: 'bg-[#D6A34D] text-[#221A1D] hover:bg-[#C3903B] focus:ring-[#D6A34D]',
  info: 'bg-[#F0E5D8] text-[#542B35] border border-[#DFCBB5] hover:bg-[#E7D8C7] focus:ring-[#542B35]',
}

const sizes = {
  xs: 'px-2.5 py-1.5 text-xs',
  sm: 'px-3 py-1.5 text-sm',
  md: 'px-4 py-2.5 text-sm',
  lg: 'px-6 py-3 text-base',
  xl: 'px-8 py-3.5 text-lg',
}

const Button = forwardRef(function Button(
  {
    children,
    variant = 'primary',
    size = 'md',
    className = '',
    disabled = false,
    loading = false,
    fullWidth = false,
    leftIcon,
    rightIcon,
    type = 'button',
    ...props
  },
  ref
) {
  return (
    <button
      ref={ref}
      type={type}
      disabled={disabled || loading}
      className={clsx(
        'inline-flex items-center justify-center font-medium rounded-xl transition-colors duration-150',
        'focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-offset-[#FAF7F2]',
        'disabled:opacity-50 disabled:cursor-not-allowed',
        variants[variant] || variants.primary,
        sizes[size] || sizes.md,
        fullWidth && 'w-full',
        className
      )}
      {...props}
    >
      {loading ? (
        <>
          <svg
            className="animate-spin -ml-1 mr-2 h-4 w-4"
            xmlns="http://www.w3.org/2000/svg"
            fill="none"
            viewBox="0 0 24 24"
          >
            <circle
              className="opacity-25"
              cx="12"
              cy="12"
              r="10"
              stroke="currentColor"
              strokeWidth="4"
            />
            <path
              className="opacity-75"
              fill="currentColor"
              d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
            />
          </svg>
          Loading...
        </>
      ) : (
        <>
          {leftIcon && <span className="mr-2 flex-shrink-0">{leftIcon}</span>}
          {children}
          {rightIcon && <span className="ml-2 flex-shrink-0">{rightIcon}</span>}
        </>
      )}
    </button>
  )
})

Button.displayName = 'Button'

export { Button }
