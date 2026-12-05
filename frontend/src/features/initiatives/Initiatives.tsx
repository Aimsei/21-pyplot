import { useState, useEffect } from 'react'
import { apiClient } from '../../shared/apiClient'
import { useConfig } from '../../app/ConfigContext'

interface Project {
  id: string
  title: string
  description: string
  status: string
  confidentiality: string
  authors: { user_id: string; display_name: string; role: string }[]
}

interface Duplicate {
  project_id: string
  title: string
  similarity_score: number
  qualification: string
}

export default function Initiatives() {
  const { config } = useConfig()
  const [title, setTitle] = useState('')
  const [description, setDescription] = useState('')
  const [confidentiality, setConfidentiality] = useState('public')
  const [projects, setProjects] = useState<Project[]>([])
  const [duplicates, setDuplicates] = useState<Duplicate[]>([])

  useEffect(() => {
    apiClient.get('/api/v1/projects').then((res) => setProjects(res.data)).catch(console.error)
  }, [])

  useEffect(() => {
    if (title.length < 3 && description.length < 3) {
      setDuplicates([])
      return
    }
    const timer = setTimeout(() => {
      apiClient.post('/api/v1/projects/duplicates', { text: title + ' ' + description })
        .then((res) => setDuplicates(res.data))
        .catch(console.error)
    }, 500)
    return () => clearTimeout(timer)
  }, [title, description])

  const handleSubmit = async () => {
    try {
      await apiClient.post('/api/v1/projects', { title, description, confidentiality })
      setTitle('')
      setDescription('')
      const res = await apiClient.get('/api/v1/projects')
      setProjects(res.data)
    } catch (err) {
      console.error(err)
    }
  }

  const levels = config?.governance.confidentiality_levels_enabled || ['public']

  return (
    <div>
      <h2>Projets & Idées</h2>

      <div className="card">
        <h3>Déposer une idée</h3>
        <input className="input" placeholder="Titre du projet / idée" value={title} onChange={(e) => setTitle(e.target.value)} style={{ marginBottom: '0.5rem' }} />
        <textarea className="input" placeholder="Description" value={description} onChange={(e) => setDescription(e.target.value)} rows={3} style={{ marginBottom: '0.5rem' }} />
        <select className="input" value={confidentiality} onChange={(e) => setConfidentiality(e.target.value)} style={{ marginBottom: '0.75rem' }}>
          {levels.map((l) => <option key={l} value={l}>{l}</option>)}
        </select>
        <button className="btn btn-primary" onClick={handleSubmit}>Soumettre</button>

        {duplicates.length > 0 && (
          <div style={{ marginTop: '1rem' }}>
            <h4>Radar anti-doublons</h4>
            {duplicates.map((d) => (
              <div key={d.project_id} className="badge badge-warning" style={{ margin: '0.25rem' }}>
                {d.title} — {d.qualification} ({(d.similarity_score * 100).toFixed(0)}%)
              </div>
            ))}
          </div>
        )}
      </div>

      <h3>Catalogue</h3>
      {projects.map((p) => (
        <div key={p.id} className="card">
          <h4>{p.title}</h4>
          <p style={{ color: 'var(--text-muted)' }}>{p.description}</p>
          <div style={{ display: 'flex', gap: '0.5rem', marginTop: '0.5rem' }}>
            <span className="badge badge-info">{p.status}</span>
            <span className="badge badge-info">{p.confidentiality}</span>
            {p.authors.map((a) => (
              <span key={a.user_id} className="badge badge-success">{a.display_name} ({a.role})</span>
            ))}
          </div>
        </div>
      ))}
    </div>
  )
}
