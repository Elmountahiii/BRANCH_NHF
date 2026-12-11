import type { AuditEvent } from '@/api'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { formatAmount, formatDateTime } from '@/lib/format'

const TYPES: Record<AuditEvent['type'], string> = {
  processed: 'Traitement', reprocessed: 'Retraitement', confirmed: 'Décision confirmée',
  overridden: 'Décision corrigée', documents_requested: 'Pièces demandées', documents_submitted: 'Pièces reçues et dossier retraité',
}

function details(p: AuditEvent['payload']): string[] {
  const out: string[] = []
  if (p.final_decision) out.push(`Résultat : ${p.final_decision === 'covered' ? 'couvert' : 'non couvert'}`)
  if (typeof p.eligible_amount_eur === 'number') out.push(`Montant : ${formatAmount(p.eligible_amount_eur)}`)
  if (p.drop) out.push(p.drop === 'estimate' ? 'Sans devis' : 'Sans photo')
  if (p.llm === 'off') out.push('Sans LLM')
  if (typeof p.reason === 'string') out.push(`Motif : ${p.reason}`)
  if (Array.isArray(p.files)) out.push(p.files.join(', '))
  return out
}

export function AuditTimeline({ events }: { events: AuditEvent[] }) {
  return (
    <Card size="sm">
      <CardHeader><CardTitle>Historique</CardTitle></CardHeader>
      <CardContent>
        <ol className="space-y-3 border-l pl-3 text-sm">
          {[...events].reverse().map((e) => (
            <li key={e.id}>
              <p className="font-medium">{TYPES[e.type]}</p>
              <p className="text-xs text-muted-foreground">{formatDateTime(e.at)} · {e.actor === 'system' ? 'Système' : e.actor}</p>
              {details(e.payload).map((d) => <p key={d} className="text-xs break-words">{d}</p>)}
            </li>
          ))}
        </ol>
      </CardContent>
    </Card>
  )
}
