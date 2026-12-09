/** The 4 official cases: evidence from the golden fixtures, decisions hand-made from cases.md. */
import f1 from '../../../tests/fixtures/evidence/CLM-SYN-001.json'
import f2 from '../../../tests/fixtures/evidence/CLM-SYN-002.json'
import f3 from '../../../tests/fixtures/evidence/CLM-SYN-003.json'
import f4 from '../../../tests/fixtures/evidence/CLM-SYN-004.json'
import frontBumper from '../../../data/sample-claim/damage-front-bumper.svg?url'
import leftSide from '../../../data/sample-claim/damage-left-side.svg?url'
import estimate from '../../../data/sample-claim/repair-estimate.txt?url'
import type { Attachment, Decision, EvidenceStore } from './types'

export interface MockCase {
  policyId: string
  store: EvidenceStore
  decision: Decision
  attachments: Attachment[]
}

const store = (raw: unknown) => raw as EvidenceStore
const leftImage: Attachment = { name: 'damage-left-side.svg', kind: 'image', url: leftSide }
const frontImage: Attachment = { name: 'damage-front-bumper.svg', kind: 'image', url: frontBumper }
const quote: Attachment = { name: 'repair-estimate.txt', kind: 'estimate', url: estimate }

export function decision(claimId: string, d: Partial<Decision>): Decision {
  return {
    claim_id: claimId, coverage_decision: 'undetermined', route: 'human_review', label: 'HUMAN_REVIEW',
    needs_human_review: true, fraud_score: 0, fraud_risk: 'unknown', fraud_signals: [],
    eligible_amount_eur: null, citations: [], missing_evidence: [], confidence: 0.9, error_states: [],
    explanation: '', letter_draft: '',
    trace: { timings_ms: { load: 4, validate: 2, agents: 38, store: 6, clauses: 1, decide: 3 }, llm_calls: 0, tokens: 0, est_cost_eur: 0 },
    ...d,
  }
}

const letter = (id: string, body: string) =>
  `Objet : votre déclaration de sinistre ${id}\n\nMadame, Monsieur,\n\n${body}\n\nCordialement,\nLe service sinistres`

export const MOCK_CASES: MockCase[] = [
  {
    policyId: 'POL-SYN-AUTO-001', store: store(f1), attachments: [leftImage, quote],
    decision: decision('CLM-SYN-001', {
      coverage_decision: 'covered', route: 'automatic', label: 'COVERED', needs_human_review: false,
      fraud_risk: 'low', eligible_amount_eur: 1550,
      citations: ['C-01', 'C-05', 'ev-policy-period', 'ev-policy-coverage', 'ev-image-damage-left-side', 'ev-pdf-estimate-amount', 'ev-policy-deductible'],
      explanation: 'Collision pendant la période de validité, dommage cohérent. Montant du devis (1 850 EUR) moins la franchise (300 EUR).',
      letter_draft: letter('CLM-SYN-001', 'Votre sinistre est pris en charge à hauteur de 1 550 EUR, franchise déduite (clauses C-01 et C-05).'),
    }),
  },
  {
    policyId: 'POL-SYN-AUTO-002', store: store(f2), attachments: [frontImage],
    decision: decision('CLM-SYN-002', {
      citations: ['C-03', 'ev-form-description', 'ev-image-damage-front-bumper'],
      missing_evidence: ['repair estimate'], confidence: 0.86,
      explanation: 'Le devis de réparation est absent : le dossier nécessite une revue humaine.',
      letter_draft: letter('CLM-SYN-002', 'Merci de nous transmettre un devis de réparation afin de poursuivre l’étude de votre dossier (clause C-03).'),
    }),
  },
  {
    policyId: 'POL-SYN-AUTO-003', store: store(f3), attachments: [leftImage, quote],
    decision: decision('CLM-SYN-003', {
      route: 'fraud_review', fraud_score: 0.61, fraud_risk: 'high',
      citations: ['C-01', 'C-04', 'ev-form-declared-amount', 'ev-pdf-estimate-amount', 'ev-pdf-estimate-date', 'ev-form-incident-date', 'ev-form-description', 'ev-image-damage-left-side'],
      fraud_signals: [
        { code: 'amount_mismatch', weight: 0.35, evidence_ids: ['ev-form-declared-amount', 'ev-pdf-estimate-amount'], text: 'Montant déclaré 9 800 EUR, devis 1 850 EUR.' },
        { code: 'estimate_before_incident', weight: 0.3, evidence_ids: ['ev-pdf-estimate-date', 'ev-form-incident-date'], text: 'Devis daté du 18/11/2026, avant le sinistre du 25/11/2026.' },
        { code: 'severity_mismatch', weight: 0.15, evidence_ids: ['ev-form-description', 'ev-image-damage-left-side'], text: 'Dommage décrit comme majeur, modéré sur l’image.' },
      ],
      explanation: 'Incohérences matérielles entre la déclaration, le devis et l’image : revue spécialisée requise.',
      letter_draft: letter('CLM-SYN-003', 'Votre dossier fait l’objet d’une vérification complémentaire avant décision (clause C-04).'),
    }),
  },
  {
    policyId: 'POL-SYN-AUTO-004', store: store(f4), attachments: [quote],
    decision: decision('CLM-SYN-004', {
      coverage_decision: 'not_covered', route: 'automatic', label: 'NOT_COVERED', needs_human_review: false,
      fraud_risk: 'low', citations: ['C-02', 'ev-form-incident-type', 'ev-policy-coverage'],
      explanation: 'Une panne mécanique sans collision assurée est exclue de la garantie.',
      letter_draft: letter('CLM-SYN-004', 'La panne mécanique déclarée n’est pas couverte par votre contrat (clause C-02).'),
    }),
  },
]
