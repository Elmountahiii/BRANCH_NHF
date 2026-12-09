import type { ClaimSummary } from '@/api'
import { Card, CardContent } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { formatDuration } from '@/lib/format'

interface Props {
  claims?: ClaimSummary[]
  avgMs?: number
  loading: boolean
}

export function KpiRow({ claims, avgMs, loading }: Props) {
  const count = (test: (c: ClaimSummary) => boolean) => claims?.filter(test).length ?? '—'
  const kpis = [
    { label: 'Dossiers', value: claims?.length ?? '—' },
    { label: 'Automatiques', value: count((c) => c.route === 'automatic') },
    { label: 'En revue', value: count((c) => c.status === 'in_review') },
    { label: 'Traitement moyen', value: avgMs === undefined ? '—' : formatDuration(avgMs) },
  ]
  return (
    <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
      {kpis.map((k) => (
        <Card key={k.label} size="sm">
          <CardContent>
            <p className="text-xs text-muted-foreground">{k.label}</p>
            {loading ? <Skeleton className="mt-1 h-7 w-16" /> : <p className="text-2xl font-semibold tabular-nums">{k.value}</p>}
          </CardContent>
        </Card>
      ))}
    </div>
  )
}
