import { useQuery } from '@tanstack/react-query'
import { api } from '@/api'

export function useMetrics(enabled = true) {
  return useQuery({ queryKey: ['metrics'], queryFn: () => api.getMetrics(), enabled })
}

export function useHealth() {
  return useQuery({ queryKey: ['health'], queryFn: () => api.health(), refetchInterval: 30_000, retry: false })
}
