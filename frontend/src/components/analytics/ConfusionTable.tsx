import type { Matrix } from '@/components/analytics/evalReport'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'

const NAMES: Record<string, string> = {
  covered: 'Couvert', not_covered: 'Non couvert', undetermined: 'Indéterminé', failed: 'Échec',
  automatic: 'Automatique', human_review: 'Revue humaine', fraud_review: 'Revue spécialisée', unlabelled: 'Sans étiquette',
}
const name = (key: string) => NAMES[key] ?? key

export function ConfusionTable({ title, matrix }: { title: string; matrix: Matrix }) {
  const columns = [...new Set(Object.values(matrix).flatMap(Object.keys))].sort()
  const max = Math.max(1, ...Object.values(matrix).flatMap(Object.values))
  return (
    <figure className="space-y-1">
      <figcaption className="text-sm font-medium">{title} <span className="font-normal text-muted-foreground">(ligne : attendu, colonne : obtenu)</span></figcaption>
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead />
            {columns.map((c) => <TableHead key={c} className="text-right">{name(c)}</TableHead>)}
          </TableRow>
        </TableHeader>
        <TableBody>
          {Object.entries(matrix).map(([expected, row]) => (
            <TableRow key={expected}>
              <TableHead scope="row">{name(expected)}</TableHead>
              {columns.map((c) => {
                const n = row[c] ?? 0
                return (
                  <TableCell key={c} className="text-right tabular-nums"
                    style={{ background: `color-mix(in oklch, var(--primary) ${Math.round((n / max) * 45)}%, transparent)` }}>
                    {n}
                  </TableCell>
                )
              })}
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </figure>
  )
}
