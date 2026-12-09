import { api, type Attachment } from '@/api'
import { ImageViewer } from '@/components/workspace/ImageViewer'
import { TextPreview } from '@/components/workspace/TextPreview'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'

function Preview({ file }: { file: Attachment }) {
  const url = api.fileUrl(file.url)
  if (file.kind === 'image') return <ImageViewer url={url} name={file.name} />
  if (/\.pdf$/i.test(file.name)) return <iframe src={url} title={file.name} className="h-72 w-full rounded-md border" />
  if (/\.txt$/i.test(file.name)) return <TextPreview url={url} />
  return <a href={url} target="_blank" rel="noreferrer" className="text-primary underline">Ouvrir</a>
}

export function AttachmentViewer({ attachments }: { attachments: Attachment[] }) {
  return (
    <Card size="sm">
      <CardHeader><CardTitle>Pièces jointes</CardTitle></CardHeader>
      <CardContent className="space-y-3">
        {attachments.length === 0 && <p className="text-sm text-muted-foreground">Aucune pièce jointe.</p>}
        {attachments.map((a) => (
          <figure key={a.name} className="space-y-1">
            <figcaption className="text-xs text-muted-foreground">{a.name}</figcaption>
            <Preview file={a} />
          </figure>
        ))}
      </CardContent>
    </Card>
  )
}
