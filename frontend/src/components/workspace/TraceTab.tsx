import type { Decision } from '@/api'
import { Badge } from '@/components/ui/badge'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { formatDuration } from '@/lib/format'

export function TraceTab({ decision: { trace, error_states } }: { decision: Decision }) {
  return (
    <div className="space-y-4 text-sm">
      <Table>
        <TableHeader>
          <TableRow><TableHead>Étape</TableHead><TableHead className="text-right">Durée</TableHead></TableRow>
        </TableHeader>
        <TableBody>
          {Object.entries(trace.timings_ms).map(([step, ms]) => (
            <TableRow key={step}>
              <TableCell className="font-mono text-xs">{step}</TableCell>
              <TableCell className="text-right tabular-nums">{formatDuration(ms)}</TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
      <p>Appels LLM : {trace.llm_calls} · jetons : {trace.tokens} · coût estimé : {trace.est_cost_eur.toLocaleString('fr-FR', { maximumFractionDigits: 4 })} EUR</p>
      <div className="flex flex-wrap items-center gap-1.5">
        <span className="font-medium">États d'erreur :</span>
        {error_states.length === 0 ? <span className="text-muted-foreground">aucun</span>
          : error_states.map((e) => <Badge key={e} variant="destructive" className="font-mono">{e}</Badge>)}
      </div>
    </div>
  )
}
