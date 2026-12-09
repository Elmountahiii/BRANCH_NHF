import { formatPercent } from '@/lib/labels'

export function ConfidenceBar({ value, label = 'Confiance' }: { value: number; label?: string }) {
  return (
    <div className="flex items-center gap-2" role="meter" aria-label={label} aria-valuenow={value} aria-valuemin={0} aria-valuemax={1}>
      <div className="h-1.5 w-16 overflow-hidden rounded-full bg-muted">
        <div className="h-full rounded-full bg-primary" style={{ width: formatPercent(value).replace(' ', '') }} />
      </div>
      <span className="text-xs tabular-nums text-muted-foreground">{formatPercent(value)}</span>
    </div>
  )
}
