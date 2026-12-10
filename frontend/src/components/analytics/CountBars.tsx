import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'

export interface Count {
  name: string
  count: number
  fill: string
}

export function CountBars({ title, data }: { title: string; data: Count[] }) {
  return (
    <Card size="sm">
      <CardHeader><CardTitle>{title}</CardTitle></CardHeader>
      <CardContent>
        {data.length === 0 ? <p className="text-sm text-muted-foreground">Aucun dossier.</p> : (
          <div className="h-52" role="img" aria-label={`${title} : ${data.map((d) => `${d.name} ${d.count}`).join(', ')}`}>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data}>
                <CartesianGrid vertical={false} stroke="var(--border)" />
                <XAxis dataKey="name" tickLine={false} fontSize={12} stroke="var(--muted-foreground)" />
                <YAxis allowDecimals={false} width={28} fontSize={12} stroke="var(--muted-foreground)" />
                <Tooltip cursor={{ fill: 'var(--muted)' }} contentStyle={{ background: 'var(--popover)', borderColor: 'var(--border)' }} />
                <Bar dataKey="count" name="Dossiers" maxBarSize={64} radius={4} isAnimationActive={false} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </CardContent>
    </Card>
  )
}
