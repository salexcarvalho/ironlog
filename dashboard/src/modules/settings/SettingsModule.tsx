/** Settings module (S11): gym settings. */
import { useState, useEffect } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { api } from '../../infra/api'

export function SettingsModule() {
  const [unitSystem, setUnitSystem] = useState('kg')
  const [language, setLanguage] = useState('pt')
  const [notificationsEnabled, setNotificationsEnabled] = useState(true)
  const queryClient = useQueryClient()

  const { data, isLoading } = useQuery({
    queryKey: ['settings'],
    queryFn: async () => {
      const res = await api.get('/management/settings')
      return (res.data.data ?? res.data) as {
        unit_system: string
        language: string
        notifications_enabled: boolean
      }
    },
  })

  useEffect(() => {
    if (data) {
      setUnitSystem(data.unit_system)
      setLanguage(data.language)
      setNotificationsEnabled(data.notifications_enabled ?? true)
    }
  }, [data])

  const saveSettings = useMutation({
    mutationFn: async () => {
      await api.patch('/management/settings', {
        unit_system: unitSystem,
        language,
        notifications_enabled: notificationsEnabled,
      })
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['settings'] })
    },
  })

  if (isLoading) {
    return <div className="flex items-center justify-center h-48"><p className="text-zinc-500">Carregando configurações...</p></div>
  }

  return (
    <div>
      <div className="mb-6">
        <h2 className="text-2xl font-bold">Configurações</h2>
        <p className="text-zinc-500">Configurações gerais da academia</p>
      </div>

      <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6 max-w-lg space-y-4">
        <div>
          <label htmlFor="sistema-de-unidades" className="block text-xs text-zinc-500 mb-1">Sistema de Unidades</label>
          <select
          id="sistema-de-unidades"
            value={unitSystem}
            onChange={(e) => setUnitSystem(e.target.value)}
            className="w-full bg-zinc-800 border border-zinc-700 rounded-md px-3 py-2 text-sm text-white"
          >
            <option value="kg">Quilogramas (kg)</option>
            <option value="lbs">Libras (lbs)</option>
          </select>
        </div>
        <div>
          <label htmlFor="idioma" className="block text-xs text-zinc-500 mb-1">Idioma</label>
          <select
          id="idioma"
            value={language}
            onChange={(e) => setLanguage(e.target.value)}
            className="w-full bg-zinc-800 border border-zinc-700 rounded-md px-3 py-2 text-sm text-white"
          >
            <option value="pt">Português</option>
            <option value="en">English</option>
            <option value="es">Español</option>
          </select>
        </div>
        <label className="flex items-center justify-between bg-zinc-800 border border-zinc-700 rounded-md px-3 py-2">
          <span className="text-sm text-zinc-300">Notificações internas</span>
          <input
            type="checkbox"
            checked={notificationsEnabled}
            onChange={(e) => setNotificationsEnabled(e.target.checked)}
          />
        </label>
        <button
          onClick={() => saveSettings.mutate()}
          disabled={saveSettings.isPending}
          className="px-4 py-2 bg-orange text-white rounded-md text-sm hover:bg-orange-dark disabled:opacity-50"
        >
          Salvar
        </button>
      </div>
    </div>
  )
}
