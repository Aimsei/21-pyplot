import { useState } from 'react'
import { Badge, Button, Card } from '@/shared/components/ui'
import { useClaimSkill, useMySkills, useSkillAction } from '../hooks/useSkills'

const STATUS_VARIANT: Record<string, 'warning' | 'success' | 'danger'> = {
  pending: 'warning',
  validated: 'success',
  masked: 'danger',
}

export function SkillsPage() {
  const { data: skills, isLoading } = useMySkills()
  const claim = useClaimSkill()
  const action = useSkillAction()
  const [name, setName] = useState('')

  const submit = () => {
    if (name.trim().length < 2) return
    claim.mutate({ name: name.trim(), level: 3 }, { onSuccess: () => setName('') })
  }

  return (
    <div>
      <h2>Mes compétences</h2>
      <Card>
        <div style={{ display: 'flex', gap: '0.5rem' }}>
          <input
            className="input"
            placeholder="Nouvelle compétence..."
            value={name}
            onChange={(e) => setName(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && submit()}
          />
          <Button variant="primary" onClick={submit} disabled={claim.isPending}>
            Ajouter
          </Button>
        </div>
      </Card>
      {isLoading ? (
        <p>Chargement...</p>
      ) : (
        <div style={{ display: 'grid', gap: '0.5rem', marginTop: '1rem' }}>
          {skills?.map((us) => (
            <Card key={us.skill.id}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <div>
                  <strong>{us.skill.name}</strong>{' '}
                  <Badge variant={STATUS_VARIANT[us.validation_status] ?? 'info'}>{us.validation_status}</Badge>{' '}
                  <span style={{ fontSize: '0.8rem', color: 'var(--color-text-muted)' }}>
                    Niveau {us.proficiency_level}/5
                  </span>
                </div>
                {us.validation_status === 'pending' && (
                  <div style={{ display: 'flex', gap: '0.25rem' }}>
                    <Button onClick={() => action.mutate({ skillId: us.skill.id, action: 'validate' })}>
                      Valider
                    </Button>
                    <Button onClick={() => action.mutate({ skillId: us.skill.id, action: 'mask' })}>Masquer</Button>
                  </div>
                )}
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  )
}
