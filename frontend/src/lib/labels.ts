import type { ClaimSummary } from '@/api'

export const ROUTE_LABELS: Record<ClaimSummary['route'], string> = {
  automatic: 'Automatique', human_review: 'Revue humaine', fraud_review: 'Revue spécialisée',
}
export const STATUS_LABELS: Record<ClaimSummary['status'], string> = {
  processed: 'Traité', in_review: 'En revue', closed: 'Clos',
}
export const RISK_LABELS: Record<ClaimSummary['fraud_risk'], string> = {
  low: 'Faible', medium: 'Moyen', high: 'Élevé', unknown: 'Inconnu',
}
const INCIDENT_LABELS: Record<string, string> = {
  collision: 'Collision', mechanical_failure: 'Panne mécanique', theft: 'Vol', glass: 'Bris de glace',
}
export const incidentLabel = (type: string) => INCIDENT_LABELS[type] ?? (type || 'Non renseigné')

export const SOURCE_LABELS: Record<string, string> = {
  form: 'Déclaration', image: 'Image', pdf: 'Devis', audio: 'Audio', contract: 'Police',
}
const MISSING_LABELS: Record<string, string> = {
  'repair estimate': 'Devis de réparation', 'damage image': 'Photo du dommage',
}
export const missingLabel = (item: string) => {
  const key = item.replace(/^missing:\s*/, '').replace(/\s*\(C-\d{2}\)$/, '')
  return MISSING_LABELS[key] ?? key
}
export const formatPercent = (ratio: number) => `${Math.round(ratio * 100)} %`
