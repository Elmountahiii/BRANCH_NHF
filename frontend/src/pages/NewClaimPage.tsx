import { zodResolver } from '@hookform/resolvers/zod'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { useNavigate } from 'react-router-dom'
import { ClaimFields } from '@/components/new-claim/ClaimFields'
import { FileDropzone } from '@/components/new-claim/FileDropzone'
import { claimSchema, type ClaimForm } from '@/components/new-claim/schema'
import { parseAmount } from '@/components/review/validate'
import { Button } from '@/components/ui/button'
import { useUpload } from '@/hooks/useUpload'

export default function NewClaimPage() {
  const [files, setFiles] = useState<File[]>([])
  const [zones, setZones] = useState<Record<string, string>>({})
  const navigate = useNavigate()
  const upload = useUpload()
  const form = useForm<ClaimForm>({
    resolver: zodResolver(claimSchema),
    defaultValues: { policy_id: '', date: '', description: '', amount: '' },
  })

  const submit = form.handleSubmit((values) => {
    const claim = {
      claim_id: `CLM-${Date.now().toString(36).toUpperCase()}`,
      policy_id: values.policy_id.trim(),
      incident: { date: values.date, type: values.type, description: values.description.trim() },
      estimated_amount_eur: parseAmount(values.amount)!,
      attachments: files.map((f) => f.name),
      photo_zones: Object.fromEntries(files.flatMap((f) => (zones[f.name] ? [[f.name, zones[f.name]]] : []))),
    }
    upload.mutate({ claim, files }, { onSuccess: (s) => navigate(`/claims/${encodeURIComponent(s.claim_id)}`) })
  })

  return (
    <form onSubmit={submit} noValidate className="mx-auto max-w-2xl space-y-4">
      <h1 className="text-lg font-semibold">Nouveau dossier</h1>
      <ClaimFields form={form} />
      <FileDropzone files={files} onChange={setFiles} disabled={upload.isPending} zones={zones} onZones={setZones} />
      {upload.isError && (
        <p role="alert" className="rounded-md border border-destructive p-3 text-sm text-destructive">{upload.error.message}</p>
      )}
      {upload.isPending && (
        <div role="progressbar" aria-label="Traitement en cours" className="h-1.5 overflow-hidden rounded-full bg-muted">
          <div className="h-full w-1/2 animate-pulse rounded-full bg-primary" />
        </div>
      )}
      <Button type="submit" disabled={upload.isPending}>{upload.isPending ? 'Traitement en cours…' : 'Soumettre le dossier'}</Button>
    </form>
  )
}
