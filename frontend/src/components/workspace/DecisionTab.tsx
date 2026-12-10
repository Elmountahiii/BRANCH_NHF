import type { Decision } from '@/api'
import { CitationChip, type Sources } from '@/components/workspace/CitationChip'
import { ConfidenceBar } from '@/components/workspace/ConfidenceBar'
import { TONES } from '@/components/status/tones'
import { missingLabel } from '@/lib/labels'
import { matchedRule } from '@/lib/rule'

export function DecisionTab({ decision: d, sources, client = false }: { decision: Decision; sources: Sources; client?: boolean }) {
  const rule = matchedRule(d)
  return (
    <div className="space-y-4 text-sm">
      {d.missing_evidence.length > 0 && (
        <div className={`rounded-md p-3 ${TONES.amber}`}>
          <strong>Pièces manquantes : </strong>{d.missing_evidence.map(missingLabel).join(', ')}
        </div>
      )}
      <section>
        <h2 className="font-medium">Explication</h2>
        {/* the stored text names its sources inline; here they are listed below as chips */}
        <p>{d.explanation.replace(/\s*\[[^\]]*(ev-|C-)[^\]]*\]/g, '') || 'Aucune explication disponible.'}</p>
      </section>
      <section>
        <h2 className="font-medium">Règle appliquée</h2>
        <p>{rule ?? 'Non précisée'}</p>
      </section>
      {!client && (
      <section className="space-y-1">
        <h2 className="font-medium">Sources citées</h2>
        <div className="flex flex-wrap gap-1.5">
          {d.citations.length === 0 && <span className="text-muted-foreground">Aucune</span>}
          {d.citations.map((id) => <CitationChip key={id} id={id} sources={sources} />)}
        </div>
      </section>
      )}
      {!client && <ConfidenceBar value={d.confidence} label="Confiance de la décision" />}
    </div>
  )
}
