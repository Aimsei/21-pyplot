import { useState } from 'react'
import { Badge, Button, Card } from '@/shared/components/ui'
import { useCreateQuestion, useQuestions } from '../hooks/useQuestions'

export function QuestionsPage() {
  const { data: questions, isLoading } = useQuestions()
  const create = useCreateQuestion()
  const [text, setText] = useState('')

  const submit = () => {
    if (text.trim().length < 5) return
    create.mutate({ text: text.trim(), temporary: true }, { onSuccess: () => setText('') })
  }

  return (
    <div>
      <h2>Questions</h2>
      <Card>
        <textarea
          className="input"
          rows={2}
          placeholder="Posez votre question..."
          value={text}
          onChange={(e) => setText(e.target.value)}
        />
        <Button variant="primary" onClick={submit} disabled={create.isPending || text.trim().length < 5}>
          Publier
        </Button>
      </Card>
      {isLoading ? (
        <p>Chargement...</p>
      ) : (
        <div style={{ display: 'grid', gap: '0.75rem', marginTop: '1rem' }}>
          {questions?.map((q) => (
            <Card key={q.id}>
              <p style={{ margin: 0 }}>{q.question_text}</p>
              <div style={{ display: 'flex', gap: '0.5rem', marginTop: '0.5rem' }}>
                <Badge variant={q.is_expired ? 'warning' : 'success'}>
                  {q.is_expired ? 'Expirée' : q.status}
                </Badge>
                <Badge variant="info">Utilité {q.usefulness_score}</Badge>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  )
}
