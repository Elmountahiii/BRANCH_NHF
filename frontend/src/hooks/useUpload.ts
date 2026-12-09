import { useMutation, useQueryClient } from '@tanstack/react-query'
import { api, type Claim } from '@/api'

export function useUpload() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: ({ claim, files }: { claim: Claim; files: File[] }) => api.createClaim(claim, files),
    onSuccess: () => client.invalidateQueries(),
  })
}
