import { apiRequest } from '@/shared/services/apiClient'
import type { Question, QuestionDetail, Solicitation } from '@/shared/types/api'

export function listQuestions(opts?: {
  mine?: boolean
  targetedToMe?: boolean
  status?: string
  includeExpired?: boolean
}): Promise<Question[]> {
  return apiRequest<Question[]>('/questions', {
    query: {
      mine: opts?.mine ?? false,
      targeted_to_me: opts?.targetedToMe ?? false,
      status: opts?.status ?? null,
      include_expired: opts?.includeExpired ?? true,
    },
  })
}

export function getQuestion(id: string): Promise<QuestionDetail> {
  return apiRequest<QuestionDetail>(`/questions/${id}`)
}

export function voteQuestion(id: string, vote: 'useful' | 'not_useful'): Promise<QuestionDetail> {
  return apiRequest<QuestionDetail>(`/questions/${id}/vote`, {
    method: 'POST',
    body: { vote },
  })
}

export function resolveQuestion(
  id: string,
  payload: { resolution_notes?: string; resolution_links?: string[] },
): Promise<QuestionDetail> {
  return apiRequest<QuestionDetail>(`/questions/${id}/resolve`, { method: 'POST', body: payload })
}

export function rerouteQuestion(id: string, newReferentId: string): Promise<QuestionDetail> {
  return apiRequest<QuestionDetail>(`/questions/${id}/reroute`, {
    method: 'POST',
    body: { new_referent_id: newReferentId },
  })
}

export function listMySolicitations(): Promise<Solicitation[]> {
  return apiRequest<Solicitation[]>('/solicitations/mine')
}

export function createSolicitation(payload: {
  target_user_id: string
  question_text: string
  urgency_level?: string
  urgency_reason?: string
  channel?: string
}): Promise<Solicitation> {
  return apiRequest<Solicitation>('/solicitations', { method: 'POST', body: payload })
}

export function submitSolicitationFeedback(
  id: string,
  payload: { feedback: 'answered' | 'redirected' | 'no_response'; comment?: string },
): Promise<Solicitation> {
  return apiRequest<Solicitation>(`/solicitations/${id}/feedback`, { method: 'POST', body: payload })
}
