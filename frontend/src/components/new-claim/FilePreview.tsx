import { FileText, X } from 'lucide-react'
import { useEffect, useState } from 'react'
import { PHOTO_ZONES } from '@/components/new-claim/schema'
import { Button } from '@/components/ui/button'

function Thumbnail({ file }: { file: File }) {
  const [url, setUrl] = useState<string>()
  useEffect(() => {
    const next = URL.createObjectURL(file)
    setUrl(next)
    return () => URL.revokeObjectURL(next)
  }, [file])
  // <img> never runs scripts, so an uploaded SVG is safe to preview this way
  return <img src={url} alt="" className="size-12 rounded border object-cover" />
}

interface Props {
  file: File
  zone: string
  onZone: (zone: string) => void
  onRemove: () => void
  disabled: boolean
}

export function FilePreview({ file, zone, onZone, onRemove, disabled }: Props) {
  return (
    <li className="flex items-center gap-3 rounded-md border p-2 text-sm">
      {/\.(png|jpe?g|svg)$/i.test(file.name) ? <Thumbnail file={file} /> : <FileText className="size-12 p-2 text-muted-foreground" />}
      <span className="min-w-0 flex-1 truncate">{file.name}</span>
      {/\.(png|jpe?g|svg)$/i.test(file.name) && (
        <select
          aria-label={`Zone montrée par ${file.name}`} value={zone} disabled={disabled}
          onChange={(e) => onZone(e.target.value)} className="rounded-md border bg-background p-1 text-xs"
        >
          <option value="">Zone ?</option>
          {PHOTO_ZONES.map((z) => <option key={z} value={z}>{z}</option>)}
        </select>
      )}
      <span className="tabular-nums text-muted-foreground">{Math.max(1, Math.round(file.size / 1024))} Ko</span>
      <Button type="button" variant="ghost" size="icon" aria-label={`Retirer ${file.name}`} disabled={disabled} onClick={onRemove}><X /></Button>
    </li>
  )
}
