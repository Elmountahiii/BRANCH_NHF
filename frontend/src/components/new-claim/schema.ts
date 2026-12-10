import { z } from 'zod'
import { parseAmount } from '@/components/review/validate'

export const INCIDENT_TYPES = ['collision', 'theft', 'glass', 'mechanical_failure'] as const

export const PHOTO_ZONES = ['avant', 'avant gauche', 'avant droit', 'arriere', 'arriere gauche', 'arriere droit',
  'lateral gauche', 'lateral droit', 'moteur'] as const

/** Local date as yyyy-mm-dd. */
function today(): string {
  const now = new Date()
  return new Date(now.getTime() - now.getTimezoneOffset() * 60_000).toISOString().slice(0, 10)
}

/** Same rules as the backend: amount > 0, ISO date, required description and policy. */
export const claimSchema = z.object({
  policy_id: z.string().trim().min(1, 'Numéro de police obligatoire'),
  date: z.iso.date('Date obligatoire').refine((v) => v <= today(), 'La date ne peut pas être dans le futur'),
  type: z.enum(INCIDENT_TYPES, 'Type de sinistre obligatoire'),
  description: z.string().trim().min(1, 'Description obligatoire'),
  amount: z.string().refine((v) => (parseAmount(v) ?? 0) > 0, 'Montant supérieur à 0 (2 décimales maximum)'),
})

export type ClaimForm = z.input<typeof claimSchema>

export const ALLOWED_FILES = /\.(png|jpe?g|svg|pdf|txt)$/i
export const MAX_FILE_BYTES = 10 * 1024 * 1024
export const MAX_FILES = 10

export function addFiles(current: File[], added: File[]): { files: File[]; errors: string[] } {
  const files = [...current]
  const errors: string[] = []
  for (const f of added) {
    if (!ALLOWED_FILES.test(f.name)) errors.push(`${f.name} : format non accepté`)
    else if (f.size > MAX_FILE_BYTES) errors.push(`${f.name} : plus de 10 Mo`)
    else if (files.some((x) => x.name === f.name)) errors.push(`${f.name} : déjà ajouté`)
    else if (files.length >= MAX_FILES) errors.push(`${f.name} : ${MAX_FILES} fichiers maximum`)
    else files.push(f)
  }
  return { files, errors }
}
