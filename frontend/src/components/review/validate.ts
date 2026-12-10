export const MIN_REASON = 10

export const validReason = (reason: string) => reason.trim().length >= MIN_REASON

/** Accepts "1 550,50" or "1550.5". Empty -> null (optional); invalid or negative -> undefined. */
export function parseAmount(text: string): number | null | undefined {
  const clean = text.replace(/\s/g, '').replace(',', '.')
  if (!clean) return null
  const amount = Number(clean)
  return Number.isFinite(amount) && /^\d+(\.\d{1,2})?$/.test(clean) ? amount : undefined
}
