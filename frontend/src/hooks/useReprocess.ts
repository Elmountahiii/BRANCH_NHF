import { useMutation, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import { api, type ReprocessOptions } from '@/api'
import { invalidateClaim } from '@/hooks/invalidateClaim'
import { toastError } from '@/hooks/toastError'

export function useReprocess(id: string) {
  const client = useQueryClient()
  return useMutation({
    mutationFn: (options: ReprocessOptions) => api.reprocessClaim(id, options),
    onSuccess: () => toast.success('Dossier retraité'),
    onError: toastError,
    onSettled: () => invalidateClaim(client, id),
  })
}
