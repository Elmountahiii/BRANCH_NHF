import { FlaskConical } from 'lucide-react'
import type { ReprocessOptions } from '@/api'
import { Button } from '@/components/ui/button'
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger } from '@/components/ui/dropdown-menu'
import { useReprocess } from '@/hooks/useReprocess'

const ITEMS: { label: string; options: ReprocessOptions }[] = [
  { label: 'Retraiter sans devis', options: { drop: 'estimate' } },
  { label: 'Retraiter sans photo', options: { drop: 'image' } },
  { label: 'Retraiter sans LLM', options: { llm: 'off' } },
  { label: 'Retraiter normalement', options: {} },
]

export function DemoModeMenu({ claimId, disabled }: { claimId: string; disabled: boolean }) {
  const reprocess = useReprocess(claimId)
  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button variant="outline" size="sm" disabled={disabled || reprocess.isPending}>
          <FlaskConical />
          {reprocess.isPending ? 'Traitement…' : 'Mode démo'}
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="w-56">
        {ITEMS.map((i) => (
          <DropdownMenuItem key={i.label} onSelect={() => reprocess.mutate(i.options)}>{i.label}</DropdownMenuItem>
        ))}
      </DropdownMenuContent>
    </DropdownMenu>
  )
}
