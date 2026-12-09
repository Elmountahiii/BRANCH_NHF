import type { ClaimSummary } from '@/api'
import { Badge } from '@/components/ui/badge'
import { TONES } from './tones'

const LABELS: Record<ClaimSummary['label'], { text: string; tone: string }> = {
  COVERED: { text: 'Couvert', tone: TONES.green },
  NOT_COVERED: { text: 'Non couvert', tone: TONES.gray },
  HUMAN_REVIEW: { text: 'Revue humaine', tone: TONES.amber },
}

export function LabelBadge({ label }: { label: ClaimSummary['label'] }) {
  return <Badge className={LABELS[label].tone}>{LABELS[label].text}</Badge>
}
