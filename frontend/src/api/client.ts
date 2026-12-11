import { toast } from 'sonner'
import type { Api } from './types'

const BASE_URL = (import.meta.env.VITE_API_URL ?? 'http://localhost:8000').replace(/\/$/, '')

export class ApiError extends Error {
  readonly status: number
  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

function errorMessage(body: unknown, fallback: string): string {
  const detail = (body as { detail?: unknown } | null)?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) return detail.map((d: { msg?: string }) => d.msg).join(', ')
  const reason = (detail as { reason?: string } | undefined)?.reason
  return reason ?? fallback
}

/** One toast per distinct failure (same id), so query retries do not stack. */
function fail(status: number, message: string): never {
  toast.error(message, { id: `${status}:${message}` })
  throw new ApiError(status, message)
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response
  try {
    res = await fetch(`${BASE_URL}${path}`, { ...init, credentials: 'include' })
  } catch {
    return fail(0, 'API injoignable')
  }
  const body: unknown = await res.json().catch(() => null)
  if (res.status === 401) window.dispatchEvent(new Event('vericlaim:unauthorized'))
  if (!res.ok) return fail(res.status, errorMessage(body, `Erreur ${res.status}`))
  return body as T
}

function query(params?: Record<string, string | null | undefined>): string {
  const q = new URLSearchParams()
  for (const [k, v] of Object.entries(params ?? {})) if (v) q.set(k, v)
  return q.size ? `?${q}` : ''
}

const claimPath = (id: string) => `/api/claims/${encodeURIComponent(id)}`
const post = (body?: BodyInit, headers?: HeadersInit): RequestInit => ({ method: 'POST', body, headers })

export const httpApi: Api = {
  health: () => request('/health'),
  listClaims: (filters) => request(`/api/claims${query(filters)}`),
  createClaim: (claim, files) => {
    const form = new FormData()
    form.set('claim', JSON.stringify(claim))
    for (const f of files) form.append('files', f)
    return request('/api/claims', post(form))
  },
  seedClaims: () => request('/api/claims/seed', post()),
  getClaim: (id) => request(claimPath(id)),
  reprocessClaim: (id, options) => request(`${claimPath(id)}/reprocess${query(options)}`, post()),
  reviewClaim: (id, action) =>
    request(`${claimPath(id)}/review`, post(JSON.stringify(action), { 'Content-Type': 'application/json' })),
  submitDocuments: (id, requestId, files) => {
    const form = new FormData()
    form.set('request_id', String(requestId))
    for (const file of files) form.append('files', file)
    return request(`${claimPath(id)}/documents`, post(form))
  },
  retryDocumentNotice: (id, requestId) => request(`${claimPath(id)}/documents/${requestId}/retry-notice`, post()),
  getAudit: (id) => request(`${claimPath(id)}/audit`),
  listClauses: () => request('/api/clauses'),
  getMetrics: () => request('/api/metrics'),
  fileUrl: (url) => (url.startsWith('/') ? `${BASE_URL}${url}` : url),
}
