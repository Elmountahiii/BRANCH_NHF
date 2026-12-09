import type { Clause, Evidence } from '@/api'
import { Badge } from '@/components/ui/badge'
import { Tooltip, TooltipContent, TooltipTrigger } from '@/components/ui/tooltip'
import { formatPercent, SOURCE_LABELS } from '@/lib/labels'

export interface Sources {
  evidences: Evidence[]
  clauses?: Clause[]
}

function describe(id: string, { evidences, clauses }: Sources): string | null {
  const e = evidences.find((x) => x.evidence_id === id)
  if (e) return `${SOURCE_LABELS[e.source_type]} · confiance ${formatPercent(e.confidence)} — ${e.claim}`
  const c = clauses?.find((x) => x.id === id)
  return c ? `${c.title} — ${c.text}` : null
}

export function CitationChip({ id, sources }: { id: string; sources: Sources }) {
  const text = describe(id, sources)
  // clauses still loading is not the same as an unknown citation
  const unknown = text === null && (!id.startsWith('C-') || sources.clauses !== undefined)
  return (
    <Tooltip>
      <TooltipTrigger asChild>
        <button type="button" className="rounded-full">
          <Badge variant={unknown ? 'destructive' : 'outline'} className="font-mono">{id}</Badge>
        </button>
      </TooltipTrigger>
      <TooltipContent className="max-w-sm">{text ?? (unknown ? 'Référence introuvable' : 'Chargement…')}</TooltipContent>
    </Tooltip>
  )
}
