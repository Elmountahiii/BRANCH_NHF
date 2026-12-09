import { MIN_REASON, validReason } from '@/components/review/validate'
import { Textarea } from '@/components/ui/textarea'

export function ReasonField({ value, onChange }: { value: string; onChange: (v: string) => void }) {
  const short = value.length > 0 && !validReason(value)
  return (
    <label className="block space-y-1 text-sm">
      <span>Motif</span>
      <Textarea value={value} onChange={(e) => onChange(e.target.value)} aria-invalid={short} />
      <span className={short ? 'text-xs text-destructive' : 'text-xs text-muted-foreground'}>
        {MIN_REASON} caractères minimum ({value.trim().length})
      </span>
    </label>
  )
}
