import { Outlet, Link, useLocation } from 'react-router-dom'
import { Film, BarChart3, Database, Home } from 'lucide-react'

export default function Layout() {
  const location = useLocation()

  const isActive = (path: string) => {
    return location.pathname === path
  }

  return (
    <div className="min-h-screen bg-slate-900">
      {/* Header */}
      <header className="bg-slate-800 border-b border-slate-700">
        <div className="container mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <Link to="/" className="flex items-center space-x-2">
              <div className="text-3xl">🍅</div>
              <div>
                <h1 className="text-2xl font-bold text-white">RT Analytics</h1>
                <p className="text-sm text-slate-400">Advanced Rotten Tomatoes Analytics</p>
              </div>
            </Link>
          </div>
        </div>
      </header>

      {/* Navigation */}
      <nav className="bg-slate-800/50 border-b border-slate-700">
        <div className="container mx-auto px-4">
          <div className="flex space-x-8">
            <NavLink to="/" icon={<Home size={18} />} active={isActive('/')}>
              Dashboard
            </NavLink>
            <NavLink to="/movies" icon={<Film size={18} />} active={isActive('/movies')}>
              Movies
            </NavLink>
            <NavLink to="/analytics" icon={<BarChart3 size={18} />} active={isActive('/analytics')}>
              Analytics
            </NavLink>
            <NavLink to="/scraper" icon={<Database size={18} />} active={isActive('/scraper')}>
              Scraper
            </NavLink>
          </div>
        </div>
      </nav>

      {/* Main Content */}
      <main className="container mx-auto px-4 py-8">
        <Outlet />
      </main>

      {/* Footer */}
      <footer className="bg-slate-800 border-t border-slate-700 mt-auto">
        <div className="container mx-auto px-4 py-6">
          <p className="text-center text-slate-400 text-sm">
            Rotten Tomatoes Analytics Platform v1.0.0
          </p>
        </div>
      </footer>
    </div>
  )
}

function NavLink({ to, icon, children, active }: any) {
  return (
    <Link
      to={to}
      className={`flex items-center space-x-2 px-4 py-3 border-b-2 transition-colors ${
        active
          ? 'border-primary text-white'
          : 'border-transparent text-slate-400 hover:text-white'
      }`}
    >
      {icon}
      <span>{children}</span>
    </Link>
  )
}
