import { useMemo, useState } from 'react'
import { Badge, Button, Card } from '@/shared/components/ui'
import { useAddSkill, useMySkills, useSkillCatalogue, useUpdateSkill } from '../hooks/useSkills'

export function SkillsPage() {
  const { data: catalogue, isLoading: loadingCatalogue } = useSkillCatalogue()
  const { data: mySkills, isLoading } = useMySkills()
  const add = useAddSkill()
  const update = useUpdateSkill()
  const [filter, setFilter] = useState('')

  const filtered = useMemo(() => {
    if (!catalogue) return []
    const f = filter.trim().toLowerCase()
    if (!f) return catalogue
    return catalogue.filter(
      (s) =>
        s.name.toLowerCase().includes(f) ||
        s.slug.toLowerCase().includes(f) ||
        s.category.toLowerCase().includes(f),
    )
  }, [catalogue, filter])

  const mySkillIds = new Set(mySkills?.map((us) => us.skill_id) ?? [])

  return (
    <div>
      <h2>Compétences</h2>
      <Card>
        <input
          className="input"
          placeholder="Rechercher une compétence dans le catalogue..."
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
        />
      </Card>
      {loadingCatalogue || isLoading ? (
        <p>Chargement...</p>
      ) : (
        <div style={{ display: 'grid', gap: '0.5rem', marginTop: '1rem' }}>
          {filtered.map((s) => {
            const mine = mySkills?.find((us) => us.skill_id === s.id)
            return (
              <Card key={s.id}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <div>
                    <strong>{s.name}</strong> <Badge variant="info">{s.category}</Badge>{' '}
                    {mine && (
                      <>
                        <Badge variant={mine.is_validated_by_user ? 'success' : 'warning'}>
                          {mine.is_validated_by_user ? 'Validée' : 'En attente'}
                        </Badge>{' '}
                        {mine.is_hidden_by_user && <Badge variant="danger">Masquée</Badge>}{' '}
                        <span style={{ fontSize: '0.8rem', color: 'var(--color-text-muted)' }}>
                          Niveau {mine.proficiency_level}/5
                        </span>
                      </>
                    )}
                  </div>
                  {!mine && (
                    <Button
                      variant="primary"
                      onClick={() => add.mutate({ skillId: s.id, level: 3 })}
                      disabled={add.isPending}
                    >
                      Ajouter
                    </Button>
                  )}
                  {mine && !mine.is_validated_by_user && (
                    <div style={{ display: 'flex', gap: '0.25rem' }}>
                      <Button onClick={() => update.mutate({ userSkillId: mine.id, payload: { is_validated_by_user: true } })}>
                        Valider
                      </Button>
                      <Button onClick={() => update.mutate({ userSkillId: mine.id, payload: { is_hidden_by_user: true } })}>
                        Masquer
                      </Button>
                    </div>
                  )}
                  {mine && mine.is_validated_by_user && !mine.is_hidden_by_user && (
                    <Button onClick={() => update.mutate({ userSkillId: mine.id, payload: { is_hidden_by_user: true } })}>
                      Masquer
                    </Button>
                  )}
                  {mine && mine.is_hidden_by_user && (
                    <Button onClick={() => update.mutate({ userSkillId: mine.id, payload: { is_hidden_by_user: false } })}>
                      Afficher
                    </Button>
                  )}
                </div>
              </Card>
            )
          })}
          {filtered.length === 0 && <p>Aucune compétence trouvée.</p>}
          {mySkillIds.size > 0 && <p style={{ fontSize: '0.8rem' }}>{mySkillIds.size} compétence(s) dans mon profil.</p>}
        </div>
      )}
    </div>
  )
}
