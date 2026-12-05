import { useAuth } from '@/app/providers'
import { Alert, Button, Card } from '@/shared/components/ui'
import { useMaintenance, usePurgeGdpr, useRuntimeConfig } from '../hooks/useAdmin'

export function AdminPage() {
  const { user } = useAuth()
  const { data: rcfg, isLoading } = useRuntimeConfig()
  const purge = usePurgeGdpr()
  const maint = useMaintenance()

  if (!user?.is_admin) return <Alert variant="error">Accès réservé à l'administrateur.</Alert>
  if (isLoading) return <p>Chargement...</p>

  return (
    <div>
      <h2>Administration</h2>
      <Card title="Configuration runtime active">
        <p style={{ fontSize: '0.85rem' }}>
          Hash : <code>{rcfg?.content_hash}</code>
        </p>
        <pre
          style={{
            fontSize: '0.75rem',
            overflow: 'auto',
            maxHeight: '300px',
            background: 'var(--color-bg)',
            padding: '0.75rem',
            borderRadius: 'var(--radius)',
          }}
        >
          {JSON.stringify(rcfg?.config, null, 2)}
        </pre>
      </Card>
      <Card title="Conformité RGPD / CSE" className="mt-4">
        <div style={{ display: 'flex', gap: '0.5rem' }}>
          <Button onClick={() => purge.mutate()} disabled={purge.isPending}>
            Purge RGPD (30j)
          </Button>
          <Button onClick={() => maint.mutate()} disabled={maint.isPending}>
            Maintenance
          </Button>
        </div>
        {purge.data && <p>Sollicitations anonymisées : {purge.data.purged ?? 0}</p>}
        {maint.data && (
          <p>
            Questions expirées : {maint.data.questions_expired ?? 0} · Focus expirés :{' '}
            {maint.data.focus_expired ?? 0}
          </p>
        )}
      </Card>
    </div>
  )
}
