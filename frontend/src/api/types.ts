import type { components, operations } from './schema'

type S = components['schemas']
export type ClaimSummary = S['ClaimSummary']
export type ClaimDetail = S['ClaimDetail']
export type Claim = S['Claim']
export type EvidenceStore = S['EvidenceStore']
export type Evidence = S['Evidence']
export type Decision = S['DecisionOutput']
export type Attachment = S['Attachment']
export type AuditEvent = S['AuditEvent']
export type ReviewAction = S['ReviewAction']
export type DocumentRequest = S['DocumentRequest']
export type Clause = S['Clause']
export type Metrics = S['Metrics']
export type Health = S['Health']
export type ClaimFilters = NonNullable<operations['listClaims']['parameters']['query']>
export type ReprocessOptions = NonNullable<operations['reprocessClaim']['parameters']['query']>

/** Implemented by both the HTTP client and the mocks. */
export interface Api {
  health(): Promise<Health>
  listClaims(filters?: ClaimFilters): Promise<ClaimSummary[]>
  createClaim(claim: Claim, files: File[]): Promise<ClaimSummary>
  seedClaims(): Promise<ClaimSummary[]>
  getClaim(id: string): Promise<ClaimDetail>
  reprocessClaim(id: string, options: ReprocessOptions): Promise<ClaimDetail>
  reviewClaim(id: string, action: ReviewAction): Promise<AuditEvent>
  submitDocuments(id: string, requestId: number, files: File[]): Promise<ClaimDetail>
  retryDocumentNotice(id: string, requestId: number): Promise<DocumentRequest>
  getAudit(id: string): Promise<AuditEvent[]>
  listClauses(): Promise<Clause[]>
  getMetrics(): Promise<Metrics>
  /** Attachment URLs from the API are relative to the API host. */
  fileUrl(url: string): string
}
