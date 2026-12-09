import type { QueryClient } from '@tanstack/react-query'

export const invalidateClaim = (client: QueryClient, id: string) =>
  Promise.all(
    [['claim', id], ['claims'], ['audit', id], ['metrics']].map((queryKey) => client.invalidateQueries({ queryKey })),
  )
