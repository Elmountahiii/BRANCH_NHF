import { useMutation, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import { api, type DocumentRequest } from '@/api'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { invalidateClaim } from '@/hooks/invalidateClaim'
import { toastError } from '@/hooks/toastError'

const DELIVERY = {
  pending: 'Courriel en attente',
  sent: 'Courriel envoyé',
  failed: 'Échec de l’envoi du courriel',
  unavailable: 'Courriel indisponible',
}

export function DocumentRequestPanel({ claimId, request, client, reviewer }: {
  claimId: string
  request: DocumentRequest
  client: boolean
  reviewer: boolean
}) {
  const cache = useQueryClient()
  const action = useMutation({
    mutationFn: async (files: File[] | undefined) => {
      if (files) await api.submitDocuments(claimId, request.id, files)
      else await api.retryDocumentNotice(claimId, request.id)
    },
    onSuccess: (_result, files) => {
      toast.success(files ? 'Pièces reçues. Le dossier a été retraité.' : 'Nouvelle tentative d’envoi enregistrée.')
    },
    onError: toastError,
    onSettled: () => invalidateClaim(cache, claimId),
  })

  return (
    <Card size="sm">
      <CardHeader><CardTitle>Pièces demandées</CardTitle></CardHeader>
      <CardContent className="space-y-3 text-sm">
        <p className="whitespace-pre-wrap break-words">{request.reason}</p>
        {client ? (
          <form className="space-y-2" onSubmit={(event) => {
            event.preventDefault()
            const files = new FormData(event.currentTarget).getAll('files').filter((file): file is File => file instanceof File)
            action.mutate(files)
          }}>
            <label className="block space-y-1">
              <span>Ajouter les pièces au dossier</span>
              <Input type="file" name="files" accept=".pdf,.txt,.png,.jpg,.jpeg,.svg" multiple required disabled={action.isPending} />
            </label>
            <Button type="submit" disabled={action.isPending}>{action.isPending ? 'Traitement en cours…' : 'Déposer les pièces'}</Button>
          </form>
        ) : (
          <>
            {request.delivery && <p role="status" className="text-muted-foreground">{DELIVERY[request.delivery]}</p>}
            {reviewer && request.can_retry && (
              <Button type="button" variant="outline" disabled={action.isPending} onClick={() => action.mutate(undefined)}>
                Réessayer l’envoi du courriel
              </Button>
            )}
          </>
        )}
      </CardContent>
    </Card>
  )
}
