import { keepPreviousData } from '@tanstack/react-query'
import { ClaimFilters } from '@/components/ClaimFilters'
import { ClaimsTable } from '@/components/ClaimsTable'
import { EmptyState } from '@/components/EmptyState'
import { KpiRow } from '@/components/KpiRow'
import { Skeleton } from '@/components/ui/skeleton'
import { useClaimFilters } from '@/hooks/useClaimFilters'
import { useClaims, useSeed } from '@/hooks/useClaims'
import { useMetrics } from '@/hooks/useMetrics'

export default function QueuePage() {
  const { filters, setFilter, reset } = useClaimFilters()
  const all = useClaims() // KPIs and "is the queue empty?" ignore the filters
  const list = useClaims(filters, { placeholderData: keepPreviousData })
  const metrics = useMetrics()
  const seed = useSeed()

  const content = () => {
    if (list.isPending) return <Skeleton className="h-48 w-full" />
    if (list.isError) return <EmptyState message="Impossible de charger les dossiers." action="Réessayer" onAction={() => list.refetch()} />
    if (all.data?.length === 0)
      return <EmptyState message="Aucun dossier pour le moment." action="Charger les cas de démo" onAction={() => seed.mutate()} busy={seed.isPending} />
    if (list.data.length === 0) return <EmptyState message="Aucun dossier ne correspond aux filtres." action="Réinitialiser les filtres" onAction={reset} />
    return <ClaimsTable claims={list.data} />
  }

  return (
    <div className="space-y-4">
      <h1 className="text-lg font-semibold">File d'attente</h1>
      <KpiRow claims={all.data} avgMs={metrics.data?.live.avg_processing_ms} loading={all.isPending} />
      <ClaimFilters filters={filters} onChange={setFilter} />
      {content()}
    </div>
  )
}
