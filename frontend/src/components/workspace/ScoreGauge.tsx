import type { Decision } from '@/api'
import { RISK_LABELS } from '@/lib/labels'

const STROKE: Record<Decision['fraud_risk'], string> = {
  low: 'stroke-green-500', medium: 'stroke-amber-500', high: 'stroke-red-500', unknown: 'stroke-gray-400',
}
const ARC = 'M 10 60 A 50 50 0 0 1 110 60'

export function ScoreGauge({ score, risk }: { score: number; risk: Decision['fraud_risk'] }) {
  const known = risk !== 'unknown'
  const text = known ? score.toLocaleString('fr-FR', { minimumFractionDigits: 2 }) : '—'
  return (
    <figure className="w-40 text-center">
      <svg viewBox="0 0 120 70" role="img" aria-label={`Score d'incohérence ${text}, risque ${RISK_LABELS[risk]}`}>
        <path d={ARC} fill="none" strokeWidth="10" className="stroke-muted" />
        {known && score > 0 && (
          <path d={ARC} fill="none" strokeWidth="10" className={STROKE[risk]} pathLength={1} strokeDasharray={`${score} 1`} />
        )}
        <text x="60" y="58" textAnchor="middle" className="fill-foreground text-lg font-semibold">{text}</text>
      </svg>
      <figcaption className="text-xs text-muted-foreground">
        {known ? `Risque ${RISK_LABELS[risk].toLowerCase()}` : 'Risque non évalué'}
      </figcaption>
    </figure>
  )
}
