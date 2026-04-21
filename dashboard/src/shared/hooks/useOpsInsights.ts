import { useQuery } from '@tanstack/react-query'
import { api } from '../../infra/api'
import type { OpsInsights } from '../types/ops'

export function useOpsInsights() {
  return useQuery({
    queryKey: ['metrics-ops'],
    queryFn: async () => {
      const res = await api.get('/management/metrics/ops')
      return (res.data.data ?? res.data) as OpsInsights
    },
  })
}
