import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { createQuestion, listQuestions } from '../services/questionsService'

export function useQuestions(mineOnly = false) {
  return useQuery({
    queryKey: ['questions', mineOnly],
    queryFn: () => listQuestions(mineOnly),
  })
}

export function useCreateQuestion() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ text, temporary }: { text: string; temporary: boolean }) =>
      createQuestion(text, temporary),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['questions'] }),
  })
}
