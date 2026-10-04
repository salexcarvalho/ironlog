import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '../../infra/api'

interface MuscleGroup {
  id: string
  name: string
  color_hex: string
  exercise_count: number
}

export function MuscleGroupsModule() {
  const [showForm, setShowForm] = useState(false)
  const [name, setName] = useState('')
  const [colorHex, setColorHex] = useState('#888888')
  const queryClient = useQueryClient()

  const { data, isLoading } = useQuery({
    queryKey: ['muscle-groups'],
    queryFn: async () => {
      const res = await api.get('/management/muscle-groups')
      return (res.data.data ?? res.data) as MuscleGroup[]
    },
  })

  const createGroup = useMutation({
    mutationFn: async () => {
      await api.post('/management/muscle-groups', {
        name,
        color_hex: colorHex,
      })
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['muscle-groups'] })
      setShowForm(false)
      setName('')
      setColorHex('#888888')
    },
  })

  const updateGroup = useMutation({
    mutationFn: async (payload: { id: string; name: string; color_hex: string }) => {
      await api.patch(`/management/muscle-groups/${payload.id}`, payload)
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['muscle-groups'] })
    },
  })

  if (isLoading) {
    return <div className="flex items-center justify-center h-48"><p className="text-zinc-500">Carregando grupos...</p></div>
  }

  const groups = data ?? []

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <div>
          <h2 className="text-2xl font-bold">Grupos Musculares</h2>
          <p className="text-zinc-500">{groups.length} grupos cadastrados</p>
        </div>
        <button
          onClick={() => setShowForm(!showForm)}
          className="px-4 py-2 bg-orange text-white rounded-md text-sm hover:bg-orange-dark transition-colors"
        >
          Novo Grupo
        </button>
      </div>

      {showForm && (
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-4 mb-6">
          <div className="flex gap-3 items-end">
            <div className="flex-1">
              <label htmlFor="muscle-group-name" className="block text-xs text-zinc-500 mb-1">
                Nome
              </label>
              <input
                id="muscle-group-name"
                type="text"
                value={name}
                onChange={(e) => setName(e.target.value)}
                className="w-full bg-zinc-800 border border-zinc-700 rounded-md px-3 py-2 text-sm text-white"
                placeholder="Ex.: Posterior de Coxa"
              />
            </div>
            <div>
              <label htmlFor="muscle-group-color" className="block text-xs text-zinc-500 mb-1">
                Cor
              </label>
              <input
                id="muscle-group-color"
                type="color"
                value={colorHex}
                onChange={(e) => setColorHex(e.target.value)}
                className="w-14 h-10 bg-zinc-800 border border-zinc-700 rounded-md"
              />
            </div>
            <button
              onClick={() => createGroup.mutate()}
              disabled={!name || createGroup.isPending}
              className="px-4 py-2 bg-orange text-white rounded-md text-sm hover:bg-orange-dark disabled:opacity-50"
            >
              Criar
            </button>
          </div>
        </div>
      )}

      <div className="space-y-3">
        {groups.map((group) => (
          <div key={group.id} className="bg-zinc-900 border border-zinc-800 rounded-xl p-4 flex items-center gap-3">
            <input
              type="color"
              aria-label={`Cor do grupo ${group.name}`}
              value={group.color_hex}
              onChange={(e) => updateGroup.mutate({ id: group.id, name: group.name, color_hex: e.target.value })}
              className="w-10 h-10 rounded-md border border-zinc-700"
            />
            <div className="flex-1">
              <input
                aria-label={`Nome do grupo ${group.name}`}
                defaultValue={group.name}
                onBlur={(e) => {
                  const nextName = e.target.value.trim()
                  if (nextName && nextName !== group.name) {
                    updateGroup.mutate({ id: group.id, name: nextName, color_hex: group.color_hex })
                  }
                }}
                className="w-full bg-transparent border border-transparent focus:border-zinc-700 rounded-md px-2 py-1 text-white"
              />
              <p className="text-xs text-zinc-500 px-2">{group.exercise_count} exercícios</p>
            </div>
            <span className="text-xs text-zinc-600">{group.id}</span>
          </div>
        ))}

        {groups.length === 0 && (
          <div className="text-center py-12 bg-zinc-900 border border-zinc-800 rounded-xl">
            <p className="text-zinc-500">Nenhum grupo cadastrado.</p>
          </div>
        )}
      </div>
    </div>
  )
}

