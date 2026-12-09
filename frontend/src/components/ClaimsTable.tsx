import type { ClaimSummary } from '@/api'
import { ClaimRow } from '@/components/ClaimRow'
import { Table, TableBody, TableHead, TableHeader, TableRow } from '@/components/ui/table'

const COLUMNS = [
  { label: 'Dossier' }, { label: 'Sinistre' }, { label: 'Date' }, { label: 'Montant déclaré', right: true },
  { label: 'Décision' }, { label: 'Risque' }, { label: 'Statut' }, { label: 'En attente depuis', right: true },
]

export function ClaimsTable({ claims }: { claims: ClaimSummary[] }) {
  return (
    <div className="rounded-lg border">
      <Table>
        <TableHeader>
          <TableRow>
            {COLUMNS.map((c) => (
              <TableHead key={c.label} className={c.right ? 'text-right' : undefined}>{c.label}</TableHead>
            ))}
          </TableRow>
        </TableHeader>
        <TableBody>
          {claims.map((c) => <ClaimRow key={c.claim_id} claim={c} />)}
        </TableBody>
      </Table>
    </div>
  )
}
