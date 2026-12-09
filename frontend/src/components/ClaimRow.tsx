import { Link, useNavigate } from 'react-router-dom'
import type { ClaimSummary } from '@/api'
import { LabelBadge } from '@/components/status/LabelBadge'
import { RiskBadge } from '@/components/status/RiskBadge'
import { TableCell, TableRow } from '@/components/ui/table'
import { formatAmount, formatDate, formatDateTime, formatSince } from '@/lib/format'
import { incidentLabel, STATUS_LABELS } from '@/lib/labels'

export function ClaimRow({ claim: c }: { claim: ClaimSummary }) {
  const navigate = useNavigate()
  const path = `/claims/${encodeURIComponent(c.claim_id)}`
  return (
    <TableRow className="cursor-pointer" onClick={() => navigate(path)}>
      <TableCell className="font-medium">
        {/* a real link keeps the row reachable by keyboard and openable in a new tab */}
        <Link to={path} className="hover:underline" onClick={(e) => e.stopPropagation()}>{c.claim_id}</Link>
      </TableCell>
      <TableCell>{incidentLabel(c.incident_type)}</TableCell>
      <TableCell>{formatDate(c.incident_date)}</TableCell>
      <TableCell className="text-right tabular-nums">{formatAmount(c.declared_amount_eur)}</TableCell>
      <TableCell><LabelBadge label={c.label} /></TableCell>
      <TableCell><RiskBadge risk={c.fraud_risk} score={c.fraud_score} /></TableCell>
      <TableCell>{STATUS_LABELS[c.status]}</TableCell>
      <TableCell className="text-right tabular-nums" title={c.waiting_since ? formatDateTime(c.waiting_since) : undefined}>
        {c.waiting_since ? formatSince(c.waiting_since) : '—'}
      </TableCell>
    </TableRow>
  )
}
