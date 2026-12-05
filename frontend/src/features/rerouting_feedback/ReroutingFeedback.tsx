import { useState } from 'react'
import { apiClient } from '../../shared/apiClient'

type ResolutionStatus = 'resolved' | 'unresolved' | 'unknown'

export default function ReroutingFeedback() {
  const [questionId, setQuestionId] = useState('')
  const [fromUserId, setFromUserId] = useState('')
  const [toUserId, setToUserId] = useState('')
  const [resolutionStatus, setResolutionStatus] = useState<ResolutionStatus>('resolved')
  const [freeText, setFreeText] = useState('')

  const handleReroute = async () => {
    try {
      await apiClient.post('/api/v1/questions/reroute', {
        question_id: questionId,
        from_user_id: fromUserId,
        to_user_id: toUserId,
      })
      alert('Redirection enregistrée')
    } catch (err) {
      console.error(err)
    }
  }

  const handleResolve = async () => {
    try {
      await apiClient.post(`/api/v1/questions/${questionId}/resolution`, {
        status: resolutionStatus,
        free_text: freeText,
        links: [],
        attachments: [],
      })
      alert('Compte-rendu enregistré')
    } catch (err) {
      console.error(err)
    }
  }

  return (
    <div>
      <h2>Rerouting & Résolution</h2>

      <div className="card">
        <h3>Ce n'est pas le bon référent ?</h3>
        <input className="input" placeholder="ID Question" value={questionId} onChange={(e) => setQuestionId(e.target.value)} style={{ marginBottom: '0.5rem' }} />
        <input className="input" placeholder="ID référent actuel (from)" value={fromUserId} onChange={(e) => setFromUserId(e.target.value)} style={{ marginBottom: '0.5rem' }} />
        <input className="input" placeholder="ID nouveau référent (to)" value={toUserId} onChange={(e) => setToUserId(e.target.value)} style={{ marginBottom: '0.75rem' }} />
        <button className="btn btn-secondary" onClick={handleReroute}>Rediriger vers ce collègue</button>
      </div>

      <div className="card">
        <h3>Compte-rendu de résolution</h3>
        <select className="input" value={resolutionStatus} onChange={(e) => setResolutionStatus(e.target.value as ResolutionStatus)} style={{ marginBottom: '0.5rem' }}>
          <option value="resolved">Résolu</option>
          <option value="unresolved">Non résolu</option>
          <option value="unknown">Ne sait pas</option>
        </select>
        <textarea
          className="input"
          placeholder="Compte-rendu libre (texte, liens, pièces jointes) — réservé au demandeur"
          value={freeText}
          onChange={(e) => setFreeText(e.target.value)}
          rows={4}
          style={{ marginBottom: '0.75rem' }}
        />
        <button className="btn btn-primary" onClick={handleResolve}>Enregistrer le compte-rendu</button>
      </div>
    </div>
  )
}
