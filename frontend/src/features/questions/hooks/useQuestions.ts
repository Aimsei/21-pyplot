import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  getQuestion,
  listMySolicitations,
  listQuestions,
  resolveQuestion,
  rerouteQuestion,
  voteQuestion,
} from '../services/questionsService'

export function useQuestions(opts?: { mine?: boolean; targetedToMe?: boolean; status?: string }) {
  return useQuery({
    queryKey: ['questions', opts],
    queryFn: () => listQuestions(opts),
  })
}

export function useQuestion(id: string | null) {
  return useQuery({
    queryKey: ['question', id],
    queryFn: () => getQuestion(id as string),
    enabled: id !== null,
  })
}

export function useMySolicitations() {
  return useQuery({ queryKey: ['mySolicitations'], queryFn: listMySolicitations })
}

export function useVoteQuestion() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, vote }: { id: string; vote: 'useful' | 'not_useful' }) => voteQuestion(id, vote),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['questions'] }),
  })
}

export function useResolveQuestion() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, notes }: { id: string; notes?: string }) =>
      resolveQuestion(id, { resolution_notes: notes }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['questions'] }),
  })
}

export function useRerouteQuestion() {
  const qc = useQueryClient()
  return useMutation({
    mutationFn: ({ id, newReferentId }: { id: string; newReferentId: string }) =>
      rerouteQuestion(id, newReferentId),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['questions'] }),
  })
}
