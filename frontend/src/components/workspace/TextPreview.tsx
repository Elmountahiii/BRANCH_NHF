import { useQuery } from '@tanstack/react-query'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'

export function TextPreview({ url }: { url: string }) {
  const file = useQuery({
    queryKey: ['file', url],
    queryFn: async () => {
      const res = await fetch(url, { credentials: 'include' })
      if (!res.ok) throw new Error(`HTTP ${res.status}`)
      return res.text()
    },
  })
  if (file.isPending) return <Skeleton className="h-32 w-full" />
  if (file.isError) return <Button variant="outline" size="sm" onClick={() => file.refetch()}>Aperçu indisponible : réessayer</Button>
  // rendered as text only: document content is data, never markup
  return <pre className="max-h-60 overflow-auto rounded-md bg-muted p-2 text-xs whitespace-pre-wrap">{file.data}</pre>
}
