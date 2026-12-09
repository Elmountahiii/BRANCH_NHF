import type { ClaimSummary } from '@/api'
import { Badge } from '@/components/ui/badge'
import { RISK_LABELS } from '@/lib/labels'
import { TONES } from './tones'

const RISK_TONES: Record<ClaimSummary['fraud_risk'], string> = {
  low: TONES.green, medium: TONES.amber, high: TONES.red, unknown: TONES.gray,
}

/** The score is meaningless when the risk is unknown, so it is not shown then. */
export function RiskBadge({ risk, score }: { risk: ClaimSummary['fraud_risk']; score: number }) {
  return (
    <Badge className={RISK_TONES[risk]}>
      {RISK_LABELS[risk]}
      {risk !== 'unknown' && <span className="tabular-nums">{score.toLocaleString('fr-FR', { minimumFractionDigits: 2 })}</span>}
    </Badge>
  )
}
