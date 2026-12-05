import { useState, useEffect } from 'react'
import { apiClient } from '../../shared/apiClient'
import { useConfig } from '../../app/ConfigContext'

interface UserSkill {
  id: string
  skill_id: string
  skill_name: string
  validation_status: string
}

interface ShieldStatus {
  availability: string
  weekly_quota: number
  sollicitations_last_7_days: number
  smoothing_multiplier: number
  badges: string[]
}

export default function ProfileShield() {
  const { config } = useConfig()
  const [skills, setSkills] = useState<UserSkill[]>([])
  const [shield, setShield] = useState<ShieldStatus | null>(null)
  const [availability, setAvailability] = useState('available')
  const [focusUntil, setFocusUntil] = useState('')

  useEffect(() => {
    apiClient.get('/api/v1/profile/skills').then((res) => setSkills(res.data)).catch(console.error)
    apiClient.get('/api/v1/profile/shield').then((res) => setShield(res.data)).catch(console.error)
  }, [])

  const maxFocusDays = config?.shield.focus_max_duration_days_by_role?.default || 14

  const handleValidate = async (skillId: string, action: 'validate' | 'mask') => {
    await apiClient.post(`/api/v1/profile/skills/${skillId}/validate`, { action })
    const res = await apiClient.get('/api/v1/profile/skills')
    setSkills(res.data)
  }

  const handleAvailability = async () => {
    await apiClient.patch('/api/v1/profile/availability', {
      status: availability,
      focus_until: availability === 'focus' && focusUntil ? new Date(focusUntil).toISOString() : null,
    })
    const res = await apiClient.get('/api/v1/profile/shield')
    setShield(res.data)
  }

  return (
    <div>
      <h2>Mon Profil & Bouclier</h2>

      <div className="card">
        <h3>Disponibilité</h3>
        <select className="input" value={availability} onChange={(e) => setAvailability(e.target.value)} style={{ marginBottom: '0.5rem' }}>
          <option value="available">Disponible</option>
          <option value="urgency_only">Urgences uniquement</option>
          <option value="focus">Mode Focus</option>
        </select>
        {availability === 'focus' && (
          <div style={{ marginBottom: '0.5rem' }}>
            <label style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>
              Date de fin (max {maxFocusDays} jours) :
            </label>
            <input type="date" className="input" value={focusUntil} onChange={(e) => setFocusUntil(e.target.value)} />
          </div>
        )}
        <button className="btn btn-primary" onClick={handleAvailability}>Mettre à jour</button>

        {shield && (
          <div style={{ marginTop: '1rem' }}>
            <p>Sollicitations (7j): <strong>{shield.sollicitations_last_7_days}</strong> / quota {shield.weekly_quota}</p>
            <p>Multiplicateur de lissage: <strong>x{shield.smoothing_multiplier}</strong></p>
            {shield.badges.map((b) => <span key={b} className="badge badge-warning" style={{ marginRight: '0.25rem' }}>{b}</span>)}
          </div>
        )}
      </div>

      <div className="card">
        <h3>Mes compétences</h3>
        {skills.map((s) => (
          <div key={s.id} style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', padding: '0.5rem 0', borderBottom: '1px solid var(--border)' }}>
            <span style={{ flex: 1 }}>{s.skill_name}</span>
            <span className={`badge ${s.validation_status === 'validated' ? 'badge-success' : 'badge-info'}`}>{s.validation_status}</span>
            {s.validation_status === 'pending' && (
              <>
                <button className="btn btn-primary" onClick={() => handleValidate(s.skill_id, 'validate')}>Valider</button>
                <button className="btn btn-secondary" onClick={() => handleValidate(s.skill_id, 'mask')}>Masquer</button>
              </>
            )}
          </div>
        ))}
      </div>
    </div>
  )
}
