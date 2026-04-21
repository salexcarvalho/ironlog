/** Agenda module (S5): consultation slots and availability. */
import { useQuery } from '@tanstack/react-query'
import { api } from '../../infra/api'

interface Slot {
  id: string
  professional_user_id: string
  professional_name: string
  gym_id: string
  starts_at: string
  duration_minutes: number
  status: string
  booked_by: string | null
}

interface SlotListData {
  slots: Slot[]
  total: number
}

const STATUS_COLORS: Record<string, string> = {
  pending: 'bg-yellow-900/40 text-yellow-400',
  confirmed: 'bg-green-900/40 text-green-400',
  cancelled: 'bg-red-900/40 text-red-400',
  completed: 'bg-blue-900/40 text-blue-400',
}

export function AgendaModule() {
  const { data, isLoading } = useQuery({
    queryKey: ['consultation-slots'],
    queryFn: async () => {
      const res = await api.get('/management/consultations/slots')
      return (res.data.data ?? res.data) as SlotListData
    },
  })

  return (
    <div>
      <div className="mb-6">
        <h2 className="text-2xl font-bold">Agenda</h2>
        <p className="text-zinc-500">{data?.total ?? 0} slots registrados</p>
      </div>

      {isLoading ? (
        <div className="flex items-center justify-center h-48">
          <p className="text-zinc-500">Carregando agenda...</p>
        </div>
      ) : (
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl overflow-hidden">
          <table className="w-full text-sm">
            <thead className="bg-zinc-800 text-zinc-400">
              <tr>
                <th className="text-left px-4 py-3">Profissional</th>
                <th className="text-left px-4 py-3">Data/Hora</th>
                <th className="text-left px-4 py-3">Duração</th>
                <th className="text-left px-4 py-3">Status</th>
                <th className="text-left px-4 py-3">Agendado por</th>
              </tr>
            </thead>
            <tbody>
              {data?.slots.map((slot) => (
                <tr key={slot.id} className="border-t border-zinc-800">
                  <td className="px-4 py-3 font-medium">{slot.professional_name}</td>
                  <td className="px-4 py-3 text-zinc-400">
                    {new Date(slot.starts_at).toLocaleString('pt-BR', {
                      day: '2-digit',
                      month: '2-digit',
                      year: 'numeric',
                      hour: '2-digit',
                      minute: '2-digit',
                    })}
                  </td>
                  <td className="px-4 py-3 text-zinc-400">{slot.duration_minutes}min</td>
                  <td className="px-4 py-3">
                    <span className={`px-2 py-0.5 rounded text-xs font-medium ${STATUS_COLORS[slot.status] ?? 'bg-zinc-800 text-zinc-500'}`}>
                      {slot.status}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-zinc-500 text-sm">
                    {slot.booked_by ? `user …${slot.booked_by.slice(-6)}` : '—'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          {(!data?.slots || data.slots.length === 0) && (
            <div className="text-center py-12 text-zinc-500">
              Nenhum slot de consulta encontrado.
            </div>
          )}
        </div>
      )}
    </div>
  )
}
