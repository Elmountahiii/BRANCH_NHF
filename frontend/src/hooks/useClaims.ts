import { useMutation, useQuery, useQueryClient, type UseQueryOptions } from '@tanstack/react-query'
import { api, type ClaimFilters, type ClaimSummary } from '@/api'

type Options = Pick<UseQueryOptions<ClaimSummary[]>, 'placeholderData'>

export function useClaims(filters: ClaimFilters = {}, options?: Options) {
  return useQuery({ queryKey: ['claims', filters], queryFn: () => api.listClaims(filters), ...options })
}

export function useSeed() {
  const client = useQueryClient()
  return useMutation({ mutationFn: () => api.seedClaims(), onSuccess: () => client.invalidateQueries() })
}
