import { api, type Attachment, type Evidence } from '@/api'
import { ImageViewer, type Box } from '@/components/workspace/ImageViewer'
import { TextPreview } from '@/components/workspace/TextPreview'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'

function Preview({ file, boxes }: { file: Attachment; boxes: Box[] }) {
  const url = api.fileUrl(file.url)
  if (file.kind === 'image') return <ImageViewer url={url} name={file.name} boxes={boxes} />
  if (/\.pdf$/i.test(file.name)) return <iframe src={url} title={file.name} className="h-72 w-full rounded-md border" />
  if (/\.txt$/i.test(file.name)) return <TextPreview url={url} />
  return <a href={url} target="_blank" rel="noreferrer" className="text-primary underline">Ouvrir</a>
}

const boxesFor = (evidences: Evidence[], name: string) =>
  (evidences.find((e) => e.source_type === 'image' && e.source_ref === name)?.attributes?.boxes ?? []) as Box[]

export function AttachmentViewer({ attachments, evidences }: { attachments: Attachment[]; evidences: Evidence[] }) {
  return (
    <Card size="sm">
      <CardHeader><CardTitle>Pièces jointes</CardTitle></CardHeader>
      <CardContent className="space-y-3">
        {attachments.length === 0 && <p className="text-sm text-muted-foreground">Aucune pièce jointe.</p>}
        {attachments.map((a) => (
          <figure key={a.name} className="space-y-1">
            <figcaption className="text-xs text-muted-foreground">{a.name}</figcaption>
            <Preview file={a} boxes={boxesFor(evidences, a.name)} />
          </figure>
        ))}
      </CardContent>
    </Card>
  )
}
