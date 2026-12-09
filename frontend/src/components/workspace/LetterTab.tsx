import { Copy } from 'lucide-react'
import { toast } from 'sonner'
import { Button } from '@/components/ui/button'

export function LetterTab({ draft }: { draft: string }) {
  if (!draft) return <p className="text-sm text-muted-foreground">Aucun brouillon de lettre.</p>
  const copy = () =>
    navigator.clipboard.writeText(draft).then(
      () => toast.success('Lettre copiée'),
      () => toast.error('Copie impossible'),
    )
  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between gap-2">
        <p className="text-xs text-muted-foreground">Brouillon généré automatiquement, à relire avant envoi.</p>
        <Button variant="outline" size="sm" onClick={copy}><Copy />Copier</Button>
      </div>
      <div className="rounded-md border p-4 text-sm whitespace-pre-wrap">{draft}</div>
    </div>
  )
}
