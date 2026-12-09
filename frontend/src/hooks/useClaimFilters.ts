import { useSearchParams } from 'react-router-dom'
import type { ClaimFilters } from '@/api'
import { RISK_LABELS, ROUTE_LABELS, STATUS_LABELS } from '@/lib/labels'

const keys = <T extends string>(o: Record<T, string>) => Object.keys(o) as T[]

/** Filters and sort live in the URL, so a view can be reloaded or shared. Unknown values are ignored. */
export function useClaimFilters() {
  const [params, setParams] = useSearchParams()
  const pick = <T extends string>(key: string, allowed: readonly T[]) => allowed.find((a) => a === params.get(key))
  const filters: ClaimFilters = {
    status: pick('status', keys(STATUS_LABELS)),
    route: pick('route', keys(ROUTE_LABELS)),
    risk: pick('risk', keys(RISK_LABELS)),
    sort: pick('sort', ['created', 'score'] as const),
    q: params.get('q') ?? undefined,
  }
  const setFilter = (key: keyof ClaimFilters, value: string) =>
    setParams(
      (previous) => {
        const next = new URLSearchParams(previous)
        if (value) next.set(key, value)
        else next.delete(key)
        return next
      },
      { replace: true },
    )
  const reset = () => setParams({}, { replace: true })
  return { filters, setFilter, reset }
}
