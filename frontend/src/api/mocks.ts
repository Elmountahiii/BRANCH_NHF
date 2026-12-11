import contract from '../../../data/synthetic-dataset/contracts/auto-policy-synthetic.md?raw'
import { ApiError } from './client'
import { decision, MOCK_CASES, type MockCase } from './mockCases'
import type { Api, AuditEvent, Claim, ClaimDetail, ClaimSummary, Clause, Evidence } from './types'

// the real report if `eval.run_eval` has been run locally; the glob is simply empty otherwise
const evalReport = Object.values(
  import.meta.glob<Record<string, unknown>>('../../../results/eval-report.json', { eager: true, import: 'default' }),
)[0] ?? null

const CREATED_AT = '2026-12-01T09:00:00Z'
const db = new Map<string, ClaimDetail>()
let nextAuditId = 1

const delay = <T>(value: T) => new Promise<T>((ok) => setTimeout(() => ok(structuredClone(value)), 250))

function attr<T>(evidences: Evidence[], id: string, key: string): T {
  return evidences.find((e) => e.evidence_id === id)?.attributes?.[key] as T
}

function audit(claimId: string, type: AuditEvent['type'], actor = 'system', payload: Record<string, unknown> = {}): AuditEvent {
  return { id: nextAuditId++, claim_id: claimId, at: new Date().toISOString(), actor, type, payload }
}

function summarize(claim: Claim, d: ClaimDetail['decision'], createdAt: string): ClaimSummary {
  const review = d.route !== 'automatic'
  return {
    claim_id: claim.claim_id, policy_id: claim.policy_id, incident_type: claim.incident.type,
    incident_date: claim.incident.date, declared_amount_eur: claim.estimated_amount_eur, label: d.label,
    route: d.route, coverage_decision: d.coverage_decision, fraud_risk: d.fraud_risk, fraud_score: d.fraud_score,
    status: review ? 'in_review' : 'processed', created_at: createdAt, waiting_since: review ? createdAt : null,
  }
}

function fromCase(c: MockCase): ClaimDetail {
  const ev = c.store.evidences
  const claim: Claim = {
    claim_id: c.store.claim_id, policy_id: c.policyId, reported_by: 'policyholder',
    incident: {
      date: attr(ev, 'ev-form-incident-date', 'incident_date'),
      type: attr(ev, 'ev-form-incident-type', 'incident_type'),
      description: attr(ev, 'ev-form-description', 'text'),
    },
    estimated_amount_eur: attr(ev, 'ev-form-declared-amount', 'amount_eur'),
    attachments: c.attachments.map((a) => a.name),
  }
  return {
    claim, store: c.store, decision: c.decision, attachments: c.attachments,
    final_decision: null, final_amount_eur: null,
    summary: summarize(claim, c.decision, CREATED_AT), audit: [audit(claim.claim_id, 'processed')],
  }
}

function seed() {
  for (const c of MOCK_CASES) if (!db.has(c.store.claim_id)) db.set(c.store.claim_id, fromCase(c))
}
seed()

function find(id: string): ClaimDetail {
  const detail = db.get(id)
  if (!detail) throw new Error(`Dossier introuvable : ${id}`)
  return detail
}

const summaries = () => [...db.values()].map((d) => d.summary)

const clauses: Clause[] = [...contract.matchAll(/^## Clause (C-\d{2}) - (.+)\r?\n+([\s\S]*?)(?=\r?\n## |$(?![\s\S]))/gm)]
  .map(([, id, title, text]) => ({ id, title: title.trim(), text: text.trim() }))

export const mockApi: Api = {
  health: () => delay({ status: 'ok', llm_enabled: false, version: 'mock' }),
  listClaims: ({ status, route, risk, q, sort } = {}) => {
    const rows = summaries().filter(
      (s) => (!status || s.status === status) && (!route || s.route === route) && (!risk || s.fraud_risk === risk) &&
        (!q || `${s.claim_id} ${s.policy_id}`.toLowerCase().includes(q.toLowerCase())),
    )
    if (sort === 'score') rows.sort((a, b) => b.fraud_score - a.fraud_score)
    else if (sort === 'created') rows.sort((a, b) => b.created_at.localeCompare(a.created_at))
    else rows.sort((a, b) => (a.waiting_since ?? '9').localeCompare(b.waiting_since ?? '9'))
    return delay(rows)
  },
  createClaim: (claim, files) => {
    // same answer as the backend for a policy it does not know
    if (!MOCK_CASES.some((c) => c.policyId === claim.policy_id)) {
      return Promise.reject(new ApiError(422, `Police inconnue : ${claim.policy_id}`))
    }
    const d = decision(claim.claim_id, { explanation: 'Mode démo : aucun pipeline exécuté, revue humaine.' })
    const detail: ClaimDetail = {
      claim, decision: d, summary: summarize(claim, d, new Date().toISOString()),
      final_decision: null, final_amount_eur: null,
      store: { claim_id: claim.claim_id, domain: 'auto', evidences: [], fraud: { score: 0, signals: [] }, consistency: { status: 'consistent', issues: [] } },
      attachments: files.map((f) => ({
        name: f.name, url: URL.createObjectURL(f),
        kind: f.type.startsWith('image/') ? 'image' : /\.(pdf|txt)$/i.test(f.name) ? 'estimate' : 'other',
      })),
      audit: [audit(claim.claim_id, 'processed')],
    }
    db.set(claim.claim_id, detail)
    return delay(detail.summary)
  },
  seedClaims: () => {
    seed()
    return delay(summaries())
  },
  getClaim: async (id) => delay(find(id)),
  reprocessClaim: async (id, { drop, llm }) => {
    const current = find(id)
    if (current.summary.status === 'closed') throw new ApiError(409, 'Le dossier est clos')
    const original = MOCK_CASES.find((c) => c.store.claim_id === id)
    const base = original ? fromCase(original) : current
    const evidences = base.store.evidences.filter(
      (e) => !(drop === 'estimate' && e.source_type === 'pdf') && !(drop === 'image' && e.source_type === 'image'),
    )
    // rules 1-3 win over missing evidence: a declined claim stays declined
    const d = drop && base.decision.coverage_decision !== 'not_covered'
      ? decision(id, { citations: ['C-03'], missing_evidence: [drop === 'estimate' ? 'repair estimate' : 'damage image'], explanation: 'Pièce requise absente : revue humaine.' })
      : base.decision
    const next: ClaimDetail = {
      ...base, decision: d, store: { ...base.store, evidences },
      summary: summarize(base.claim, d, current.summary.created_at),
      attachments: base.attachments.filter((a) => a.kind !== drop),
      audit: [...current.audit, audit(id, 'reprocessed', 'system', { drop, llm })],
    }
    db.set(id, next)
    return delay(next)
  },
  reviewClaim: async (id, action) => {
    const detail = find(id)
    if (detail.summary.status === 'closed') throw new ApiError(409, 'Le dossier est clos')
    const reviewer = action.reviewer.trim()
    const reason = action.reason?.trim() ?? ''
    if (!reviewer) throw new ApiError(422, 'Le nom du gestionnaire est obligatoire')
    if (action.action !== 'confirm' && reason.length < 10) throw new ApiError(422, 'Le motif doit contenir au moins 10 caractères')

    const payload: AuditEvent['payload'] = { action: action.action, reviewer }
    if (reason) payload.reason = reason
    if (action.action === 'request_documents') {
      detail.summary = { ...detail.summary, status: 'in_review', waiting_since: detail.summary.created_at }
    } else {
      const confirm = action.action === 'confirm'
      const final = confirm ? detail.decision.coverage_decision : action.final_decision
      if (final !== 'covered' && final !== 'not_covered') {
        throw new ApiError(confirm ? 409 : 422, 'Une décision finale est requise pour clôturer le dossier')
      }
      const amount = confirm ? detail.decision.eligible_amount_eur : action.eligible_amount_eur
      if (amount != null && (!Number.isFinite(amount) || amount < 0)) throw new ApiError(422, 'Le montant est invalide')
      detail.summary = { ...detail.summary, status: 'closed', waiting_since: null }
      detail.final_decision = final
      detail.final_amount_eur = final === 'covered' ? amount ?? null : null
      payload.final_decision = final
      if (detail.final_amount_eur != null) payload.eligible_amount_eur = detail.final_amount_eur
    }
    const type = ({ confirm: 'confirmed', override: 'overridden', request_documents: 'documents_requested' } as const)[action.action]
    const event = audit(id, type, reviewer, payload)
    detail.audit.push(event)
    detail.document_request = type === 'documents_requested'
      ? { id: event.id, reason, delivery: 'unavailable', can_retry: false }
      : null
    return delay(event)
  },
  submitDocuments: async () => { throw new ApiError(501, 'Le dépôt de pièces nécessite l’API en direct.') },
  retryDocumentNotice: async () => { throw new ApiError(501, 'L’envoi du courriel nécessite l’API en direct.') },
  getAudit: async (id) => delay(find(id).audit),
  listClauses: () => delay(clauses),
  getMetrics: () => {
    const rows = summaries()
    const count = (key: 'label' | 'route') =>
      rows.reduce<Record<string, number>>((acc, r) => ({ ...acc, [r[key]]: (acc[r[key]] ?? 0) + 1 }), {})
    const automatic = rows.filter((r) => r.route === 'automatic').length / (rows.length || 1)
    return delay({
      live: { counts_by_label: count('label'), counts_by_route: count('route'), automation_rate: automatic, review_rate: 1 - automatic, avg_processing_ms: 54 },
      eval: evalReport,
    })
  },
  fileUrl: (url) => url,
}
