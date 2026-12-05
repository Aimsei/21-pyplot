import { useState } from 'react'
import { Badge, Button, Card } from '@/shared/components/ui'
import { useQuestions, useResolveQuestion, useVoteQuestion } from '../hooks/useQuestions'

const STATUS_VARIANT: Record<string, 'info' | 'success' | 'warning' | 'danger'> = {
  open: 'info',
  resolved: 'success',
  unresolved: 'warning',
  unknown: 'danger',
}

export function QuestionsPage() {
  const [mineOnly, setMineOnly] = useState(false)
  const { data: questions, isLoading } = useQuestions({ mine: mineOnly, targetedToMe: !mineOnly })
  const vote = useVoteQuestion()
  const resolve = useResolveQuestion()
  const [notes] = useState('')

  return (
    <div>
      <h2>Questions</h2>
      <Card>
        <label style={{ display: 'flex', gap: '0.5rem', alignItems: 'center' }}>
          <input type="checkbox" checked={mineOnly} onChange={(e) => setMineOnly(e.target.checked)} />
          Mes questions uniquement
        </label>
        <p style={{ fontSize: '0.85rem', color: 'var(--color-text-muted)', marginTop: '0.5rem' }}>
          Posez une question depuis l'onglet « Rechercher » en sollicitant un expert.
        </p>
      </Card>
      {isLoading ? (
        <p>Chargement...</p>
      ) : (
        <div style={{ display: 'grid', gap: '0.5rem', marginTop: '1rem' }}>
          {questions?.map((q) => (
            <Card key={q.id}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                <div>
                  <strong>{q.question_text}</strong>{' '}
                  <Badge variant={STATUS_VARIANT[q.status] ?? 'info'}>{q.status}</Badge>{' '}
                  {q.is_temporary && <Badge variant="warning">temporaire</Badge>}
                  <div style={{ fontSize: '0.8rem', color: 'var(--color-text-muted)' }}>
                    Score d'utilité : {q.usefulness_score} · {q.reroute_count} rerouting(s)
                  </div>
                </div>
                {q.status === 'open' && (
                  <div style={{ display: 'flex', gap: '0.25rem' }}>
                    <Button onClick={() => vote.mutate({ id: q.id, vote: 'useful' })}>Utile</Button>
                    <Button onClick={() => vote.mutate({ id: q.id, vote: 'not_useful' })}>Pas utile</Button>
                    <Button
                      variant="primary"
                      onClick={() => resolve.mutate({ id: q.id, notes: notes || undefined })}
                    >
                      Résoudre
                    </Button>
                  </div>
                )}
              </div>
            </Card>
          ))}
          {questions?.length === 0 && <p>Aucune question.</p>}
        </div>
      )}
    </div>
  )
}
