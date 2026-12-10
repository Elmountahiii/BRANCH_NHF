import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'
import type { ClaimDetail } from '@/api'
import { LabelBadge } from '@/components/status/LabelBadge'
import { RiskBadge } from '@/components/status/RiskBadge'
import { formatAmount } from '@/lib/format'
import { ROUTE_LABELS, STATUS_LABELS } from '@/lib/labels'

export function ClaimHeader({ detail, actions, client = false }: { detail: ClaimDetail; actions?: ReactNode; client?: boolean }) {
  const { decision: d, summary } = detail
  const eligible = d.eligible_amount_eur
  return (
    <header className="space-y-1">
      <Link to="/" className="text-xs text-muted-foreground hover:underline">← {client ? 'Mes dossiers' : "File d'attente"}</Link>
      <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
        <h1 className="text-lg font-semibold">{d.claim_id}</h1>
        <LabelBadge label={d.label} />
        {!client && <RiskBadge risk={d.fraud_risk} score={d.fraud_score} />}
        <span className="text-sm text-muted-foreground">{ROUTE_LABELS[d.route]} · {STATUS_LABELS[summary.status]}</span>
        <span className="text-sm">
          Montant éligible : <strong className="tabular-nums">{eligible == null ? '—' : formatAmount(eligible)}</strong>
        </span>
        <div className="ml-auto">{actions}</div>
      </div>
    </header>
  )
}
