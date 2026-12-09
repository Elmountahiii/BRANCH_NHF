import { Button } from '@/components/ui/button'

interface Props {
  message: string
  action: string
  onAction: () => void
  busy?: boolean
}

export function EmptyState({ message, action, onAction, busy }: Props) {
  return (
    <div className="flex flex-col items-center gap-3 rounded-lg border border-dashed p-10 text-center">
      <p className="text-sm text-muted-foreground">{message}</p>
      <Button onClick={onAction} disabled={busy}>{action}</Button>
    </div>
  )
}
