import { useMutation, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import { api, type ClaimDetail, type ClaimSummary, type ReviewAction } from '@/api'
import { invalidateClaim } from '@/hooks/invalidateClaim'
import { toastError } from '@/hooks/toastError'

const SUCCESS: Record<ReviewAction['action'], string> = {
  confirm: 'Décision confirmée',
  override: 'Décision corrigée',
  request_documents: 'Demande de pièces enregistrée',
}

export function useReview(id: string) {
  const client = useQueryClient()
  return useMutation({
    mutationFn: (action: ReviewAction) => api.reviewClaim(id, action),
    // optimistic: confirm and override close the claim; asking for documents leaves it open
    onMutate: async (review) => {
      if (review.action === 'request_documents') return {}
      await Promise.all([client.cancelQueries({ queryKey: ['claim', id] }), client.cancelQueries({ queryKey: ['claims'] })])
      const detail = client.getQueryData<ClaimDetail>(['claim', id])
      const lists = client.getQueriesData<ClaimSummary[]>({ queryKey: ['claims'] })
      const close = (s: ClaimSummary): ClaimSummary => (s.claim_id === id ? { ...s, status: 'closed', waiting_since: null } : s)
      if (detail) {
        const final = review.action === 'confirm' ? detail.decision.coverage_decision : review.final_decision
        const amount = review.action === 'confirm' ? detail.decision.eligible_amount_eur : review.eligible_amount_eur
        if (final === 'covered' || final === 'not_covered') {
          client.setQueryData<ClaimDetail>(['claim', id], {
            ...detail, summary: close(detail.summary), final_decision: final,
            final_amount_eur: final === 'covered' ? amount ?? null : null,
          })
        }
      }
      client.setQueriesData<ClaimSummary[]>({ queryKey: ['claims'] }, (rows) => rows?.map(close))
      return { detail, lists }
    },
    onError: (error, _action, context) => {
      if (context?.detail) client.setQueryData(['claim', id], context.detail)
      for (const [key, rows] of context?.lists ?? []) client.setQueryData(key, rows)
      toastError(error)
    },
    onSuccess: (_event, { action }) => toast.success(SUCCESS[action]),
    onSettled: () => invalidateClaim(client, id),
  })
}
