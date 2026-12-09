import type { Claim } from '@/api'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { formatAmount, formatDate } from '@/lib/format'
import { incidentLabel } from '@/lib/labels'

export function DeclaredIncident({ claim }: { claim: Claim }) {
  const rows = [
    ['Police', claim.policy_id],
    ['Date', formatDate(claim.incident.date)],
    ['Type', incidentLabel(claim.incident.type)],
    ['Montant déclaré', formatAmount(claim.estimated_amount_eur)],
  ]
  return (
    <Card size="sm">
      <CardHeader><CardTitle>Sinistre déclaré</CardTitle></CardHeader>
      <CardContent className="space-y-2 text-sm">
        <dl className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-1">
          {rows.map(([k, v]) => (
            <div key={k} className="contents">
              <dt className="text-muted-foreground">{k}</dt>
              <dd className="text-right tabular-nums">{v}</dd>
            </div>
          ))}
        </dl>
        <p>{claim.incident.description}</p>
      </CardContent>
    </Card>
  )
}
