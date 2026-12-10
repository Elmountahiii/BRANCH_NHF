import { EmptyState } from '@/components/EmptyState'
import { Badge } from '@/components/ui/badge'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { useClauses } from '@/hooks/useClauses'

export default function ClausesPage() {
  const clauses = useClauses()
  return (
    <div className="mx-auto max-w-3xl space-y-3">
      <h1 className="text-lg font-semibold">Clauses</h1>
      {clauses.isPending && <Skeleton className="h-64 w-full" />}
      {clauses.isError && <EmptyState message="Impossible de charger les clauses." action="Réessayer" onAction={() => clauses.refetch()} />}
      {clauses.data?.map((c) => (
        <Card key={c.id} size="sm">
          <CardHeader>
            <CardTitle className="flex items-center gap-2"><Badge variant="outline" className="font-mono">{c.id}</Badge>{c.title}</CardTitle>
          </CardHeader>
          <CardContent className="text-sm">{c.text}</CardContent>
        </Card>
      ))}
    </div>
  )
}
