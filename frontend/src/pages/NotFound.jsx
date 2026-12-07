import { Link } from 'react-router-dom'
import { Home, Search, AlertCircle } from 'lucide-react'

export default function NotFound() {
  return (
    <div className="min-h-[60vh] flex items-center justify-center px-4">
      <div className="text-center">
        <div className="w-20 h-20 mx-auto mb-6 rounded-full bg-danger-100 dark:bg-danger-900/30 flex items-center justify-center">
          <AlertCircle className="w-10 h-10 text-danger-600 dark:text-danger-400" />
        </div>
        <h1 className="text-4xl font-bold text-neutral-900 dark:text-white mb-2">404</h1>
        <p className="text-xl text-neutral-500 dark:text-neutral-400 mb-6">Page not found</p>
        <p className="text-neutral-500 dark:text-neutral-400 mb-8 max-w-md mx-auto">
          Sorry, we couldn't find the page you're looking for. It might have been moved or doesn't exist.
        </p>
        <div className="flex flex-col sm:flex-row items-center justify-center gap-4">
          <Link to="/" className="btn-primary">
            <Home className="w-4 h-4" />
            Go to Dashboard
          </Link>
          <button className="btn-secondary">
            <Search className="w-4 h-4" />
            Search
          </button>
        </div>
      </div>
    </div>
  )
}