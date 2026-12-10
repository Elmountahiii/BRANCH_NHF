import { ConfusionTable } from '@/components/analytics/ConfusionTable'
import type { Ratio, SplitMetrics } from '@/components/analytics/evalReport'
import { Stat } from '@/components/analytics/Stat'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { formatDuration } from '@/lib/format'
import { formatPercent } from '@/lib/labels'

const rate = (r?: Ratio) => r?.value == null
  ? { value: '—', detail: 'Non mesuré' }
  : { value: formatPercent(r.value), detail: `${r.numerator} / ${r.denominator}` }

export function EvalSplit({ title, metrics: m }: { title: string; metrics: SplitMetrics }) {
  return (
    <section className="space-y-3">
      <h3 className="font-medium">{title} · {m.selected_cases} cas</h3>
      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <Stat label="Exactitude de la couverture" {...rate(m.coverage_accuracy)} />
        <Stat label="Exactitude du parcours" {...rate(m.route_accuracy)} />
        <Stat label="Brouillons rejetés pour citations" {...rate(m.rejected_draft_citation_rate)} />
        <Stat label="Décisions avec citations finales invalides" {...rate(m.invalid_final_citation_rate)} />
      </div>
      <div className="grid gap-4 xl:grid-cols-2">
        <ConfusionTable title="Couverture" matrix={m.coverage_confusion} />
        <ConfusionTable title="Parcours" matrix={m.route_confusion} />
      </div>
      <Table>
        <TableHeader>
          <TableRow><TableHead>Étape</TableHead><TableHead className="text-right">Latence p95</TableHead><TableHead className="text-right">Mesures</TableHead></TableRow>
        </TableHeader>
        <TableBody>
          {Object.entries(m.latency_ms).map(([step, t]) => (
            <TableRow key={step}>
              <TableCell className="font-mono text-xs">{step}</TableCell>
              <TableCell className="text-right tabular-nums">{formatDuration(t.p95_ms)}</TableCell>
              <TableCell className="text-right tabular-nums">{t.samples}</TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </section>
  )
}
