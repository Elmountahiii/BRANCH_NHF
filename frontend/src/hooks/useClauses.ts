import { useQuery } from '@tanstack/react-query'
import { api } from '@/api'

export function useClauses() {
  return useQuery({ queryKey: ['clauses'], queryFn: () => api.listClauses(), staleTime: Infinity })
}
