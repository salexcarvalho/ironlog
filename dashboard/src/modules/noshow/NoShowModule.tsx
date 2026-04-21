/** No-show dashboard (S5): consultation attendance metrics. */
import { useQuery } from '@tanstack/react-query'
import { PieChart, Pie, Cell, ResponsiveContainer, Tooltip } from 'recharts'
import { api } from '../../infra/api'

interface Stats {
  total_slots: number
  booked_slots: number
  cancelled_slots: number
  no_show_rate: number
  upcoming_slots: number
}

const COLORS = ['#4CAF50', '#FF6B35', '#F44336', '#9E9E9E']

function StatCard({ label, value, subtitle }: { label: string; value: string | number; subtitle?: string }) {
  return (
    <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
      <p className="text-sm text-zinc-500">{label}</p>
      <p className="text-3xl font-bold mt-2">{value}</p>
      {subtitle && <p className="text-xs text-zinc-600 mt-1">{subtitle}</p>}
    </div>
  )
}

export function NoShowModule() {
  const { data, isLoading } = useQuery({
    queryKey: ['consultation-stats'],
    queryFn: async () => {
      const res = await api.get('/management/consultations/stats')
      return (res.data.data ?? res.data) as Stats
    },
  })

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-48">
        <p className="text-zinc-500">Carregando métricas...</p>
      </div>
    )
  }

  if (!data) return null

  const noShowRate = Math.round(data.no_show_rate * 100)
  const attendanceRate = 100 - noShowRate

  const pieData = [
    { name: 'Comparecimento', value: attendanceRate },
    { name: 'No-Show', value: noShowRate },
  ].filter((d) => d.value > 0)

  return (
    <div>
      <div className="mb-6">
        <h2 className="text-2xl font-bold">No-Show</h2>
        <p className="text-zinc-500">Taxa de presença em consultas</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        <StatCard
          label="Total de Slots"
          value={data.total_slots}
        />
        <StatCard
          label="Confirmados"
          value={data.booked_slots}
        />
        <StatCard
          label="Cancelados"
          value={data.cancelled_slots}
        />
        <StatCard
          label="Próximos"
          value={data.upcoming_slots}
          subtitle="Slots pendentes/confirmados"
        />
      </div>

      {/* No-Show Rate */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
          <h3 className="text-lg font-semibold mb-4">Taxa de No-Show</h3>
          <div className="flex items-center gap-8">
            <div>
              <p className="text-5xl font-bold text-orange">{noShowRate}%</p>
              <p className="text-sm text-zinc-500 mt-1">No-show rate</p>
              <p className="text-2xl font-semibold text-green-500 mt-2">{attendanceRate}%</p>
              <p className="text-sm text-zinc-500">Comparecimento</p>
            </div>
            {pieData.length > 0 && (
              <ResponsiveContainer width={200} height={200}>
                <PieChart>
                  <Pie
                    data={pieData}
                    cx="50%"
                    cy="50%"
                    innerRadius={50}
                    outerRadius={80}
                    paddingAngle={4}
                    dataKey="value"
                  >
                    {pieData.map((_, index) => (
                      <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{ backgroundColor: '#1E1E1E', border: '1px solid #333', borderRadius: '8px' }}
                  />
                </PieChart>
              </ResponsiveContainer>
            )}
          </div>
        </div>

        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
          <h3 className="text-lg font-semibold mb-4">Resumo Operacional</h3>
          <div className="space-y-4">
            <div>
              <div className="flex justify-between text-sm mb-1">
                <span className="text-zinc-400">Slots confirmados</span>
                <span className="font-medium">{data.booked_slots}</span>
              </div>
              <div className="w-full bg-zinc-800 rounded-full h-2">
                <div
                  className="bg-green-500 h-2 rounded-full"
                  style={{ width: `${data.total_slots > 0 ? (data.booked_slots / data.total_slots) * 100 : 0}%` }}
                />
              </div>
            </div>
            <div>
              <div className="flex justify-between text-sm mb-1">
                <span className="text-zinc-400">Cancelados</span>
                <span className="font-medium">{data.cancelled_slots}</span>
              </div>
              <div className="w-full bg-zinc-800 rounded-full h-2">
                <div
                  className="bg-red-500 h-2 rounded-full"
                  style={{ width: `${data.total_slots > 0 ? (data.cancelled_slots / data.total_slots) * 100 : 0}%` }}
                />
              </div>
            </div>
            <div>
              <div className="flex justify-between text-sm mb-1">
                <span className="text-zinc-400">Taxa de no-show</span>
                <span className="font-medium text-orange">{noShowRate}%</span>
              </div>
              <div className="w-full bg-zinc-800 rounded-full h-2">
                <div
                  className="bg-orange h-2 rounded-full"
                  style={{ width: `${noShowRate}%` }}
                />
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
