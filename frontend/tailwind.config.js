/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  darkMode: ['class', '[data-theme="dark"]'],
  theme: {
    extend: {
      colors: {
        // Surgical Viridian (Primary Clinical Brand)
        primary: {
          50: '#ecf7f4',
          100: '#d0ece4',
          200: '#a3d9cb',
          300: '#6bbfaa',
          400: '#35a289',
          500: '#0a5c4a',
          600: '#084b3c',
          700: '#063b30',
          800: '#052e25',
          900: '#031f19',
        },
        // Phosphor Jade / Verified Surplus
        success: {
          50: '#ecfdf5',
          100: '#d1fae5',
          200: '#a7f3d0',
          300: '#6ee7b7',
          400: '#2dd4a7',
          500: '#0f8a66',
          600: '#0a6f52',
          700: '#075740',
          800: '#064432',
          900: '#042f22',
        },
        // Amber Ochre (Expiry / Caution)
        warning: {
          50: '#fef8ec',
          100: '#fcecc8',
          200: '#f8d68b',
          300: '#f3bc4d',
          400: '#efa322',
          500: '#c97a10',
          600: '#a8600b',
          700: '#85490b',
          800: '#6a3a0d',
          900: '#532d0c',
        },
        // Signal Vermilion (Critical Stockout / Emergency)
        danger: {
          50: '#fef2ef',
          100: '#fde0da',
          200: '#fabdb1',
          300: '#f6917d',
          400: '#f06348',
          500: '#d64227',
          600: '#b5311a',
          700: '#912513',
          800: '#752013',
          900: '#5e1c12',
        },
        // Prussian Blueprint (Forecast Trajectory)
        info: {
          50: '#eff5fc',
          100: '#dbe8f8',
          200: '#bad2f2',
          300: '#8db4e9',
          400: '#5a90dc',
          500: '#1d4e89',
          600: '#174073',
          700: '#12335c',
          800: '#0f294a',
          900: '#0b1e38',
        },
        // Warm Alabaster & Mineral Obsidian Neutrals
        neutral: {
          0: '#fcfbf7',
          50: '#f4f1ea',
          100: '#eae5da',
          200: '#d6d0c4',
          300: '#bcb5a6',
          400: '#8c8678',
          500: '#52605b',
          600: '#3c4743',
          700: '#24332d',
          800: '#18221e',
          900: '#111916',
          950: '#0a0f0d',
        },
      },
      fontFamily: {
        display: ['"Space Grotesk"', 'system-ui', 'sans-serif'],
        sans: ['"Plus Jakarta Sans"', 'system-ui', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'monospace'],
      },
      borderRadius: {
        none: '0',
        sm: '0.2rem',
        md: '0.35rem',
        lg: '0.5rem',
        xl: '0.75rem',
        full: '9999px',
      },
      boxShadow: {
        sm: '0 1px 2px 0 rgb(17 25 22 / 0.04)',
        md: '0 4px 12px -2px rgb(17 25 22 / 0.06)',
        lg: '0 12px 24px -6px rgb(17 25 22 / 0.09)',
        xl: '0 24px 40px -12px rgb(17 25 22 / 0.14)',
      },
    },
  },
  plugins: [],
}
