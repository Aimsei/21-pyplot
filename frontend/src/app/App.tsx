import { BrowserRouter, NavLink, Route, Routes, useNavigate } from 'react-router-dom'
import { useAuth } from './providers'
import { AskPage } from '@/features/ask_routing/pages/AskPage'
import { InitiativesPage } from '@/features/initiatives/pages/InitiativesPage'
import { QuestionsPage } from '@/features/questions/pages/QuestionsPage'
import { SkillsPage } from '@/features/skills/pages/SkillsPage'
import { FeedbackPage } from '@/features/rerouting_feedback/pages/FeedbackPage'
import { ProfilePage } from '@/features/profile_shield/pages/ProfilePage'
import { ManagerPage } from '@/features/manager_workspace/pages/ManagerPage'
import { AdminConfigPage } from '@/features/admin_config/pages/AdminConfigPage'

function AskPageWrapper() {
  const navigate = useNavigate()
  return <AskPage onOpenFeedback={() => navigate('/feedback')} />
}

export default function App() {
  const { user, devUsers, selectDevUser, loading } = useAuth()

  return (
    <BrowserRouter>
      <div className="classification-stripe" aria-hidden="true" />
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
          <NavLink to="/feedback" className={({ isActive }) => (isActive ? 'active' : '')}>
            Feedback
          </NavLink>
          <NavLink to="/profile" className={({ isActive }) => (isActive ? 'active' : '')}>
            Profil
          </NavLink>
          <NavLink to="/skills" className={({ isActive }) => (isActive ? 'active' : '')}>
            Compétences
          </NavLink>
          {user?.is_manager_or_admin && (
            <NavLink to="/manager" className={({ isActive }) => (isActive ? 'active' : '')}>
              Manager
            </NavLink>
          )}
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
          <Route path="/" element={<AskPageWrapper />} />
          <Route path="/initiatives" element={<InitiativesPage />} />
          <Route path="/questions" element={<QuestionsPage />} />
          <Route path="/feedback" element={<FeedbackPage />} />
          <Route path="/profile" element={<ProfilePage />} />
          <Route path="/skills" element={<SkillsPage />} />
          <Route path="/manager" element={<ManagerPage />} />
          <Route path="/admin" element={<AdminConfigPage />} />
        </Routes>
      </main>
    </BrowserRouter>
  )
}
