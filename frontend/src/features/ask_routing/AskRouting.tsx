import { useState } from 'react'
import { apiClient } from '../../shared/apiClient'

interface SimilarQuestion {
  question_id: string
  content: string
  similarity_score: number
  utility_score: number
  is_expired: boolean
}

interface ExpertRecommendation {
  user_id: string
  display_name: string
  total_score: number
  proofs: { type: string; label: string; detail: string }[]
  shield_badges: string[]
  contact_template: string
}

export default function AskRouting() {
  const [query, setQuery] = useState('')
  const [questions, setQuestions] = useState<SimilarQuestion[]>([])
  const [experts, setExperts] = useState<ExpertRecommendation[]>([])
  const [loading, setLoading] = useState(false)

  const handleSearch = async () => {
    if (query.length < 3) return
    setLoading(true)
    try {
      const res = await apiClient.post('/api/v1/search/experts', { query, limit: 10 })
      setQuestions(res.data.similar_questions || [])
      setExperts(res.data.expert_recommendations || [])
    } catch (err) {
      console.error('Erreur recherche:', err)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div>
      <h2>J'ai une question</h2>
      <div className="card">
        <input
          className="input"
          placeholder="Décrivez votre problème ou question en langage naturel..."
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
        />
        <button className="btn btn-primary" onClick={handleSearch} disabled={loading} style={{ marginTop: '0.75rem' }}>
          {loading ? 'Recherche...' : 'Rechercher un expert'}
        </button>
      </div>

      {questions.length > 0 && (
        <div>
          <h3>Questions similaires passées</h3>
          {questions.map((q) => (
            <div key={q.question_id} className="card">
              <p>{q.content}</p>
              <div style={{ display: 'flex', gap: '0.5rem', marginTop: '0.5rem' }}>
                <span className="badge badge-info">Similarité: {(q.similarity_score * 100).toFixed(0)}%</span>
                <span className="badge badge-success">Utilité: {q.utility_score}</span>
                {q.is_expired && <span className="badge badge-warning">Expirée</span>}
              </div>
            </div>
          ))}
        </div>
      )}

      {experts.length > 0 && (
        <div>
          <h3>Experts recommandés</h3>
          {experts.map((expert) => (
            <div key={expert.user_id} className="card">
              <h4>{expert.display_name}</h4>
              <p style={{ color: 'var(--text-muted)', fontSize: '0.85rem' }}>
                Score: {(expert.total_score * 100).toFixed(1)}%
              </p>
              {expert.shield_badges.map((b) => (
                <span key={b} className="badge badge-warning" style={{ marginRight: '0.25rem' }}>{b}</span>
              ))}
              <div style={{ marginTop: '0.5rem' }}>
                {expert.proofs.map((p, i) => (
                  <div key={i} style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
                    <strong>{p.label}:</strong> {p.detail}
                  </div>
                ))}
              </div>
              <button className="btn btn-primary" style={{ marginTop: '0.75rem' }}>
                Contacter
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
