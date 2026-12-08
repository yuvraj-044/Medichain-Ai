import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import path from 'path'

export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
    },
  },
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
      '/ws': {
        target: 'ws://localhost:8000',
        ws: true,
      },
    },
  },
  build: {
    // Code splitting for better loading performance
    rollupOptions: {
      output: {
        manualChunks: {
          // Vendor chunks
          'vendor-react': ['react', 'react-dom', 'react-router-dom'],
          'vendor-ui': ['clsx', 'tailwind-merge', 'lucide-react'],
          'vendor-forms': ['react-hook-form', '@hookform/resolvers', 'zod'],
          'vendor-charts': ['recharts'],
          'vendor-map': ['leaflet', 'react-leaflet'],
          'vendor-utils': ['axios', 'date-fns'],
          'vendor-toast': ['react-hot-toast'],
          // Feature chunks (loaded on demand)
          'page-dashboard': ['@/pages/Dashboard'],
          'page-hospitals': ['@/pages/Hospitals/HospitalList', '@/pages/Hospitals/HospitalDetail'],
          'page-medicines': ['@/pages/Medicines/MedicineList', '@/pages/Medicines/MedicineDetail'],
          'page-inventory': ['@/pages/Inventory', '@/pages/Inventory/InventoryDetail'],
          'page-forecasting': ['@/pages/Forecasting'],
          'page-expiry': ['@/pages/Expiry'],
          'page-redistribution': ['@/pages/Redistribution'],
          'page-transfers': ['@/pages/Transfers'],
          'page-procurement': ['@/pages/Procurement'],
          'page-simulator': ['@/pages/Simulator'],
          'page-networkmap': ['@/pages/NetworkMap'],
          'page-analytics': ['@/pages/Analytics'],
          'page-aiassistant': ['@/pages/AIAssistant'],
          'page-settings': ['@/pages/Settings'],
          'page-profile': ['@/pages/Profile'],
        },
      },
    },
    // Increase chunk size warning limit
    chunkSizeWarningLimit: 600,
    // Generate source maps for production debugging
    sourcemap: true,
    // Minify with esbuild (faster) or terser (smaller)
    minify: 'esbuild',
    // CSS code splitting
    cssCodeSplit: true,
  },
})