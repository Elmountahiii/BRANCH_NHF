import { useState } from 'react'
import type { ReviewAction } from '@/api'
import { ReasonField } from '@/components/review/ReasonField'
import { parseAmount, validReason } from '@/components/review/validate'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'

interface Props {
  reviewer: string
  busy: boolean
  onSubmit: (action: ReviewAction) => void
}

export function OverrideForm({ reviewer, busy, onSubmit }: Props) {
  const [decision, setDecision] = useState('')
  const [amountText, setAmount] = useState('')
  const [reason, setReason] = useState('')
  const covered = decision === 'covered'
  const amount = covered ? parseAmount(amountText) : null
  const valid = (covered || decision === 'not_covered') && amount !== undefined && validReason(reason)

  return (
    <form
      className="space-y-3"
      onSubmit={(e) => {
        e.preventDefault()
        if (!valid) return
        onSubmit({
          action: 'override', reviewer, reason: reason.trim(),
          final_decision: covered ? 'covered' : 'not_covered', eligible_amount_eur: amount,
        })
      }}
    >
      <Select value={decision} onValueChange={setDecision}>
        <SelectTrigger aria-label="Décision finale" className="w-full"><SelectValue placeholder="Décision finale" /></SelectTrigger>
        <SelectContent>
          <SelectItem value="covered">Couvert</SelectItem>
          <SelectItem value="not_covered">Non couvert</SelectItem>
        </SelectContent>
      </Select>
      {covered && (
        <label className="block space-y-1 text-sm">
          <span>Montant éligible en EUR (facultatif)</span>
          <Input inputMode="decimal" className="text-right" value={amountText} onChange={(e) => setAmount(e.target.value)} aria-invalid={amount === undefined} />
          {amount === undefined && <span className="text-xs text-destructive">Montant invalide</span>}
        </label>
      )}
      <ReasonField value={reason} onChange={setReason} />
      <Button type="submit" className="w-full" disabled={!valid || busy}>Enregistrer la correction</Button>
    </form>
  )
}
