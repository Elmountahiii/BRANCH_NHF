import type { Evidence } from '@/api'
import { ConfidenceBar } from '@/components/workspace/ConfidenceBar'
import { Badge } from '@/components/ui/badge'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { SOURCE_LABELS } from '@/lib/labels'

export function EvidenceTable({ evidences }: { evidences: Evidence[] }) {
  if (!evidences.length) return <p className="text-sm text-muted-foreground">Aucune preuve extraite.</p>
  return (
    <Table>
      <TableHeader>
        <TableRow>
          {['Identifiant', 'Source', 'Fait', 'Confiance', 'Référence'].map((h) => <TableHead key={h}>{h}</TableHead>)}
        </TableRow>
      </TableHeader>
      <TableBody>
        {evidences.map((e) => (
          <TableRow key={e.evidence_id}>
            <TableCell><Badge variant="outline" className="font-mono">{e.evidence_id}</Badge></TableCell>
            <TableCell>{SOURCE_LABELS[e.source_type]}</TableCell>
            <TableCell className="min-w-56 whitespace-normal">{e.claim}</TableCell>
            <TableCell><ConfidenceBar value={e.confidence} /></TableCell>
            <TableCell className="text-xs text-muted-foreground">{e.source_ref ?? '—'}</TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  )
}
