import type { ExpertRecommendation } from '@/shared/types/api'
import { Badge, Button, Card } from '@/shared/components/ui'

export function ExpertCard({ expert }: { expert: ExpertRecommendation }) {
  return (
    <Card>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
        <div>
          <h4 style={{ margin: 0 }}>{expert.full_name}</h4>
          <p style={{ margin: '0.25rem 0', color: 'var(--color-text-muted)', fontSize: '0.85rem' }}>
            {expert.job_title ?? expert.role} · {expert.department_name ?? '—'}
          </p>
        </div>
        <Badge variant="info">Score {(expert.score * 100).toFixed(1)}%</Badge>
      </div>
      {expert.shield.labels.map((label) => (
        <Badge key={label} variant="warning">{label}</Badge>
      ))}
      <div style={{ marginTop: '0.5rem' }}>
        {expert.evidence.map((ev, i) => (
          <div key={i} style={{ fontSize: '0.8rem', color: 'var(--color-text-muted)' }}>
            <strong>{ev.label}</strong> — {ev.detail}
          </div>
        ))}
      </div>
      <p style={{ fontSize: '0.75rem', color: 'var(--color-text-muted)' }}>
        {expert.breakdown.formula_summary}
      </p>
      {expert.contact_href && (
        <Button variant="primary" onClick={() => window.open(expert.contact_href!, '_blank')}>
          Contacter
        </Button>
      )}
    </Card>
  )
}
