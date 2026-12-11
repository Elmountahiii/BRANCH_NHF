import { useState } from 'react'
import type { ReviewAction } from '@/api'
import { ReasonField } from '@/components/review/ReasonField'
import { validReason } from '@/components/review/validate'
import { Button } from '@/components/ui/button'

interface Props {
  reviewer: string
  busy: boolean
  onSubmit: (action: ReviewAction) => void
}

export function DocumentsForm({ reviewer, busy, onSubmit }: Props) {
  const [reason, setReason] = useState('')
  return (
    <form
      className="space-y-3"
      onSubmit={(e) => {
        e.preventDefault()
        if (validReason(reason)) onSubmit({ action: 'request_documents', reviewer, reason: reason.trim(), final_decision: null })
      }}
    >
      <ReasonField value={reason} onChange={setReason} />
      <p className="text-xs text-muted-foreground">Ce texte sera visible dans le dossier de l'assuré et repris dans le courriel de demande.</p>
      <Button type="submit" className="w-full" disabled={!validReason(reason) || busy}>Envoyer la demande</Button>
    </form>
  )
}
