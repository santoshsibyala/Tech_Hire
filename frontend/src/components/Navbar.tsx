import { NavLink } from 'react-router-dom'

export default function Navbar() {
  const link = ({ isActive }: { isActive: boolean }) =>
    `px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
      isActive
        ? 'bg-violet-100 text-violet-700'
        : 'text-gray-600 hover:text-gray-900 hover:bg-gray-100'
    }`

  return (
    <nav className="border-b border-gray-200 bg-white sticky top-0 z-10">
      <div className="max-w-5xl mx-auto px-4 h-14 flex items-center justify-between">
        <NavLink to="/" className="font-bold text-gray-900 text-lg tracking-tight">
          TechHire<span className="text-violet-600">Intel</span>
        </NavLink>
        <div className="flex gap-1">
          <NavLink to="/jobs" className={link}>Browse Jobs</NavLink>
          <NavLink to="/search" className={link}>Market Search</NavLink>
          <NavLink to="/analyze" className={link}>Analyze Resume</NavLink>
        </div>
      </div>
    </nav>
  )
}
