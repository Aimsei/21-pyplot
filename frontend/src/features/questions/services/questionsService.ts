import { apiRequest } from '@/shared/services/apiClient'
import type { QuestionOut } from '@/shared/types/api'

export function listQuestions(mineOnly = false): Promise<QuestionOut[]> {
  return apiRequest<QuestionOut[]>('/questions', { query: { mine_only: mineOnly } })
}

export function createQuestion(question_text: string, is_temporary = true): Promise<QuestionOut> {
  return apiRequest<QuestionOut>('/questions', {
    method: 'POST',
    body: { question_text, is_temporary },
  })
}
