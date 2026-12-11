import { useQuery } from '@tanstack/react-query'
import { api } from '@/api'

export function useClaim(id: string) {
  return useQuery({
    queryKey: ['claim', id], queryFn: () => api.getClaim(id), enabled: !!id,
    refetchInterval: ({ state }) => state.data?.document_request?.delivery === 'pending'
      && !state.data.document_request.can_retry ? 2000 : false,
  })
}

export function useAudit(id: string) {
  return useQuery({ queryKey: ['audit', id], queryFn: () => api.getAudit(id), enabled: !!id })
}
