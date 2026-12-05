import { useState, useEffect } from 'react'
import { apiClient } from '../../shared/apiClient'
import { useConfig } from '../../app/ConfigContext'

interface Project {
  id: string
  title: string
  status: string
}

interface HandoverReport {
  projects_as_referent: string[]
  recurring_questions: string[]
  suggested_successors: { user_id: string; display_name: string; match_score: number }[]
}

export default function ManagerWorkspace() {
  const { config } = useConfig()
  const [validationQueue, setValidationQueue] = useState<Project[]>([])
  const [handoverUserId, setHandoverUserId] = useState('')
  const [handoverReport, setHandoverReport] = useState<HandoverReport | null>(null)
  const [jobTitle, setJobTitle] = useState('')
  const [jobDescription, setJobDescription] = useState('')

  const managerValidationActive = config?.governance.idea_publication_mode === 'manager_validation'

  useEffect(() => {
    if (managerValidationActive) {
      apiClient.get('/api/v1/manager/validation-queue').then((res) => setValidationQueue(res.data)).catch(console.error)
    }
  }, [managerValidationActive])

  const handleCreateJobProfile = async () => {
    await apiClient.post('/api/v1/manager/job-profiles', { title: jobTitle, description: jobDescription })
    setJobTitle('')
    setJobDescription('')
  }

  const handleHandover = async () => {
    const res = await apiClient.get(`/api/v1/manager/handover/${handoverUserId}`)
    setHandoverReport(res.data)
  }

  return (
    <div>
      <h2>Espace Manager</h2>

      <div className="card">
        <h3>Fiches de poste</h3>
        <input className="input" placeholder="Titre du poste" value={jobTitle} onChange={(e) => setJobTitle(e.target.value)} style={{ marginBottom: '0.5rem' }} />
        <textarea className="input" placeholder="Description du poste" value={jobDescription} onChange={(e) => setJobDescription(e.target.value)} rows={2} style={{ marginBottom: '0.75rem' }} />
        <button className="btn btn-primary" onClick={handleCreateJobProfile}>Créer la fiche</button>
      </div>

      {managerValidationActive && (
        <div className="card">
          <h3>File de validation des idées</h3>
          {validationQueue.length === 0 ? (
            <p style={{ color: 'var(--text-muted)' }}>Aucune idée en attente de validation.</p>
          ) : (
            validationQueue.map((p) => (
              <div key={p.id} className="card" style={{ padding: '0.75rem' }}>
                <strong>{p.title}</strong> — <span className="badge badge-info">{p.status}</span>
              </div>
            ))
          )}
        </div>
      )}

      <div className="card">
        <h3>Kit de passation</h3>
        <input className="input" placeholder="ID utilisateur partant" value={handoverUserId} onChange={(e) => setHandoverUserId(e.target.value)} style={{ marginBottom: '0.75rem' }} />
        <button className="btn btn-primary" onClick={handleHandover}>Générer le rapport</button>
        {handoverReport && (
          <div style={{ marginTop: '1rem' }}>
            <p><strong>Projets:</strong> {handoverReport.projects_as_referent.join(', ') || 'Aucun'}</p>
            <p><strong>Questions récurrentes:</strong> {handoverReport.recurring_questions.join(', ') || 'Aucune'}</p>
            <p><strong>Successeurs suggérés:</strong></p>
            {handoverReport.suggested_successors.map((s) => (
              <span key={s.user_id} className="badge badge-success" style={{ margin: '0.25rem' }}>
                {s.display_name} ({(s.match_score * 100).toFixed(0)}%)
              </span>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
