import { USE_MOCKS } from '@/api'
import { Badge } from '@/components/ui/badge'
import { useHealth } from '@/hooks/useMetrics'

export function ModeIndicator() {
  const health = useHealth()
  if (USE_MOCKS) return <Badge variant="outline">Mode démo (mocks)</Badge>
  if (health.isError) return <Badge variant="destructive">API hors ligne</Badge>
  return <Badge variant="secondary">{health.isPending ? 'Connexion…' : 'API en direct'}</Badge>
}
