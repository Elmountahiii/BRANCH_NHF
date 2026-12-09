import type { Decision, EvidenceStore } from '@/api'
import { CitationChip, type Sources } from '@/components/workspace/CitationChip'
import { ScoreGauge } from '@/components/workspace/ScoreGauge'

interface Props {
  decision: Decision
  consistency: EvidenceStore['consistency']
  sources: Sources
}

export function SignalsTab({ decision: d, consistency, sources }: Props) {
  return (
    <div className="space-y-4 text-sm">
      <ScoreGauge score={d.fraud_score} risk={d.fraud_risk} />
      <section className="space-y-2">
        <h2 className="font-medium">Signaux ({d.fraud_signals.length})</h2>
        {d.fraud_signals.length === 0 && <p className="text-muted-foreground">Aucune incohérence pondérée.</p>}
        {d.fraud_signals.map((s) => (
          <div key={s.code} className="space-y-1.5 rounded-md border p-3">
            <div className="flex items-center justify-between gap-2">
              <span className="font-medium">Incohérence détectée</span>
              <span className="text-xs tabular-nums text-muted-foreground">
                poids {s.weight.toLocaleString('fr-FR', { minimumFractionDigits: 2 })}
              </span>
            </div>
            <div className="h-1.5 overflow-hidden rounded-full bg-muted">
              <div className="h-full bg-amber-500" style={{ width: `${s.weight * 100}%` }} />
            </div>
            <p>{s.text}</p>
            <div className="flex flex-wrap gap-1.5">
              {s.evidence_ids.map((id) => <CitationChip key={id} id={id} sources={sources} />)}
            </div>
          </div>
        ))}
      </section>
      <section>
        <h2 className="font-medium">Cohérence du dossier</h2>
        {consistency.issues.length === 0
          ? <p className="text-muted-foreground">Aucun point relevé.</p>
          : <ul className="list-disc pl-5">{consistency.issues.map((i) => <li key={i}>{i}</li>)}</ul>}
      </section>
    </div>
  )
}
