import React from 'react'
import ReactDOM from 'react-dom/client'
import { Toaster } from 'react-hot-toast'
import App from './App.jsx'
import './styles/index.css'

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <App />
    <Toaster
      position="top-right"
      toastOptions={{
        duration: 4000,
        style: {
          background: '#FFFFFF',
          color: '#221A1D',
          border: '1px solid #E4D9CB',
          borderRadius: '12px',
          boxShadow: '0 4px 12px -2px rgba(34, 26, 29, 0.08)',
          fontFamily: '"DM Sans", system-ui, sans-serif',
        },
        success: {
          iconTheme: {
            primary: '#542B35',
            secondary: '#FAF7F2',
          },
        },
        error: {
          iconTheme: {
            primary: '#A93838',
            secondary: '#FFFFFF',
          },
        },
      }}
    />
  </React.StrictMode>
)
