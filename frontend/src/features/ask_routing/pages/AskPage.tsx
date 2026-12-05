import { useState } from 'react'
import { useAskSearch } from '../hooks/useAskSearch'
import { ExpertCard } from '../components/ExpertCard'
import { Alert, Badge, Button, Card, Spinner } from '@/shared/components/ui'
import type { UrgencyLevel } from '@/shared/types/api'

export function AskPage() {
  const [query, setQuery] = useState('')
  const [urgency, setUrgency] = useState<UrgencyLevel>('normal')
  const search = useAskSearch()

  const handleSearch = () => {
    if (query.trim().length < 3) return
    search.mutate({ query: query.trim(), urgency_level: urgency })
  }

  return (
    <div>
      <h2>J'ai une question</h2>
      <Card>
        <textarea
          className="input"
          rows={3}
          placeholder="Décrivez votre problème ou question en langage naturel..."
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
              e.preventDefault()
              handleSearch()
            }
          }}
        />
        <div style={{ display: 'flex', gap: '0.5rem', marginTop: '0.75rem', alignItems: 'center' }}>
          <select
            className="input"
            style={{ width: 'auto' }}
            value={urgency}
            onChange={(e) => setUrgency(e.target.value as UrgencyLevel)}
          >
            <option value="normal">Normal</option>
            <option value="high">Urgent</option>
            <option value="critical">Critique</option>
          </select>
          <Button variant="primary" onClick={handleSearch} disabled={search.isPending || query.trim().length < 3}>
            {search.isPending ? 'Recherche...' : 'Rechercher un expert'}
          </Button>
        </div>
      </Card>

      {search.isError && <Alert variant="error">{String(search.error)}</Alert>}
      {search.isPending && <Spinner />}

      {search.data && (
        <>
          {search.data.similar_questions.length > 0 && (
            <div style={{ marginTop: '1.5rem' }}>
              <h3>Questions similaires passées</h3>
              {search.data.similar_questions.map((q) => (
                <Card key={q.id}>
                  <p style={{ margin: 0 }}>{q.question_text}</p>
                  <div style={{ display: 'flex', gap: '0.5rem', marginTop: '0.5rem' }}>
                    <Badge variant="info">Similarité {(q.similarity_score * 100).toFixed(0)}%</Badge>
                    <Badge variant="success">Utilité {q.usefulness_score}</Badge>
                    {q.is_expired && <Badge variant="warning">Expirée</Badge>}
                  </div>
                </Card>
              ))}
            </div>
          )}
          {search.data.experts.length > 0 && (
            <div style={{ marginTop: '1.5rem' }}>
              <h3>Experts recommandés ({search.data.experts.length})</h3>
              <div style={{ display: 'grid', gap: '0.75rem' }}>
                {search.data.experts.map((expert) => (
                  <ExpertCard key={expert.user_id} expert={expert} />
                ))}
              </div>
            </div>
          )}
        </>
      )}
    </div>
  )
}
