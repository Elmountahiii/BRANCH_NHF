import { useState } from 'react'
import type { ReviewAction } from '@/api'
import { DocumentsForm } from '@/components/review/DocumentsForm'
import { OverrideForm } from '@/components/review/OverrideForm'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Dialog, DialogContent, DialogDescription, DialogTitle } from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { useReview } from '@/hooks/useReview'
import { useSession } from '@/lib/session'

type Form = 'override' | 'request_documents'

export function ReviewPanel({ claimId, closed, canConfirm }: { claimId: string; closed: boolean; canConfirm: boolean }) {
  const [typed, setReviewer] = useState('')
  const user = useSession().data?.user
  const reviewer = user?.name ?? typed // the API records the signed-in name
  const [form, setForm] = useState<Form | null>(null)
  const review = useReview(claimId)
  const name = reviewer.trim()
  const disabled = closed || !name || review.isPending
  const submit = (action: ReviewAction) => review.mutate(action, { onSuccess: () => setForm(null) })

  if (user?.role === 'agent') {
    return (
      <Card size="sm">
        <CardHeader><CardTitle>Revue</CardTitle></CardHeader>
        <CardContent><p className="text-sm text-muted-foreground">Réservé aux réviseurs.</p></CardContent>
      </Card>
    )
  }

  return (
    <Card size="sm">
      <CardHeader><CardTitle>Revue</CardTitle></CardHeader>
      <CardContent className="space-y-2">
        {closed ? (
          <p className="text-sm text-muted-foreground">Dossier clos : aucune action possible.</p>
        ) : (
          <Input aria-label="Votre nom" placeholder="Votre nom (obligatoire)" value={reviewer} disabled={!!user} onChange={(e) => setReviewer(e.target.value)} />
        )}
        <Button className="w-full" disabled={disabled || !canConfirm} onClick={() => submit({ action: 'confirm', reviewer: name })}>
          Confirmer la décision
        </Button>
        {!closed && !canConfirm && (
          <p className="text-sm text-muted-foreground">Choisissez une décision finale pour clôturer le dossier.</p>
        )}
        <Button variant="outline" className="w-full" disabled={disabled} onClick={() => setForm('override')}>Corriger…</Button>
        <Button variant="outline" className="w-full" disabled={disabled} onClick={() => setForm('request_documents')}>Demander des pièces…</Button>
      </CardContent>
      {/* the forms unmount on close, so each opening starts empty */}
      <Dialog open={form !== null} onOpenChange={(open) => !open && setForm(null)}>
        <DialogContent>
          <DialogTitle>{form === 'override' ? 'Corriger la décision' : 'Demander des pièces'}</DialogTitle>
          <DialogDescription>
            {form === 'override'
              ? 'Enregistrez la décision finale et le motif de la correction.'
              : 'Précisez les pièces attendues. Le dossier reste ouvert.'}
          </DialogDescription>
          {form === 'override' && <OverrideForm reviewer={name} busy={review.isPending} onSubmit={submit} />}
          {form === 'request_documents' && <DocumentsForm reviewer={name} busy={review.isPending} onSubmit={submit} />}
        </DialogContent>
      </Dialog>
    </Card>
  )
}
