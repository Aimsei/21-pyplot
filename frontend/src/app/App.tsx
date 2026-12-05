import { BrowserRouter, NavLink, Route, Routes } from 'react-router-dom'
import { useAuth } from './providers'
import { AskPage } from '@/features/ask_routing/pages/AskPage'
import { InitiativesPage } from '@/features/initiatives/pages/InitiativesPage'
import { QuestionsPage } from '@/features/questions/pages/QuestionsPage'
import { SkillsPage } from '@/features/skills/pages/SkillsPage'
import { AdminPage } from '@/features/admin/pages/AdminPage'

export default function App() {
  const { user, devUsers, selectDevUser, loading } = useAuth()

  return (
    <BrowserRouter>
      <header className="layout-header">
        <strong>Expert Finder</strong>
        <nav className="layout-nav">
          <NavLink to="/" end className={({ isActive }) => (isActive ? 'active' : '')}>
            Rechercher
          </NavLink>
          <NavLink to="/initiatives" className={({ isActive }) => (isActive ? 'active' : '')}>
            Initiatives
          </NavLink>
          <NavLink to="/questions" className={({ isActive }) => (isActive ? 'active' : '')}>
            Questions
          </NavLink>
          <NavLink to="/skills" className={({ isActive }) => (isActive ? 'active' : '')}>
            Compétences
          </NavLink>
          {user?.is_admin && (
            <NavLink to="/admin" className={({ isActive }) => (isActive ? 'active' : '')}>
              Admin
            </NavLink>
          )}
        </nav>
        {devUsers.length > 0 && (
          <select
            className="input"
            style={{ width: 'auto' }}
            value={user?.id ?? ''}
            onChange={(e) => selectDevUser(e.target.value || null)}
            disabled={loading}
          >
            {devUsers.map((u) => (
              <option key={u.id} value={u.id}>
                {u.full_name} ({u.role})
              </option>
            ))}
          </select>
        )}
      </header>
      <main className="layout-main">
        <Routes>
          <Route path="/" element={<AskPage />} />
          <Route path="/initiatives" element={<InitiativesPage />} />
          <Route path="/questions" element={<QuestionsPage />} />
          <Route path="/skills" element={<SkillsPage />} />
          <Route path="/admin" element={<AdminPage />} />
        </Routes>
      </main>
    </BrowserRouter>
  )
}
