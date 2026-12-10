import { CountBars, type Count } from '@/components/analytics/CountBars'
import { EvalBlock } from '@/components/analytics/EvalBlock'
import { Stat } from '@/components/analytics/Stat'
import { EmptyState } from '@/components/EmptyState'
import { Skeleton } from '@/components/ui/skeleton'
import { useMetrics } from '@/hooks/useMetrics'
import { formatDuration } from '@/lib/format'
import { formatPercent, ROUTE_LABELS } from '@/lib/labels'

// status colours carry the same meaning as the badges
const LABELS: Record<string, { name: string; fill: string }> = {
  COVERED: { name: 'Couvert', fill: 'var(--color-green-500)' },
  NOT_COVERED: { name: 'Non couvert', fill: 'var(--color-gray-400)' },
  HUMAN_REVIEW: { name: 'Revue humaine', fill: 'var(--color-amber-500)' },
}

export default function AnalyticsPage() {
  const metrics = useMetrics()
  if (metrics.isPending) return <Skeleton className="h-96 w-full" />
  if (metrics.isError)
    return <EmptyState message="Impossible de charger les indicateurs." action="Réessayer" onAction={() => metrics.refetch()} />

  const { live, eval: report } = metrics.data
  const byLabel: Count[] = Object.entries(live.counts_by_label).map(([key, count]) => ({
    count, ...(LABELS[key] ?? { name: key, fill: 'var(--primary)' }),
  }))
  const byRoute: Count[] = Object.entries(live.counts_by_route).map(([key, count]) => ({
    count, name: ROUTE_LABELS[key as keyof typeof ROUTE_LABELS] ?? key, fill: 'var(--primary)',
  }))

  return (
    <div className="space-y-6">
      <h1 className="text-lg font-semibold">Analytique</h1>
      <section className="space-y-3">
        <h2 className="font-medium">Dossiers en cours</h2>
        <div className="grid gap-3 sm:grid-cols-3">
          <Stat label="Taux d'automatisation" value={formatPercent(live.automation_rate)} />
          <Stat label="Taux de revue" value={formatPercent(live.review_rate)} />
          <Stat label="Traitement moyen" value={formatDuration(live.avg_processing_ms)} />
        </div>
        <div className="grid gap-3 lg:grid-cols-2">
          <CountBars title="Par décision" data={byLabel} />
          <CountBars title="Par parcours" data={byRoute} />
        </div>
      </section>
      <section className="space-y-3">
        <h2 className="font-medium">Évaluation</h2>
        <EvalBlock report={report} />
      </section>
    </div>
  )
}
