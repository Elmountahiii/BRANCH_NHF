import { Upload } from 'lucide-react'
import { useState } from 'react'
import { FilePreview } from '@/components/new-claim/FilePreview'
import { addFiles } from '@/components/new-claim/schema'

interface Props {
  files: File[]
  onChange: (files: File[]) => void
  disabled: boolean
  zones: Record<string, string>
  onZones: (zones: Record<string, string>) => void
}

export function FileDropzone({ files, onChange, disabled, zones, onZones }: Props) {
  const [errors, setErrors] = useState<string[]>([])
  const [over, setOver] = useState(false)
  const add = (list: FileList | null) => {
    if (disabled || !list) return
    const result = addFiles(files, [...list])
    setErrors(result.errors)
    onChange(result.files)
  }
  return (
    <div className="space-y-2">
      <label
        className={`flex cursor-pointer flex-col items-center gap-2 rounded-lg border border-dashed p-6 text-center text-sm focus-within:ring-2 focus-within:ring-ring ${over ? 'border-primary bg-primary/5' : ''}`}
        onDragOver={(e) => { e.preventDefault(); setOver(true) }}
        onDragLeave={() => setOver(false)}
        onDrop={(e) => { e.preventDefault(); setOver(false); add(e.dataTransfer.files) }}
      >
        <Upload className="size-5 text-muted-foreground" />
        <span>Déposez des fichiers ou cliquez pour choisir</span>
        <span className="text-xs text-muted-foreground">Images, PDF ou TXT, 10 Mo maximum par fichier</span>
        <input
          type="file" multiple className="sr-only" disabled={disabled} accept=".png,.jpg,.jpeg,.svg,.pdf,.txt"
          onChange={(e) => { add(e.target.files); e.target.value = '' }}
        />
      </label>
      {errors.map((m) => <p key={m} className="text-xs text-destructive">{m}</p>)}
      <ul className="space-y-1">
        {files.map((f) => (
          <FilePreview key={f.name} file={f} disabled={disabled} zone={zones[f.name] ?? ''} onZone={(zone) => onZones({ ...zones, [f.name]: zone })} onRemove={() => onChange(files.filter((x) => x !== f))} />
        ))}
      </ul>
    </div>
  )
}
