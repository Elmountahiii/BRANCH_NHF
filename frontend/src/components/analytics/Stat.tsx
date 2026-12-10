import { Card, CardContent } from '@/components/ui/card'

export function Stat({ label, value, detail }: { label: string; value: string; detail?: string }) {
  return (
    <Card size="sm">
      <CardContent>
        <p className="text-xs text-muted-foreground">{label}</p>
        <p className="text-2xl font-semibold tabular-nums">{value}</p>
        {detail && <p className="text-xs text-muted-foreground tabular-nums">{detail}</p>}
      </CardContent>
    </Card>
  )
}
