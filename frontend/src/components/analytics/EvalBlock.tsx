import { evalReportSchema } from '@/components/analytics/evalReport'
import { EvalSplit } from '@/components/analytics/EvalSplit'

const SPLITS: Record<string, string> = { dev: 'Jeu de développement', test: 'Jeu de test figé' }
const note = 'rounded-lg border border-dashed p-6 text-center text-sm text-muted-foreground'

export function EvalBlock({ report }: { report: unknown }) {
  if (report == null) return <p className={note}>Évaluation non exécutée</p>
  const parsed = evalReportSchema.safeParse(report)
  if (!parsed.success) return <p className={note}>Rapport d'évaluation illisible (format inattendu)</p>
  const splits = Object.entries(parsed.data.splits)
  if (!splits.length) return <p className={note}>Évaluation non exécutée</p>
  return <>{splits.map(([key, s]) => <EvalSplit key={key} title={SPLITS[key] ?? key} metrics={s.metrics} />)}</>
}
