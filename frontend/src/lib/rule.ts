import type { Decision } from '@/api'

/**
 * The Decision has no "rule" field: name the arbiter rule only when its output identifies it
 * (spec rule order), otherwise return null rather than guess.
 */
export function matchedRule(d: Decision): string | null {
  const cites = (id: string) => d.citations.includes(id)
  if (d.error_states.includes('invalid_input')) return 'Entrée invalide ou police inconnue'
  if (d.coverage_decision === 'not_covered' && cites('C-01')) return 'Date hors période de validité'
  if (d.coverage_decision === 'not_covered' && cites('C-02')) return 'Type de sinistre non couvert'
  if (cites('C-03') && d.missing_evidence.length) return 'Pièce requise manquante ou illisible'
  if (d.route === 'fraud_review') return 'Incohérences matérielles : revue spécialisée'
  if (d.route === 'automatic' && d.coverage_decision === 'covered') return 'Couvert, franchise déduite'
  return null
}
