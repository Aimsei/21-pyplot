import { Badge, Card } from '@/shared/components/ui'
import { useInitiatives } from '../hooks/useInitiatives'

const VISIBILITY_VARIANT: Record<string, 'success' | 'warning' | 'danger'> = {
  public: 'success',
  summary_only: 'warning',
  restricted: 'danger',
}

export function InitiativesPage() {
  const { data: initiatives, isLoading, error } = useInitiatives()

  if (isLoading) return <p>Chargement...</p>
  if (error) return <p style={{ color: 'var(--color-danger)' }}>{String(error)}</p>

  return (
    <div>
      <h2>Initiatives</h2>
      <div style={{ display: 'grid', gap: '0.75rem' }}>
        {initiatives?.map((init) => (
          <Card key={init.id}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
              <div>
                <h4 style={{ margin: 0 }}>{init.title}</h4>
                <p style={{ margin: '0.25rem 0', color: 'var(--color-text-muted)', fontSize: '0.85rem' }}>
                  {init.department_name ?? '—'} · par {init.created_by_name ?? '—'}
                </p>
              </div>
              <div style={{ display: 'flex', gap: '0.25rem' }}>
                <Badge variant={VISIBILITY_VARIANT[init.visibility] ?? 'info'}>{init.visibility}</Badge>
                <Badge variant="info">{init.status_label}</Badge>
              </div>
            </div>
            <p style={{ fontSize: '0.875rem' }}>{init.public_summary}</p>
            {init.is_summary_redacted && (
              <p style={{ fontSize: '0.8rem', color: 'var(--color-warning)' }}>
                Description complète réservée aux habilités.
              </p>
            )}
          </Card>
        ))}
        {initiatives?.length === 0 && <p>Aucune initiative visible.</p>}
      </div>
    </div>
  )
}
