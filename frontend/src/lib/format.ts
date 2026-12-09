const amount = new Intl.NumberFormat('fr-FR', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
// incident dates have no time zone: format them in UTC so the day never shifts
const day = new Intl.DateTimeFormat('fr-FR', { timeZone: 'UTC' })
const moment = new Intl.DateTimeFormat('fr-FR', { dateStyle: 'short', timeStyle: 'short' })

export const formatAmount = (eur: number) => `${amount.format(eur)} EUR`
export const formatDate = (iso: string) => day.format(new Date(iso))
export const formatDateTime = (iso: string) => moment.format(new Date(iso))
export const formatDuration = (ms: number) =>
  ms < 1000 ? `${Math.round(ms)} ms` : `${(ms / 1000).toLocaleString('fr-FR', { maximumFractionDigits: 1 })} s`

export function formatSince(iso: string, now = Date.now()): string {
  const minutes = Math.max(0, Math.floor((now - new Date(iso).getTime()) / 60_000))
  if (minutes < 60) return `${minutes} min`
  if (minutes < 1440) return `${Math.floor(minutes / 60)} h`
  return `${Math.floor(minutes / 1440)} j`
}
