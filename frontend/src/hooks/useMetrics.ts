import { useQuery } from '@tanstack/react-query'
import { api } from '@/api'

export function useMetrics() {
  return useQuery({ queryKey: ['metrics'], queryFn: () => api.getMetrics() })
}

export function useHealth() {
  return useQuery({ queryKey: ['health'], queryFn: () => api.health(), refetchInterval: 30_000, retry: false })
}
