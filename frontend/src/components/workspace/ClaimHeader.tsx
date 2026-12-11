import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'
import type { ClaimDetail } from '@/api'
import { LabelBadge } from '@/components/status/LabelBadge'
import { RiskBadge } from '@/components/status/RiskBadge'
import { formatAmount } from '@/lib/format'
import { ROUTE_LABELS, STATUS_LABELS } from '@/lib/labels'

export function ClaimHeader({ detail, actions, client = false }: { detail: ClaimDetail; actions?: ReactNode; client?: boolean }) {
  const { decision: d, summary, final_decision: final, final_amount_eur: finalAmount } = detail
  return (
    <header className="space-y-1">
      <Link to="/" className="text-xs text-muted-foreground hover:underline">← {client ? 'Mes dossiers' : "File d'attente"}</Link>
      <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
        <h1 className="text-lg font-semibold">{d.claim_id}</h1>
        {!client && <RiskBadge risk={d.fraud_risk} score={d.fraud_score} />}
        <span className="text-sm text-muted-foreground">{ROUTE_LABELS[d.route]} · {STATUS_LABELS[summary.status]}</span>
        <div className="ml-auto">{actions}</div>
      </div>
      <div className="flex flex-wrap gap-x-6 gap-y-2 text-sm">
        <div className="flex flex-wrap items-center gap-x-2 gap-y-1">
          <span className="text-muted-foreground">Décision du pipeline</span>
          <LabelBadge label={d.label} />
          {d.eligible_amount_eur != null && (
            <span>Montant éligible <strong className="tabular-nums">{formatAmount(d.eligible_amount_eur)}</strong></span>
          )}
        </div>
        {final && (
          <div className="flex flex-wrap items-center gap-x-2 gap-y-1">
            <span className="text-muted-foreground">Décision finale du gestionnaire</span>
            <LabelBadge label={final === 'covered' ? 'COVERED' : 'NOT_COVERED'} />
            {finalAmount != null && <span>Montant éligible <strong className="tabular-nums">{formatAmount(finalAmount)}</strong></span>}
          </div>
        )}
      </div>
    </header>
  )
}
