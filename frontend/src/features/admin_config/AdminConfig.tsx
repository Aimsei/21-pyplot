import { useState, useEffect } from 'react'
import { apiClient } from '../../shared/apiClient'
import { useConfig } from '../../app/ConfigContext'

export default function AdminConfig() {
  const { config, loading, error } = useConfig()
  const [health, setHealth] = useState<string>('')

  useEffect(() => {
    apiClient.get('/api/v1/health').then((res) => setHealth(res.data.status)).catch(console.error)
  }, [])

  if (loading) return <p>Chargement de la configuration...</p>
  if (error) return <p style={{ color: 'var(--danger)' }}>Erreur: {error}</p>
  if (!config) return <p>Aucune configuration disponible.</p>

  return (
    <div>
      <h2>Diagnostic système</h2>

      <div className="card">
        <h3>État du système</h3>
        <p>API: <span className={`badge ${health === 'ok' ? 'badge-success' : 'badge-danger'}`}>{health || 'inconnu'}</span></p>
      </div>

      <div className="card">
        <h3>Configuration runtime active</h3>
        <p><strong>Mode publication idées:</strong> {config.governance.idea_publication_mode}</p>
        <p><strong>Niveaux confidentialité:</strong> {config.governance.confidentiality_levels_enabled.join(', ')}</p>
        <p><strong>Quota hebdo par défaut:</strong> {config.shield.default_weekly_quota}</p>
        <p><strong>Durée max Focus (défaut):</strong> {config.shield.focus_max_duration_days_by_role.default} jours</p>
        <p><strong>TTL questions temporaires:</strong> {config.compliance.temporary_question_default_ttl_days} jours</p>
        <p><strong>Outil messagerie:</strong> {config.messaging_default_tool}</p>
      </div>

      <div className="card">
        <h3>Connecteurs</h3>
        <p style={{ color: 'var(--text-muted)' }}>
          Les connecteurs actifs sont définis dans la configuration build et runtime.
          Aucun appel Internet n'est effectué à l'exécution (air-gapped).
        </p>
      </div>
    </div>
  )
}
