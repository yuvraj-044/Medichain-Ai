import { RouterProvider } from 'react-router-dom'
import { router } from './routes'
import { AuthProvider } from './contexts/AuthContext'
import { NotificationProvider } from './contexts/NotificationContext'

function App() {
  return (
    <AuthProvider>
      <NotificationProvider>
        <RouterProvider router={router} fallbackElement={<div className="min-h-screen flex items-center justify-center">Loading...</div>} />
      </NotificationProvider>
    </AuthProvider>
  )
}

export default App