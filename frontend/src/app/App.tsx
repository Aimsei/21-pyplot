import { Routes, Route, Link, useLocation } from 'react-router-dom'
import AskRouting from '../features/ask_routing/AskRouting'
import ReroutingFeedback from '../features/rerouting_feedback/ReroutingFeedback'
import Initiatives from '../features/initiatives/Initiatives'
import ProfileShield from '../features/profile_shield/ProfileShield'
import ManagerWorkspace from '../features/manager_workspace/ManagerWorkspace'
import AdminConfig from '../features/admin_config/AdminConfig'
import { useConfig } from './ConfigContext'

export default function App() {
  const location = useLocation()
  const { config } = useConfig()

  const navItems = [
    { path: '/', label: 'Poser une question', component: AskRouting },
    { path: '/rerouting', label: 'Rerouting', component: ReroutingFeedback },
    { path: '/initiatives', label: 'Projets & Idées', component: Initiatives },
    { path: '/profile', label: 'Mon Profil', component: ProfileShield },
    { path: '/manager', label: 'Espace Manager', component: ManagerWorkspace },
    { path: '/admin', label: 'Admin', component: AdminConfig },
  ]

  return (
    <div className="app-layout">
      <nav className="sidebar">
        <h1 className="app-title">Expert Finder</h1>
        {config && (
          <div className="config-badge">
            Mode idées: {config.governance.idea_publication_mode === 'manager_validation' ? 'Validation manager' : 'Base ouverte'}
          </div>
        )}
        <ul className="nav-list">
          {navItems.map((item) => (
            <li key={item.path}>
              <Link
                to={item.path}
                className={location.pathname === item.path ? 'nav-link active' : 'nav-link'}
              >
                {item.label}
              </Link>
            </li>
          ))}
        </ul>
      </nav>
      <main className="main-content">
        <Routes>
          {navItems.map((item) => (
            <Route key={item.path} path={item.path} element={<item.component />} />
          ))}
        </Routes>
      </main>
    </div>
  )
}
