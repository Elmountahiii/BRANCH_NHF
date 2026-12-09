import { Controller, type UseFormReturn } from 'react-hook-form'
import { Field } from '@/components/new-claim/Field'
import { INCIDENT_TYPES, type ClaimForm } from '@/components/new-claim/schema'
import { Input } from '@/components/ui/input'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Textarea } from '@/components/ui/textarea'
import { incidentLabel } from '@/lib/labels'

export function ClaimFields({ form: { register, control, formState: { errors } } }: { form: UseFormReturn<ClaimForm> }) {
  return (
    <div className="grid gap-3 sm:grid-cols-2">
      <Field label="Numéro de police" error={errors.policy_id?.message}>
        <Input placeholder="POL-SYN-AUTO-001" aria-invalid={!!errors.policy_id} {...register('policy_id')} />
      </Field>
      <Field label="Date du sinistre" error={errors.date?.message}>
        <Input type="date" aria-invalid={!!errors.date} {...register('date')} />
      </Field>
      <Field label="Type de sinistre" error={errors.type?.message}>
        <Controller
          control={control}
          name="type"
          render={({ field }) => (
            <Select value={field.value ?? ''} onValueChange={field.onChange}>
              <SelectTrigger className="w-full" aria-invalid={!!errors.type} ref={field.ref}><SelectValue placeholder="Choisir" /></SelectTrigger>
              <SelectContent>
                {INCIDENT_TYPES.map((t) => <SelectItem key={t} value={t}>{incidentLabel(t)}</SelectItem>)}
              </SelectContent>
            </Select>
          )}
        />
      </Field>
      <Field label="Montant déclaré (EUR)" error={errors.amount?.message}>
        <Input inputMode="decimal" className="text-right" aria-invalid={!!errors.amount} {...register('amount')} />
      </Field>
      <div className="sm:col-span-2">
        <Field label="Description" error={errors.description?.message}>
          <Textarea rows={4} aria-invalid={!!errors.description} {...register('description')} />
        </Field>
      </div>
    </div>
  )
}
