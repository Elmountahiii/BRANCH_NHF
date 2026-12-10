import type { ClaimDetail } from '@/api'
import { DecisionTab } from '@/components/workspace/DecisionTab'
import { EvidenceTable } from '@/components/workspace/EvidenceTable'
import { LetterTab } from '@/components/workspace/LetterTab'
import { SignalsTab } from '@/components/workspace/SignalsTab'
import { TraceTab } from '@/components/workspace/TraceTab'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { useClauses } from '@/hooks/useClauses'

const TABS = [['decision', 'Décision'], ['evidence', 'Preuves'], ['signals', 'Incohérences'], ['letter', 'Lettre'], ['trace', 'Trace']]

export function ClaimTabs({ detail: { decision, store }, client = false }: { detail: ClaimDetail; client?: boolean }) {
  // claimants get the outcome and the letter, not the analysis
  const tabs = client ? TABS.filter(([value]) => value === 'decision' || value === 'letter') : TABS
  const clauses = useClauses()
  const sources = { evidences: store.evidences, clauses: clauses.data }
  return (
    <Tabs defaultValue="decision" className="min-w-0">
      <TabsList className="max-w-full overflow-x-auto overflow-y-hidden">
        {tabs.map(([value, label]) => <TabsTrigger key={value} value={value}>{label}</TabsTrigger>)}
      </TabsList>
      <TabsContent value="decision"><DecisionTab decision={decision} sources={sources} client={client} /></TabsContent>
      <TabsContent value="evidence"><EvidenceTable evidences={store.evidences} /></TabsContent>
      <TabsContent value="signals"><SignalsTab decision={decision} consistency={store.consistency} sources={sources} /></TabsContent>
      <TabsContent value="letter"><LetterTab draft={decision.letter_draft} /></TabsContent>
      <TabsContent value="trace"><TraceTab decision={decision} /></TabsContent>
    </Tabs>
  )
}
