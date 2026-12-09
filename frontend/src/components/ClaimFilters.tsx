import { FilterSelect } from '@/components/FilterSelect'
import { Input } from '@/components/ui/input'
import { RISK_LABELS, ROUTE_LABELS, STATUS_LABELS } from '@/lib/labels'
import type { ClaimFilters as Filters } from '@/api'

const SORTS = { waiting: 'Attente la plus longue', created: 'Plus récents', score: 'Score le plus élevé' }

interface Props {
  filters: Filters
  onChange: (key: keyof Filters, value: string) => void
}

export function ClaimFilters({ filters, onChange }: Props) {
  const select = (key: 'status' | 'route' | 'risk', label: string, all: string, options: Record<string, string>) => (
    <FilterSelect
      label={label}
      value={filters[key] ?? 'all'}
      options={{ all, ...options }}
      onChange={(v) => onChange(key, v === 'all' ? '' : v)}
    />
  )
  return (
    <div className="flex flex-wrap gap-2">
      <Input
        type="search"
        aria-label="Rechercher"
        placeholder="Dossier ou police…"
        className="w-56"
        value={filters.q ?? ''}
        onChange={(e) => onChange('q', e.target.value)}
      />
      {select('status', 'Statut', 'Tous les statuts', STATUS_LABELS)}
      {select('route', 'Parcours', 'Tous les parcours', ROUTE_LABELS)}
      {select('risk', 'Risque', 'Tous les risques', RISK_LABELS)}
      <FilterSelect label="Tri" value={filters.sort ?? 'waiting'} options={SORTS} onChange={(v) => onChange('sort', v === 'waiting' ? '' : v)} />
    </div>
  )
}
