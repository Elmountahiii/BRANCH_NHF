import { useQuery } from '@tanstack/react-query'
import { api } from '@/api'

export function useClaim(id: string) {
  return useQuery({ queryKey: ['claim', id], queryFn: () => api.getClaim(id), enabled: !!id })
}

export function useAudit(id: string) {
  return useQuery({ queryKey: ['audit', id], queryFn: () => api.getAudit(id), enabled: !!id })
}
